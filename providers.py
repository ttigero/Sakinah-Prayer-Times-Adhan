# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""One-shot location providers. Blocking operations run exclusively on worker threads."""
from contextlib import contextmanager
import json
import os
import threading
import time

from gi.repository import Gio, GLib
import places

PORTAL = "org.freedesktop.portal.Desktop"
LOCATION = "org.freedesktop.portal.Location"
DESKTOP = "/org/freedesktop/portal/desktop"
GEO = "org.freedesktop.GeoClue2"
MANAGER = "/org/freedesktop/GeoClue2/Manager"
CLIENT = GEO+".Client"
PROPS = "org.freedesktop.DBus.Properties"
V = GLib.Variant
MESSAGES = {
    "denied": "رُفض إذن الموقع أو أُلغي الطلب. راجع أذونات النظام أو اختر الموقع يدويًا.",
    "missing": "خدمات الموقع غير متاحة. يمكنك اختيار مدينة أو إدخال الإحداثيات يدويًا.",
    "timeout": "انتهت المهلة دون موقع موثوق. تحقق من خدمات الموقع أو اختر مدينة يدويًا.",
    "invalid": "لم نتمكن من تأكيد موقع صالح وحديث. اختر الموقع يدويًا.",
    "network": "تعذّر الاتصال بخدمة الموقع التقريبي. تحقق من الشبكة وحاول لاحقًا.",
    "limit": "بلغت خدمة الموقع التقريبي حد الطلبات. حاول لاحقًا.",
    "cancel": "أُلغي طلب تحديد الموقع.",
}


class Failure(Exception):
    pass


def call(bus, name, path, interface, method, args=None, cancel=None, timeout=5000):
    try:
        return bus.call_sync(name,path,interface,method,args,None,Gio.DBusCallFlags.NONE,
                             timeout,cancel).unpack()
    except GLib.Error as exc:
        remote = Gio.DBusError.get_remote_error(exc) or ""
        if remote.endswith(("UnknownInterface","UnknownMethod","ServiceUnknown","NameHasNoOwner")):
            raise Failure("missing") from None
        if exc.matches(Gio.io_error_quark(),Gio.IOErrorEnum.CANCELLED):
            raise Failure("cancel") from None
        if exc.matches(Gio.io_error_quark(),Gio.IOErrorEnum.TIMED_OUT):
            raise Failure("timeout") from None
        # Treat ambiguous permission errors conservatively. Never try a second
        # permission mechanism after a portal denial or cancellation.
        raise Failure("denied") from None


@contextmanager
def connection(kind, cancel):
    address = Gio.dbus_address_get_for_bus_sync(kind,cancel)
    flags = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
    bus = Gio.DBusConnection.new_for_address_sync(address,flags,None,cancel)
    try:
        yield bus
    finally:
        try:
            bus.close_sync(None)
        except GLib.Error:
            pass


def portal_available(bus,cancel):
    xml, = call(bus,PORTAL,DESKTOP,"org.freedesktop.DBus.Introspectable","Introspect",cancel=cancel)
    return Gio.DBusNodeInfo.new_for_xml(xml).lookup_interface(LOCATION) is not None


def capabilities(cancel):
    found = []
    try:
        with connection(Gio.BusType.SESSION,cancel) as bus:
            if portal_available(bus,cancel):
                found.append("XDG Portal")
    except (GLib.Error,Failure):
        pass
    try:
        with connection(Gio.BusType.SYSTEM,cancel) as bus:
            for method in ("ListNames","ListActivatableNames"):
                names, = call(bus,"org.freedesktop.DBus","/org/freedesktop/DBus",
                              "org.freedesktop.DBus",method,cancel=cancel)
                if GEO in names:
                    found.append("GeoClue")
                    break
    except (GLib.Error,Failure):
        pass
    return found


def validated_fix(values, source):
    try:
        stamp = values.get("Timestamp")
        timestamp = int(stamp[0]) if stamp else int(time.time())
        if not -60<=time.time()-timestamp<=900:
            raise Failure("invalid")
        return places.reverse(values["Latitude"],values["Longitude"],source,
                              values.get("Accuracy"),timestamp)
    except (KeyError,ValueError,OverflowError,IndexError,TypeError):
        raise Failure("invalid") from None


class Native:
    """Dedicated GLib context and bus connections keep callbacks off the GTK thread."""
    def __init__(self, parent=""):
        self.parent = parent

    def locate(self,cancel):
        ctx = GLib.MainContext.new()
        ctx.push_thread_default()
        wake = cancel.connect(ctx.wakeup)
        try:
            try:
                with connection(Gio.BusType.SESSION,cancel) as bus:
                    if portal_available(bus,cancel):
                        return self.portal(bus,ctx,cancel)
            except Failure as failure:
                if str(failure)!="missing":
                    raise
            if cancel.is_cancelled():
                raise Failure("cancel")
            with connection(Gio.BusType.SYSTEM,cancel) as bus:
                return self.geoclue(bus,ctx,cancel)
        finally:
            if wake:
                cancel.disconnect(wake)
            ctx.pop_thread_default()

    @staticmethod
    def wait(ctx,cancel,ready):
        while not ready():
            if cancel.is_cancelled():
                raise Failure("cancel")
            ctx.iteration(True)

    def portal(self,bus,ctx,cancel):
        token = "sakinah"+os.urandom(8).hex()
        args = V("(a{sv})",({"session_handle_token":V("s",token),"accuracy":V("u",5)},))
        session, = call(bus,PORTAL,DESKTOP,LOCATION,"CreateSession",args,cancel)
        request = None
        handles = []
        result = {}

        def changed(conn,sender,path,iface,signal,params):
            payload = params.unpack()
            if signal=="LocationUpdated" and payload[0]==session:
                result["fix"] = payload[1]
            elif signal=="Response" and path==request:
                result["permission"] = payload[0]
            elif signal=="Closed":
                result["closed"] = True
        try:
            for iface, signal, path in [(LOCATION,"LocationUpdated",DESKTOP),
                    ("org.freedesktop.portal.Request","Response",None),
                    ("org.freedesktop.portal.Session","Closed",session)]:
                handles.append(bus.signal_subscribe(PORTAL,iface,signal,path,None,0,changed))
            request, = call(bus,PORTAL,DESKTOP,LOCATION,"Start",
                            V("(osa{sv})",(session,self.parent,{"handle_token":V("s",token)})),cancel)
            self.wait(ctx,cancel,lambda: "closed" in result or "permission" in result and
                      (result["permission"]!=0 or "fix" in result))
            if result.get("permission")!=0 or "fix" not in result:
                raise Failure("denied")
            return validated_fix(result["fix"],"portal")
        finally:
            for handle in handles:
                bus.signal_unsubscribe(handle)
            if request and "permission" not in result:
                self.close(bus,PORTAL,request,"org.freedesktop.portal.Request","Close")
            self.close(bus,PORTAL,session,"org.freedesktop.portal.Session","Close")

    @staticmethod
    def close(bus,name,path,iface,method,args=None):
        try:
            call(bus,name,path,iface,method,args,timeout=800)
        except Failure:
            pass

    def geoclue(self,bus,ctx,cancel):
        manager = GEO+".Manager"
        client, = call(bus,GEO,MANAGER,manager,"GetClient",cancel=cancel)
        result = []

        def changed(conn,sender,path,iface,signal,params):
            new = params.unpack()[1]
            if new!="/":
                result.append(new)
        handle = bus.signal_subscribe(GEO,CLIENT,"LocationUpdated",client,None,0,changed)
        try:
            for key,value in (("DesktopId",V("s","sakinah")),("RequestedAccuracyLevel",V("u",8))):
                call(bus,GEO,client,PROPS,"Set",V("(ssv)",(CLIENT,key,value)),cancel)
            call(bus,GEO,client,CLIENT,"Start",cancel=cancel,timeout=20000)
            self.wait(ctx,cancel,lambda:result)
            values, = call(bus,GEO,result[-1],PROPS,"GetAll",V("(s)",(GEO+".Location",)),cancel)
            return validated_fix(values,"geoclue")
        finally:
            bus.signal_unsubscribe(handle)
            self.close(bus,GEO,client,CLIENT,"Stop")
            self.close(bus,GEO,MANAGER,manager,"DeleteClient",V("(o)",(client,)))


class IPProvider:
    """Optional approximate fallback. Only coordinates leave the response parser."""
    def __init__(self):
        self.cached = None
        self.blocked_until = 0

    def clear(self):
        self.cached = None

    def locate(self,cancel):
        import http.client
        from sakinah import VERSION
        if cancel.is_cancelled():
            raise Failure("cancel")
        if self.cached and time.monotonic()<self.cached[0]:
            return self.cached[1],True
        if self.blocked_until>time.monotonic():
            raise Failure("limit")
        conn = http.client.HTTPSConnection("ipwho.is",timeout=6)
        try:
            conn.request("GET","/?fields=success,latitude,longitude",headers={"User-Agent":f"Sakinah/{VERSION}"})
            response = conn.getresponse()
            if response.status==429:
                self.blocked_until = time.monotonic()+86400
                raise Failure("limit")
            if response.status!=200:
                raise Failure("network")
            info = json.loads(response.read(16384))
            if info.get("success") is not True:
                raise Failure("invalid")
            loc,_ = validated_fix({"Latitude":info.get("latitude"),"Longitude":info.get("longitude")},"ip")
            if cancel.is_cancelled():
                raise Failure("cancel")
            self.cached = (time.monotonic()+1800,loc)
            return loc,True
        except (ValueError,AttributeError,OSError,http.client.HTTPException):
            raise Failure("network") from None
        finally:
            conn.close()


class Request:
    def __init__(self, work, callback, seconds=28):
        self.cancel_token = Gio.Cancellable()
        self.callback = callback
        self.timer = GLib.timeout_add_seconds(seconds,self.timeout)
        threading.Thread(target=self.run,args=(work,),daemon=True).start()

    def run(self,work):
        try:
            result = work(self.cancel_token)
            error = None
        except Failure as exc:
            result,error = None,str(exc)
        except Exception:
            # Never put a provider payload, position, URL or IP in the log.
            result,error = None,"missing"
        GLib.idle_add(self.finish,result,error)

    def timeout(self):
        self.timer = None
        self.cancel_token.cancel()
        self.finish(None,"timeout")
        return False

    def cancel(self):
        self.callback = None
        self.cancel_token.cancel()
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = None

    def finish(self,result,error):
        if self.callback:
            callback,self.callback = self.callback,None
            if self.timer:
                GLib.source_remove(self.timer)
                self.timer = None
            callback(result,error)
        return False

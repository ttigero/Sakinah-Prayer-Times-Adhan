# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Mock both location services on a private D-Bus. No host location requests."""
import os
import sys
import time
import unittest
from pathlib import Path

if not os.getenv("SAKINAH_PRIVATE_TEST"):
    sys.exit("Requires SAKINAH_PRIVATE_TEST=1 and dbus-run-session")
os.environ["DBUS_SYSTEM_BUS_ADDRESS"] = os.environ["DBUS_SESSION_BUS_ADDRESS"]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from gi.repository import GLib, Gio
import providers as p

V=GLib.Variant
SESSION="/org/freedesktop/portal/desktop/session/mock/session"
REQUEST="/org/freedesktop/portal/desktop/request/mock/location"
CLIENT="/org/freedesktop/GeoClue2/Client/10"
FIX="/org/freedesktop/GeoClue2/Location/10"


class TestNative(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
        cls.handles=[]
        cls.actions=[]
        cls.denied=cls.silent=False
        for name in (p.PORTAL,p.GEO):
            Gio.bus_own_name_on_connection(cls.bus,name,Gio.BusNameOwnerFlags.NONE,None,None)
        def register(path,iface,methods,props=""):
            xml=f'<node><interface name="{iface}">'
            for method,args,output in methods:
                xml+=f'<method name="{method}">'
                for t in args:
                    xml+=f'<arg type="{t}"/>'
                if output:
                    xml+=f'<arg type="{output}" direction="out"/>'
                xml+='</method>'
            xml+=props+'</interface></node>'
            info=Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0]
            reg=getattr(cls.bus,"register_object_with_closures2",cls.bus.register_object)
            handle=reg(path,info,cls.method,cls.get,cls.setprop)
            cls.handles.append(handle)
            return handle
        cls.portal=register(p.DESKTOP,p.LOCATION,[("CreateSession",["a{sv}"],"o"),("Start",["o","s","a{sv}"],"o")])
        register(SESSION,"org.freedesktop.portal.Session",[("Close",[],None)])
        register(REQUEST,"org.freedesktop.portal.Request",[("Close",[],None)])
        register(p.MANAGER,p.GEO+".Manager",[("GetClient",[],"o"),("DeleteClient",["o"],None)])
        register(CLIENT,p.CLIENT,[("Start",[],None),("Stop",[],None)],
            '<property name="DesktopId" type="s" access="write"/><property name="RequestedAccuracyLevel" type="u" access="write"/>')
        register(FIX,p.GEO+".Location",[],''.join(
            f'<property name="{k}" type="d" access="read"/>' for k in ("Accuracy","Latitude","Longitude")))

    @staticmethod
    def get(conn,sender,path,iface,key):
        return V("d",{"Latitude":31.9539,"Longitude":35.9106,"Accuracy":10.0}[key])

    @classmethod
    def setprop(cls,conn,sender,path,iface,key,value):
        cls.actions.append((key,value.unpack()))
        return True

    @classmethod
    def method(cls,bus,sender,path,iface,name,args,inv):
        cls.actions.append((iface,name))
        if name=="CreateSession":
            inv.return_value(V("(o)",(SESSION,)))
        elif name=="GetClient":
            inv.return_value(V("(o)",(CLIENT,)))
        elif name=="Start" and iface==p.LOCATION:
            inv.return_value(V("(o)",(REQUEST,)))
            if cls.silent:
                return
            bus.emit_signal(sender,REQUEST,"org.freedesktop.portal.Request","Response",
                            V("(ua{sv})",(int(cls.denied),{})))
            if not cls.denied:
                fix={k:cls.get(None,None,None,None,k) for k in ("Accuracy","Latitude","Longitude")}
                bus.emit_signal(sender,p.DESKTOP,p.LOCATION,"LocationUpdated",V("(oa{sv})",(SESSION,fix)))
        else:
            inv.return_value(None)
            if name=="Start":
                bus.emit_signal(sender,CLIENT,p.CLIENT,"LocationUpdated",V("(oo)",("/",FIX)))

    def pump(self,condition):
        until=time.monotonic()+5
        ctx=GLib.MainContext.default()
        while not condition() and time.monotonic()<until:
            while ctx.pending():
                ctx.iteration(False)
            time.sleep(.003)
        self.assertTrue(condition(),str(self.actions))

    def run_provider(self,timeout=3):
        out=[]
        p.Request(p.Native().locate,lambda *a:out.append(a),timeout)
        self.pump(lambda:bool(out))
        return out[0]

    def test_1_portal(self):
        result,error=self.run_provider()
        self.assertIsNone(error)
        self.assertEqual(result[0].source,"portal")
        self.assertEqual(result[0].city,"عمّان")
        self.assertIn(("org.freedesktop.portal.Session","Close"),self.actions)

    def test_2_denied(self):
        type(self).denied=True
        self.actions.clear()
        self.assertEqual(self.run_provider()[1],"denied")
        self.assertNotIn((p.GEO+".Manager","GetClient"),self.actions)
        type(self).denied=False

    def test_3_cancel_timeout(self):
        type(self).silent=True
        self.actions.clear()
        request=p.Request(p.Native().locate,lambda *_:self.fail("late callback"))
        self.pump(lambda:(p.LOCATION,"Start") in self.actions)
        request.cancel()
        self.pump(lambda:("org.freedesktop.portal.Session","Close") in self.actions)
        self.assertEqual(self.run_provider(1)[1],"timeout")
        self.actions.clear()
        self.pump(lambda:("org.freedesktop.portal.Session","Close") in self.actions)
        type(self).silent=False

    def test_4_geoclue(self):
        self.bus.unregister_object(self.portal)
        result,error=self.run_provider()
        self.assertIsNone(error)
        self.assertEqual(result[0].source,"geoclue")
        self.assertIn(("DesktopId","sakinah"),self.actions)
        self.assertIn((p.CLIENT,"Stop"),self.actions)
        self.assertIn((p.GEO+".Manager","DeleteClient"),self.actions)

    def test_5_no_service(self):
        for handle in self.handles[1:]:
            self.bus.unregister_object(handle)
        self.assertEqual(self.run_provider()[1],"missing")


if __name__=="__main__":
    unittest.main(verbosity=2)

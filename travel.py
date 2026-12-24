# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Policy for location refreshes, permission, user review and travel."""
from dataclasses import replace
import time

from gi.repository import Gio, GLib
import places
import providers
import sakinah as core


class Travel:
    def __init__(self, owner):
        self.owner = owner
        self.request = self.period = self.debounce = self.network_signal = None
        self.monitor = None
        self.last_attempt = 0
        self.ip = providers.IPProvider()
        self.permission = "مرفوض أو ملغى" if owner.cfg["location_denied"] else "لم يُطلب الإذن بعد"
        self.message = ""
        self.suspended = False
        self.interactive = False
        self.configure()

    def pane(self):
        return self.owner.window.geo if self.owner.window else None

    def status(self,text):
        self.message = text
        if self.pane():
            self.pane().status(text)

    def cancel(self):
        if self.request:
            self.request.cancel()
            self.request = None
            self.status(providers.MESSAGES["cancel"])

    def stop(self):
        self.cancel()
        for timer in (self.period,self.debounce):
            if timer:
                GLib.source_remove(timer)
        self.period = self.debounce = None
        if self.network_signal:
            self.monitor.disconnect(self.network_signal)
            self.network_signal = None

    def configure(self):
        self.stop()
        cfg = self.owner.cfg
        if not cfg["allow_ip"]:
            self.ip.clear()
        if not cfg["auto_location"] or cfg["use_saved"]:
            self.suspended = False
        if not cfg["auto_location"]:
            return
        if cfg["refresh_hours"]:
            self.period = GLib.timeout_add_seconds(cfg["refresh_hours"]*3600,self.periodic)
        if cfg["update_network"]:
            self.monitor = Gio.NetworkMonitor.get_default()
            self.network_signal = self.monitor.connect("network-changed",self.network_changed)

    def network_changed(self,monitor,available):
        if self.debounce:
            GLib.source_remove(self.debounce)
            self.debounce = None
        self.ip.clear()
        if available:
            self.debounce = GLib.timeout_add_seconds(45,self.network_ready)

    def network_ready(self):
        self.debounce = None
        self.refresh("network")
        return False

    def periodic(self):
        self.refresh("periodic")
        return True

    def refresh(self, reason):
        cfg = self.owner.cfg
        if not cfg["auto_location"] or cfg["location_denied"] or self.request:
            return
        if reason=="startup" and not cfg["update_start"]:
            return
        if self.pane() and self.owner.window.get_visible() and not self.pane().automatic.get_active():
            return
        current = places.active(cfg)
        if self.last_attempt and time.monotonic()-self.last_attempt<300:
            return
        if current and (reason!="enabled" or current.source in ("portal","geoclue")) and 0<=time.time()-current.updated<300:
            return
        self.start()

    def start(self, interactive=False, ip=False):
        self.cancel()
        pane = self.pane()
        # IP queries only follow an explicit foreground action and opt-in.
        if ip and not (interactive and pane and pane.allow_ip.get_active()):
            return
        if not interactive and (not self.owner.cfg["auto_location"] or self.owner.cfg["location_denied"]):
            return
        self.interactive = interactive
        self.last_attempt = time.monotonic()
        parent = ""
        if interactive and pane:
            window = self.owner.window.get_window()
            if window and hasattr(window,"get_xid"):
                parent = f"x11:{window.get_xid():x}"
        provider = self.ip if ip else providers.Native(parent)
        self.request = providers.Request(provider.locate,
            lambda result,error:self.finished(result,error,ip), 12 if ip else 28)
        self.status("جارٍ تحديد الموقع عبر عنوان الإنترنت…" if ip else "جارٍ طلب الموقع من النظام…")

    def finished(self,result,error,ip):
        self.request = None
        pane = self.pane()
        if error:
            if error=="denied":
                self.permission = "مرفوض أو ملغى"
                self.owner.cfg["location_denied"] = True
                if core.CONFIG.exists():
                    try:
                        core.store_config(self.owner.cfg)
                    except OSError:
                        pass
            if (not ip and error in ("missing","timeout","invalid") and self.interactive
                    and pane and pane.allow_ip.get_active() and self.owner.window.get_visible()):
                self.start(True,True)
                return
            if not self.interactive and not self.owner.cfg["use_saved"]:
                self.suspended = True
                self.owner.schedule()
            msg = providers.MESSAGES.get(error,providers.MESSAGES["missing"])
            if self.suspended:
                msg += " أُوقفت إشعارات الصلاة حتى تأكيد الموقع."
            elif places.active(self.owner.cfg):
                msg += " بقي الموقع المحفوظ."
            else:
                msg += " اختر موقعك يدويًا."
            self.status(msg)
            if not self.interactive and not places.active(self.owner.cfg):
                self.owner.location_settings()
            return
        location,review = result
        if not ip:
            self.permission = "مسموح لهذا الطلب"
        if self.interactive:
            self.status("راجع الموقع المقترح قبل اعتماده.")
            if pane and self.owner.window.get_visible():
                pane.confirm(location)
            return
        if review or location.source=="ip":
            if not self.owner.cfg["use_saved"]:
                self.suspended = True
                self.owner.schedule()
            self.status("الدقة محدودة أو الموقع قرب الحدود. أكّد موقعك يدويًا.")
            if not places.active(self.owner.cfg):
                self.owner.location_settings()
            return
        if not self.owner.cfg["auto_location"]:
            return
        self.suspended = False
        try:
            self.owner.update_location(replace(location,mode="auto"))
            self.status("تم تحديث الموقع من خدمات النظام.")
        except OSError:
            self.status("تعذّر حفظ الموقع الجديد.")

    def forget(self):
        self.stop()
        self.ip.clear()
        self.permission = "لم يُطلب الإذن بعد"
        self.suspended = False
        cfg = places.assign(self.owner.cfg,None)
        cfg.update(allow_ip=False, location_denied=False)
        self.owner.update_location(None,cfg)
        self.status("حُذفت بيانات الموقع. اختر موقعًا لتفعيل مواقيت الصلاة.")

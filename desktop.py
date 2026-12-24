# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""One application instance owns the tray, settings, popup and reminder source."""
import os
import random
import signal
import sys
import time

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gio, GLib
import sakinah as core
from tray import Tray
from travel import Travel
import places

PAUSES = ((15, "إيقاف الأذكار لمدة 15 دقيقة"), (30, "إيقاف الأذكار لمدة 30 دقيقة"),
          (60, "إيقاف الأذكار لمدة ساعة"))


class Application(Gio.Application):
    def __init__(self):
        super().__init__(application_id="org.sakinah.Desktop",
                         flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.popup = self.window = self.timer = self.tray = self.lock = None
        self.system_bus = self.sleep_signal = None
        self.signals = []
        self.travel = None
        self.css = self.monitor = self.reload_source = None

    def do_startup(self):
        Gio.Application.do_startup(self)
        self.lock = core.acquire_lock()
        if not self.lock:
            return
        self.hold()
        self.cfg = core.read_config()
        self.display_config = self.cfg
        self.state = core.Reminders(core.DIR / "state.json")
        self.monitor = Gio.File.new_for_path(str(core.CONFIG)).monitor_file(
            Gio.FileMonitorFlags.NONE, None)
        self.monitor.connect("changed", self.config_changed)
        self.travel = Travel(self)
        self.tray = Tray(self, self.get_dbus_connection())
        try:
            self.system_bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            self.sleep_signal = self.system_bus.signal_subscribe(
                "org.freedesktop.login1", "org.freedesktop.login1.Manager", "PrepareForSleep",
                "/org/freedesktop/login1", None, Gio.DBusSignalFlags.NONE, self.prepare_sleep)
        except GLib.Error:
            pass
        for sig in (signal.SIGINT, signal.SIGTERM):
            self.signals.append(GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, self.exit))
        self.schedule()
        self.travel.refresh("startup")

    def config_changed(self, *_):
        # Atomic replacement can produce several events for one save.
        if not self.reload_source:
            self.reload_source = GLib.timeout_add(180, self.reload)

    def reload(self):
        self.reload_source = None
        if core.CONFIG.exists():
            updated = core.read_config()
            if updated != self.cfg:
                self.changed_location(updated)
                self.cfg = self.display_config = updated
                self.travel.configure()
                if self.window:
                    self.window.geo.load(updated)
                if self.css:
                    self.theme()
                self.schedule()
        return False

    def do_command_line(self, command):
        if not self.lock:
            command.printerr_literal("سكينة تعمل بالفعل في الخلفية. أعد تسجيل الدخول بعد الترقية.\n")
            return 1
        action = command.get_arguments()[-1]
        if not places.active(self.cfg) and not self.travel.request:
            self.location_settings()
        elif action == "popup":
            self.toggle()
        elif action != "tray":
            self.settings()
        return 0

    def init_ui(self):
        if self.css:
            return True
        from gi.repository import Gtk, Gdk
        if not Gtk.init_check()[0]:
            print("افتح سكينة داخل جلسة سطح المكتب أو استخدم ‎--times", file=sys.stderr)
            return False
        from visuals import init_fonts
        init_fonts()
        self.css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), self.css,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION+5)
        gtk = Gtk.Settings.get_default()
        for prop in ("gtk-theme-name", "gtk-application-prefer-dark-theme"):
            gtk.connect("notify::"+prop, self.theme)
        self.theme()
        return True

    def theme(self, *_):
        from gi.repository import Gtk
        gtk = Gtk.Settings.get_default()
        self._mode = mode = self.display_config["appearance"]
        self.dark = mode == "dark" or (mode == "system" and (
            "dark" in gtk.get_property("gtk-theme-name").lower()
            or gtk.get_property("gtk-application-prefer-dark-theme")))
        css = (core.ASSETS / "style.css").read_text(encoding="utf-8")
        values = (("#101815", "#18241F", "#20332B", "#F1F5F3", "#A4B8AF", "#2B4036", "#84E5AD")
                  if self.dark else
                  ("#F7F9F8", "#FFFFFF", "#E8F5EF", "#172B26", "#5B7069", "#E2EAE6", "#126954"))
        for key, value in zip(("base", "card", "soft", "ink", "sub", "line", "accent"), values):
            css = css.replace("$"+key, value)
        self.css.load_from_data(css.encode())
        self.refresh()

    def prepare_sleep(self, bus, sender, path, iface, name, params):
        if not params.unpack()[0]:
            self.schedule()
            self.refresh()
            self.travel.refresh("resume")

    def schedule(self):
        if self.timer:
            GLib.source_remove(self.timer)
        t = core.now()
        try:
            cfg = dict(self.cfg,prayers=False) if self.travel.suspended else self.cfg
            self.state.tick(t, time.monotonic(), cfg, core.notify)
        except (GLib.Error, OSError) as exc:
            print(exc, file=sys.stderr)
        # Align with real minute boundaries, including clock changes. No hidden UI ticks.
        delay = 60 - time.time() % 60
        if self.state.interval:
            delay = min(delay, max(1, self.state.next_dhikr-time.monotonic()))
        if self.state.paused(t):
            delay = min(delay, self.state.pause-t.timestamp())
        self.timer = GLib.timeout_add(max(20, int(delay*1000)+10), self.due)

    def due(self):
        self.timer = None
        self.schedule()
        if self.window and self.window.get_visible():
            self.window.refresh()
        return False

    def refresh(self):
        if self.popup and self.popup.get_visible():
            self.popup.refresh()
        if self.window and self.window.get_visible():
            self.window.refresh()

    def toggle(self, x=0, y=0):
        if not places.active(self.display_config):
            return self.location_settings()
        if not self.popup:
            if not self.init_ui():
                return
            from popup import Popup
            self.popup = Popup(self)
        if self.popup.get_visible():
            self.popup.hide()
            self.popup.blurred = 0
        elif time.monotonic()-self.popup.blurred > .25:
            # Some panels take focus on press and send Activate on release.
            self.popup.open_at(x, y)

    def settings(self):
        if self.popup:
            self.popup.hide()
        if not self.window:
            if not self.init_ui():
                return
            from settings import Settings
            self.window = Settings(self)
        else:
            self.window.preview()
        self.window.show_all()
        self.window.refresh()
        self.window.present()

    def location_settings(self):
        self.settings()
        if self.window:
            self.window.pages.set_visible_child_name("location")

    def changed_location(self,cfg):
        old,new = places.active(self.cfg), places.active(cfg)
        if old == new:
            return
        core.clear_calculations()
        if old and new and old.label != new.label:
            try:
                core.notify("تم تحديث موقعك",f"تم تغيير موقع الصلاة من {old.label} إلى {new.label}.")
            except GLib.Error:
                pass
        if not old or not new or (old.latitude,old.longitude,old.timezone)!=(
                new.latitude,new.longitude,new.timezone):
            self.state.moved(core.now())
        if not new:
            if self.popup:
                self.popup.hide()
                self.popup.destroy()
                self.popup = None

    def update_location(self, location, cfg=None):
        cfg = places.assign(self.cfg,location) if cfg is None else cfg
        core.store_config(cfg)
        self.changed_location(cfg)
        self.cfg = self.display_config = cfg
        if self.window:
            self.window.geo.load(cfg)
        self.schedule()
        self.refresh()

    def apply(self, cfg, login):
        enabled = cfg["auto_location"] and not self.cfg["auto_location"]
        core.save(cfg, login)
        if places.active(cfg)!=places.active(self.cfg):
            self.travel.message = ""
            self.travel.suspended = False
        self.changed_location(cfg)
        self.cfg = self.display_config = cfg
        self.travel.configure()
        if self.window:
            self.window.geo.load(cfg)
        self.theme()
        self.schedule()
        if enabled:
            self.travel.refresh("enabled")

    def preview(self, cfg):
        self.display_config = cfg
        if cfg["appearance"] != getattr(self, "_mode", None):
            self.theme()
        else:
            self.refresh()

    def test(self, dhikr=False, categories=None):
        try:
            if dhikr:
                cfg = dict(self.display_config, categories=categories) if categories else self.display_config
                core.notify(core.DHIKR_TITLE, random.choice(core.phrases(cfg)))
            else:
                t = core.local_now(self.display_config)
                name, event = core.upcoming(t, self.display_config)
                if not event:
                    self.location_settings()
                    return
                _, body = core.prayer_notice(name,event,self.display_config,
                                             core.is_estimated(t,self.display_config,event))
                core.notify("سكينة • تجربة إشعار " + name, body)
            message = "أُرسل الإشعار. قد يخفيه وضع عدم الإزعاج."
        except GLib.Error as exc:
            message = "تعذّر إرسال الإشعار. تحقق من خدمة الإشعارات."
            print(exc, file=sys.stderr)
        if self.window:
            self.window.status.set_text(message)

    def pause(self, minutes):
        try:
            self.state.set_pause(core.now(), minutes)
        except OSError as exc:
            print(exc, file=sys.stderr)
        self.schedule()
        self.refresh()

    def pause_actions(self):
        return [(title, lambda n=n: self.pause(n)) for n, title in PAUSES]

    def menu_actions(self):
        return [("عرض مواقيت الصلاة", self.toggle), ("فتح الإعدادات", self.settings),
                ("تجربة الإشعار", self.test), *self.pause_actions(),
                ("استئناف الأذكار", lambda: self.pause(0)), ("خروج", self.exit)]

    def gtk_menu(self, actions):
        self.init_ui()
        from gi.repository import Gtk
        menu = Gtk.Menu()
        for title, action in actions:
            item = Gtk.MenuItem.new_with_label(title)
            item.connect("activate", lambda _, f=action: f())
            menu.append(item)
        menu.show_all()
        return menu

    def pause_menu(self):
        return self.gtk_menu(self.pause_actions())

    def exit(self):
        self.quit()
        return True

    def do_shutdown(self):
        if self.travel:
            self.travel.stop()
        if self.monitor:
            self.monitor.cancel()
        if self.reload_source:
            GLib.source_remove(self.reload_source)
        if self.timer:
            GLib.source_remove(self.timer)
        for source in self.signals:
            GLib.source_remove(source)
        if self.sleep_signal:
            self.system_bus.signal_unsubscribe(self.sleep_signal)
        if self.tray:
            self.tray.close()
        for widget in (self.popup, self.window):
            if widget:
                widget.hide()
                widget.destroy()
        if self.lock:
            self.lock.close()
        Gio.Application.do_shutdown(self)


def run(action):
    if not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        sys.exit("افتح سكينة داخل جلسة سطح المكتب أو استخدم ‎--times")
    GLib.set_application_name("سكينة")
    GLib.set_prgname("sakinah")
    return Application().run(["sakinah", action])

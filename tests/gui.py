# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Run with a private session bus and test X server (see docs/development.md)."""
import gc
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk
sys.path.insert(0, os.getenv("SAKINAH_APP_DIR") or str(Path(__file__).resolve().parents[1]))
home = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = home.name
import sakinah as core
from desktop import Application
from visuals import placement, ASSETS
from popup import WIDTH, HEIGHT, PAD
from artwork import icon

FIXTURE = datetime(2026, 12, 24, 13, 55, 24, tzinfo=core.ZONE)
AMMAN = core.places.assign(core.DEFAULT,core.places.legacy("عمّان"))
core.store_config(AMMAN)
OWNER = Application()
OUT = os.environ.get("SCREENSHOTS")
RESULT = None


def pump(delay=.045):
    ctx = GLib.MainContext.default()
    until = time.monotonic()+delay
    while time.monotonic() < until:
        while ctx.pending():
            ctx.iteration(False)
        time.sleep(.002)


def capture(window, name, scale=1):
    pump(.27)
    w, h = window.get_size()
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, round(w*scale), round(h*scale))
    ctx = cairo.Context(surface)
    ctx.scale(scale, scale)
    window.draw(ctx)
    if OUT:
        Path(OUT).mkdir(parents=True, exist_ok=True)
        surface.write_to_png(str(Path(OUT)/(name+".png")))
    return surface


def rss():
    lines = Path("/proc/self/status").read_text().splitlines()
    return int(next(line for line in lines if line.startswith("VmRSS:")).split()[1])


class UI(unittest.TestCase):
    def setUp(self):
        self.app = OWNER
        self.app.display_config = self.app.cfg = AMMAN.copy()
        self.app.state = core.Reminders()
        self.app.init_ui()
        self.app.theme()
        if self.app.popup:
            self.app.popup.blurred = 0

    def tearDown(self):
        for window in (self.app.window, self.app.popup):
            if window:
                window.hide()
        pump()

    def test_01_popup_fixture(self):
        original = core.rows

        def sample(day, cfg):
            row = list(original(day, cfg))
            row[1] = row[1].replace(hour=7, minute=27)
            return tuple(row)

        with patch.object(core, "now", return_value=FIXTURE), patch.object(core, "rows", sample):
            self.app.toggle(1808, 1195)
            w = self.app.popup
            pump()
            self.assertEqual(w.counter.get_text(), "01:24:36")
            self.assertEqual(w.event.get_text(), "03:20 م")
            self.assertEqual(w.name.get_text(), "العصر")
            self.assertEqual(w.lines[1][2].get_text(), "07:27 ص")
            self.assertEqual(w.active, 3)
            self.assertTrue(w.get_skip_taskbar_hint())
            self.assertFalse(w.get_decorated())
            self.assertEqual(w.counter.get_direction(), Gtk.TextDirection.LTR)
            self.assertEqual(w.city.get_direction(), Gtk.TextDirection.RTL)
            from gi.repository import Pango
            context = w.counter.get_pango_context()
            for weight in ("Regular", "Medium", "SemiBold", "Bold", "ExtraBold"):
                font = context.load_font(Pango.FontDescription.from_string("Cairo "+weight+" 15"))
                self.assertEqual(font.describe().get_family(), "Cairo")
            self.assertTrue(w.timer)
            self.assertEqual(tuple(w.get_size()), (WIDTH+2*PAD, HEIGHT+2*PAD))
            for scale in [1, 1.25, 1.5, 2]:
                name = "popup-light" if scale == 1 else "popup-%d" % int(scale*100)
                result = capture(w, name, scale)
                self.assertEqual(result.get_width(), round((WIDTH+2*PAD)*scale))
            self.app.preview(dict(AMMAN, appearance="dark"))
            self.assertTrue(self.app.dark)
            capture(w, "popup-dark")
            self.app.preview(dict(AMMAN, time_format=24))
            self.assertEqual(w.event.get_text(), "15:20")
            self.assertEqual(w.lines[3][2].get_text(), "15:20")
            self.app.pause(15)
            self.assertEqual(w.pause.text.get_text(), "استئناف الأذكار")
            w.pause.clicked()
            self.assertFalse(self.app.state.paused(FIXTURE))
            w.settings.clicked()
            self.assertFalse(w.get_visible())
            self.assertIsNone(w.timer)
            self.assertTrue(self.app.window.get_visible())
            self.app.preview(self.app.cfg)
            capture(self.app.window, "home")
            self.app.window.hide()
            self.assertIsNone(self.app.window.timer)
            self.assertTrue(self.app.timer)

    def test_02_transitions(self):
        with patch.object(core, "now", return_value=FIXTURE) as mock:
            self.app.toggle(500, 1198)
            w = self.app.popup
            self.assertEqual(w.counter.get_text(), "01:24:36")
            mock.return_value = FIXTURE + timedelta(seconds=12)
            pump(1.1)
            self.assertEqual(w.counter.get_text(), "01:24:24")
            mock.return_value = core.times(FIXTURE.date(), self.app.cfg)[2]
            w.refresh()
            self.assertEqual(w.active, 4)
            mock.return_value = core.times(FIXTURE.date(), self.app.cfg)[-1]
            with patch.object(core, "notify") as notified:
                self.app.prepare_sleep(None, None, None, None, None, GLib.Variant("(b)", (False,)))
                notified.assert_called_once()
            self.assertEqual(w.active, -1)
            self.assertEqual(w.name.get_text(), "فجر الغد")
            mock.return_value = FIXTURE.replace(hour=0) + timedelta(days=1)
            w.refresh()
            self.assertEqual(w.active, 0)
            self.assertIn("25", w.date.get_text())
            event = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
            event.keyval = Gdk.KEY_Escape
            w.emit("key-press-event", event)
            self.assertFalse(w.get_visible())
            self.assertIsNone(w.timer)
            self.app.toggle(500, 1198)
            with patch.object(w, "has_toplevel_focus", return_value=False):
                w.blur()
                pump()
            self.assertFalse(w.get_visible())

    def test_03_settings(self):
        with patch.object(core, "now", return_value=FIXTURE):
            self.app.settings()
            w = self.app.window
            self.assertTrue(w.timer)
            w.pages.set_visible_child_name("athkar")
            self.assertIsNone(w.timer)
            w.quiet.set_active(True)
            self.assertEqual(w.start.value(), "23:00")
            self.assertEqual(w.end.value(), "07:00")
            capture(w, "athkar")
            w.select.set_active(5)
            for i, field in enumerate(w.checks):
                field.set_active(i in (1, 3))
            w.interval.set_active(7)
            w.minutes.set_value(79)
            w.login.set_active(True)
            w.fmt.set_active(1)
            w.mode.set_active(2)
            w.city.set_active(1)
            self.assertEqual(w.start.value(), "23:00")
            self.assertTrue(self.app.dark)
            w.save.clicked()
            cfg = core.read_config()
            self.assertEqual(cfg["minutes"], 79)
            self.assertEqual(cfg["city"], "إربد")
            self.assertEqual(cfg["time_format"], 24)
            self.assertEqual(cfg["categories"], [core.CATEGORIES[1], core.CATEGORIES[3]])
            self.assertTrue(core.START.exists())
            self.assertTrue(cfg["quiet"])
            w.pages.set_visible_child_name("home")
            capture(w, "home-dark")
            self.assertTrue(w.timer)
            w.hide()
            self.app.settings()
            self.assertIs(w, self.app.window)
            self.assertEqual(self.app.display_config["city"], "إربد")
            w.hide()
            self.assertTrue(self.app.timer)

    def test_04_geometry(self):
        for area in [(0, 0, 1920, 1018), (-1280, 0, 1280, 740), (1920, -120, 960, 540)]:
            x, y, width, height = area
            for edge, anchor in [("bottom", (x+width-5, y+height+21)),
                                 ("top", (x+250, y-21)), ("left", (x-11, y+251)),
                                 ("right", (x+width+11, y+180))]:
                left, top, side, tip = placement(area, anchor, 404, 486)
                self.assertEqual(side, edge)
                self.assertTrue(x <= left <= x+width-404)
                self.assertTrue(y <= top <= y+height-486)
                self.assertGreaterEqual(tip, 42)
        for area in [(0, 0, 360, 420), (0, 0, 1280, 720), (0, 0, 1920, 1080)]:
            with patch("popup.monitor_anchor", return_value=(area, (100, area[-1]+10))):
                self.app.toggle()
                pump(.12)
                w = self.app.popup
                self.assertTrue(w.get_visible())
                self.assertLessEqual(w.get_size()[0], area[2])
                self.assertLessEqual(w.get_size()[1], area[3])
                w.hide()

    def test_05_reuse(self):
        def repeat(count):
            for _ in range(count):
                self.app.toggle(120, 500)
                self.assertTrue(self.app.popup.get_visible(), (self.app.popup.blurred,time.monotonic()))
                self.assertTrue(self.app.popup.timer)
                pump(.01)
                self.app.toggle()
                self.assertFalse(self.app.popup.get_visible())
                self.assertIsNone(self.app.popup.timer)
            gc.collect()
        repeat(10)
        w = self.app.popup
        initial, cpu = rss(), time.process_time()
        repeat(100)
        growth = rss()-initial
        print("100 open/close cycles: RSS delta", growth, "KiB, CPU seconds", round(time.process_time()-cpu, 3))
        self.assertIs(w, self.app.popup)
        self.assertLess(growth, 8192)
        self.assertIs(icon("tray", 24), icon("tray", 24))
        self.assertTrue((ASSETS / "fonts/Cairo-ExtraBold.ttf").is_file())


    def test_06_world_location(self):
        from dataclasses import replace
        from location_ui import ManualDialog
        import places
        import prayers
        with patch.object(core,"now",return_value=FIXTURE),patch.object(core,"notify") as send:
            self.app.settings()
            w = self.app.window
            w.geo.load(self.app.cfg)
            w.mode.set_active(1)
            w.fmt.set_active(0)
            w.geo.choose(places.search("SA","Riyadh",1)[0][0])
            w.pages.set_visible_child_name("location")
            w.geo.automatic.set_active(True)
            w.geo.options_changed()
            w.preview()
            capture(w,"location")
            self.assertFalse(w.geo.clear.get_visible())
            self.assertFalse(w.geo.edit.get_visible())
            with patch("providers.capabilities",return_value=["XDG Portal","GeoClue"]):
                w.geo.advanced.set_expanded(True)
                pump(.4)
            self.assertTrue(w.geo.clear.get_visible())
            self.assertTrue(w.geo.edit.get_visible())
            self.assertTrue(w.geo.details.get_text())
            w.geo.advanced.set_expanded(False)
            w.geo.automatic.set_active(False)
            dialog = ManualDialog(w, None)
            dialog.show_all()
            dialog.countries.entry.set_text("الأردن")
            pump(.35)
            self.assertEqual(dialog.code,"JO")
            dialog.cities.entry.set_text("Amman")
            pump(.35)
            self.assertEqual(dialog.value().city,"عمّان")
            dialog.lat.set_text("31.9539")
            dialog.lon.set_text("35.9106")
            pump(.4)
            self.assertEqual(dialog.value().source,"coordinates")
            self.assertEqual(dialog.value().timezone,"Asia/Amman")
            capture(dialog,"manual")
            dialog.override.set_active(True)
            dialog.zone.get_child().set_text("Europe/London")
            self.assertEqual(dialog.value().timezone,"Europe/London")
            dialog.zone.get_child().set_text("Fake/Invalid")
            with self.assertRaises(ValueError):
                dialog.value()
            dialog.destroy()
            w.pages.set_visible_child_name("prayers")
            w.reset_method()
            capture(w,"calculation")
            original=w.adjusted[2].get_text()
            w.asr.set_active(1)
            self.assertNotEqual(original,w.adjusted[2].get_text())
            w.method.set_active_id("custom")
            w.fixed_isha.set_active(True)
            w.isha_minutes.set_value(105)
            self.assertTrue(w.interval_row.get_visible())
            w.mode.set_active(2)
            capture(w,"custom-dark")
            w.reset_method()
            w.save.clicked()
            self.assertEqual(core.read_config()["location"]["code"],"SA")
            self.assertEqual(prayers.method_for(places.active(self.app.cfg),"auto"),"makkah")
            self.assertTrue(send.called)
            w.mode.set_active(1)
            self.app.toggle(1808,1195)
            pump()
            popup=self.app.popup
            self.assertEqual(popup.city.get_text(),"الرياض")
            self.assertIn("السعودية",popup.location_button.get_tooltip_text())
            capture(popup,"world-popup")
            loc=replace(places.active(self.app.cfg),city="مدينة ذات اسم طويل جدًا لا يتسع له العنوان")
            self.app.preview(places.assign(self.app.cfg,loc))
            pump()
            self.assertEqual(popup.get_size()[0],WIDTH+2*PAD)
            popup.location_button.clicked()
            self.assertEqual(w.pages.get_visible_child_name(),"location")
            self.app.travel.forget()
            self.assertIsNone(core.read_config()["location"])
            self.assertFalse(self.app.cfg["allow_ip"])
            self.assertIsNone(self.app.popup)
            self.assertIsNone(w.geo.loc)

    def test_07_review_and_travel(self):
        import places
        from dataclasses import replace
        self.app.settings()
        w = self.app.window
        w.geo.load(self.app.cfg)
        old = places.active(self.app.cfg)
        new = replace(places.search("US","New York",1)[0][0],source="ip",mode="auto")
        tracker=self.app.travel
        tracker.interactive=True
        with patch.object(Gtk.MessageDialog,"run",return_value=Gtk.ResponseType.CANCEL):
            tracker.finished((new,True),None,True)
        self.assertEqual(places.active(self.app.cfg),old)
        with patch.object(Gtk.MessageDialog,"run",return_value=Gtk.ResponseType.OK):
            tracker.finished((new,True),None,True)
        self.assertEqual(w.geo.loc,new)
        self.assertEqual(places.active(self.app.cfg),old)
        self.app.cfg.update(method="egypt",auto_location=True)
        tracker.interactive=False
        tracked=replace(new,source="geoclue",accuracy=20)
        with patch.object(core,"notify") as notify:
            self.app.schedule()
            due=self.app.state.next_dhikr
            tracker.finished((tracked,False),None,False)
            self.assertEqual(self.app.cfg["method"],"egypt")
            self.assertEqual(self.app.cfg["city"],tracked.city)
            self.assertEqual(self.app.state.next_dhikr,due)
            self.assertIn("تم تحديث موقعك",[a.args[0] for a in notify.call_args_list])
            self.assertEqual(w.geo.loc,tracked)
            tracker.finished(None,"missing",False)
            self.assertEqual(places.active(self.app.cfg),tracked)

    def test_08_enable_and_disable(self):
        import places
        from dataclasses import replace
        self.app.settings()
        w=self.app.window
        w.geo.load(self.app.cfg)
        tracker=self.app.travel
        tracker.last_attempt=0
        with patch("providers.Request") as request,patch.object(core,"notify"):
            w.geo.automatic.set_active(True)
            w.save.clicked()
            self.assertTrue(self.app.cfg["auto_location"])
            request.assert_called_once()
            w.geo.automatic.set_active(False)
            request.return_value.cancel.assert_called_once()
            w.save.clicked()
            self.assertIsNone(tracker.period)
            self.assertFalse(self.app.cfg["auto_location"])
        with patch.object(core,"now",return_value=FIXTURE):
            loc=replace(places.search("SA","Riyadh",1)[0][0],source="portal",
                        accuracy=25,updated=int(FIXTURE.timestamp())-300,mode="auto")
            w.geo.choose(loc,True)
            w.pages.set_visible_child_name("location")
            w.mode.set_active(2)
            w.geo.services="XDG Portal · GeoClue"
            tracker.permission="مسموح لهذا الطلب"
            w.geo.advanced.set_expanded(True)
            pump(.2)
            scroll=w.pages.get_parent().get_parent().get_vadjustment()
            scroll.set_value(scroll.get_upper())
            capture(w,"advanced-dark")
            w.geo.advanced.set_expanded(False)


    def test_09_about_and_offline_notices(self):
        from settings import About, documentation
        self.app.settings()
        w = self.app.window
        w.pages.set_visible_child_name("general")
        for theme in (1, 2):
            w.mode.set_active(theme)
            w.about_button.clicked()
            pump()
            dialog = next(d for d in Gtk.Window.list_toplevels() if isinstance(d,About) and d.get_visible())
            self.assertEqual(dialog.get_title(),"حول سكينة")
            self.assertEqual(dialog.get_direction(),Gtk.TextDirection.RTL)
            capture(dialog, "about" if theme==1 else "about-dark")
            for name,marker in (("LICENSE","END OF TERMS AND CONDITIONS"),
                                ("THIRD_PARTY_NOTICES.md","GeoNames"),("PRIVACY.md","ipwho.is")):
                reader = dialog.show_text("test",name)
                scroll = next(c for c in reader.get_content_area() if isinstance(c,Gtk.ScrolledWindow))
                buffer = scroll.get_child().get_buffer()
                content = buffer.get_text(*buffer.get_bounds(), True)
                self.assertIn(marker,content)
                self.assertEqual(content,(documentation()/name).read_text())
                reader.response(Gtk.ResponseType.CLOSE)
            dialog.response(Gtk.ResponseType.CLOSE)
            self.assertFalse(dialog.get_visible())


def run_tests():
    global RESULT
    RESULT = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(UI))
    OWNER.exit()
    return False


GLib.idle_add(run_tests)
OWNER.run(["sakinah", "tray"])
home.cleanup()
sys.exit(0 if RESULT and RESULT.wasSuccessful() else 1)

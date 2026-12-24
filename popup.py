# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Compact prayer flyout. Static artwork and live GTK controls are separate."""
import math
import time

import cairo
from gi.repository import Gtk, Gdk, GLib, Pango
import sakinah as core
import places
from visuals import color, draw_card, monitor_anchor, placement, rounded, set_icon

WIDTH, HEIGHT, PAD = 374, 456, 15
ICONS = ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")
LIGHT = ("#F9F9F9", "#202020", "#505050", "#DDDDDD", "#C9F1D9", "#006837", "#303030")
DARK = ("#151D1A", "#F5F7F6", "#B9C7C0", "#303D36", "#174733", "#84E5AD", "#F5F7F6")


class Popup(Gtk.Window):
    def __init__(self, app):
        super().__init__(title="سكينة — مواقيت اليوم")
        self.owner = app
        self.set_name("flyout")
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_type_hint(Gdk.WindowTypeHint.UTILITY)
        self.set_app_paintable(True)
        visual = self.get_screen().get_rgba_visual()
        if visual:
            self.set_visual(visual)
        self.timer = self.menu = self.art = self.last = None
        self.edge, self.tip = "bottom", WIDTH//2
        self.blurred = 0
        self.blur_source = None
        self.factor = 0
        self.connect("draw", self.draw_background)
        self.connect("focus-out-event", self.blur)
        self.connect("key-press-event", self.key)
        self.connect("hide", self.hidden)
        self.connect("notify::scale-factor", self.invalidate)
        self.connect("delete-event", lambda *_: self.hide_on_delete())

    def invalidate(self, *_):
        self.last = self.art = None
        if self.get_visible():
            self.refresh()

    def build(self, factor):
        if self.factor == factor:
            return
        if self.factor:
            self.fixed.destroy()
        self.factor = factor
        self.last = self.art = None
        self.fixed = Gtk.Fixed()
        self.add(self.fixed)
        self.fixed.set_size_request(self.p(WIDTH+2*PAD), self.p(HEIGHT+2*PAD))
        self.logo = self.image(322, 12, 40)
        self.pin = self.image(17, 16, 19)
        self.city = self.label(41, 25, 115, 16, 700, 0)
        self.city.set_ellipsize(Pango.EllipsizeMode.END)
        self.city.set_max_width_chars(1)
        self.location_button = Gtk.Button()
        self.location_button.set_name("open-location")
        self.location_button.set_size_request(self.p(147),self.p(33))
        self.location_button.connect("clicked",lambda *_: self.owner.location_settings())
        self.location_button.connect("enter-notify-event",self.pointer)
        self.location_button.connect("leave-notify-event",self.pointer)
        self.put(self.location_button,12,7)
        self.title = self.label(167, 21, 144, 24, 800, 1, "سكينة")
        self.date = self.label(117, 47, 194, 13, 600, 1)
        self.next_label = self.label(214, 82, 147, 14, 600, .5, "الصلاة القادمة")
        self.name = self.label(214, 108, 147, 27, 800)
        self.event = self.label(214, 136, 147, 18, 700, numeric=True)
        self.remaining = self.label(13, 82, 199, 14, 600, .5, "الوقت المتبقي")
        self.counter = self.label(13, 114, 199, 32, 800, numeric=True)
        self.heading = self.label(12, 191, 350, 17, 800, 1, "مواقيت اليوم")
        self.lines = []
        for i, name in enumerate(core.ROWS):
            y = 220 + 32*i
            self.lines.append((self.image(313, y-12, 24),
                               self.label(143, y, 152, 16, 700, 1, name),
                               self.label(22, y, 111, 16, 700, 0, numeric=True)))
        self.settings = self.button(262, 102, "الإعدادات", self.owner.settings)
        self.pause = self.button(85, 177, "", self.pause_clicked)
        self.exit = self.button(11, 74, "خروج", self.owner.exit)
        self.fixed.show_all()

    def p(self, n):
        return round(n*self.factor)

    def put(self, widget, x, y):
        self.fixed.put(widget, self.p(PAD+x), self.p(PAD+y))

    def image(self, x, y, size):
        image = Gtk.Image()
        image.set_size_request(self.p(size), self.p(size))
        self.put(image, x, y)
        return image

    def label(self, x, center, width, size, weight, align=.5, text="", numeric=False):
        label = Gtk.Label(label=text)
        if numeric:
            label.set_direction(Gtk.TextDirection.LTR)
        label.set_xalign(align if numeric else 1-align)
        label.set_size_request(self.p(width), -1)
        label.set_single_line_mode(True)
        label.spec = size, weight
        self.style(label, "#FFFFFF")
        self.put(label, x, center)
        label.show()
        h = label.get_preferred_height()[1]
        self.fixed.move(label, self.p(PAD+x), self.p(PAD+center)-h//2)
        return label

    def style(self, label, fg, weight=None):
        size, normal = label.spec
        attrs = Pango.AttrList()
        attrs.insert(Pango.attr_family_new("Cairo"))
        attrs.insert(Pango.attr_size_new_absolute(self.p(size)*Pango.SCALE))
        attrs.insert(Pango.attr_weight_new(Pango.Weight(weight or normal)))
        attrs.insert(Pango.attr_font_features_new("tnum"))
        if size == 32:
            attrs.insert(Pango.attr_letter_spacing_new(round(self.factor * Pango.SCALE)))
        attrs.insert(Pango.attr_foreground_new(*(v*257 for v in bytes.fromhex(fg[1:]))))
        label.set_attributes(attrs)

    def button(self, x, w, title, callback):
        btn = Gtk.Button()
        btn.set_relief(Gtk.ReliefStyle.NONE)
        btn.set_size_request(self.p(w), self.p(39))
        btn.connect("clicked", lambda *_: callback())
        btn.connect("enter-notify-event", self.pointer)
        btn.connect("leave-notify-event", self.pointer)
        box = Gtk.Box(spacing=self.p(5), halign=Gtk.Align.CENTER)
        btn.icon = Gtk.Image()
        btn.text = Gtk.Label(label=title)
        btn.text.spec = (13, 700)
        box.add(btn.icon)
        box.add(btn.text)
        btn.add(box)
        self.put(btn, x, 407)
        return btn

    @staticmethod
    def pointer(widget, event):
        cursor = None
        if event.type == Gdk.EventType.ENTER_NOTIFY:
            cursor = Gdk.Cursor.new_from_name(widget.get_display(), "pointer")
        widget.get_window().set_cursor(cursor)

    def refresh(self):
        cfg = self.owner.display_config
        t = core.local_now(cfg)
        name, event = core.upcoming(t, cfg)
        self.counter.set_text(core.countdown(t, event))
        paused = self.owner.state.paused(t)
        data = core.daily(t.date(),cfg)
        loc = places.active(cfg)
        key = (t.date(), name, event, loc, data,
               cfg["time_format"], paused, self.owner.dark, self.get_scale_factor())
        if key == self.last:
            return
        self.last = key
        self.palette = DARK if self.owner.dark else LIGHT
        bg, fg, sub, line, mint, accent, button = self.palette
        self.city.set_text(loc.city if loc else "")
        full = loc.label if loc else "الموقع الجغرافي"
        self.location_button.set_tooltip_text(full)
        self.location_button.get_accessible().set_name(full)
        self.city.set_tooltip_text(full)
        self.date.set_text(core.arabic_date(t))
        self.date.set_tooltip_text(core.hijri_date(t.date()))
        self.name.set_text(name if event else "غير متاح")
        self.event.set_text(core.marked(event,cfg["time_format"],core.is_estimated(t,cfg,event)))
        self.heading.set_tooltip_text(data.note or None)
        self.name.set_tooltip_text(data.note or None)
        for label in (self.city, self.title, self.heading):
            self.style(label, fg)
        self.style(self.date, sub)
        self.style(self.counter, "#FFE38A")
        set_icon(self.logo, "sakinah", self.p(40))
        set_icon(self.pin, "location", self.p(19), accent)
        self.active = core.ROWS.index(name) if name in core.ROWS and event in data.rows else -1
        events = core.rows(t.date(), cfg)
        for i, (icon, title, value) in enumerate(self.lines):
            active = i == self.active
            value.set_text(core.marked(events[i],cfg["time_format"],i in data.estimated))
            value.set_tooltip_text(data.note if i in data.estimated or not event else None)
            tint = accent if active else sub
            self.style(title, tint, 800 if active else 700)
            self.style(value, tint, 800 if active else 700)
            set_icon(icon, ICONS[i], self.p(24), tint)
        self.pause.text.set_text("استئناف الأذكار" if paused else "إيقاف الأذكار مؤقتًا")
        for btn, image in ((self.exit, "power"), (self.settings, "settings"),
                           (self.pause, "resume" if paused else "pause")):
            self.style(btn.text, button)
            btn.get_accessible().set_name(btn.text.get_text())
            set_icon(btn.icon, image, self.p(19), button)
        self.art = None
        self.queue_draw()

    def draw_background(self, widget, cr):
        if not self.last:
            return False
        if self.art is None:
            scale = self.get_scale_factor()
            self.art = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.p(WIDTH+2*PAD)*scale,
                                          self.p(HEIGHT+2*PAD)*scale)
            self.art.set_device_scale(scale, scale)
            ctx = cairo.Context(self.art)
            ctx.scale(self.factor, self.factor)
            ctx.translate(PAD, PAD)
            self.paint(ctx, scale*self.factor)
            if not self.get_screen().is_composited():
                self.shape_combine_region(Gdk.cairo_region_create_from_surface(self.art))
        cr.save()
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_surface(self.art)
        cr.paint()
        cr.restore()
        return False

    def paint(self, cr, scale):
        bg, fg, sub, line, mint, accent, button = self.palette
        if self.get_screen().is_composited():
            for d in range(12, 0, -1):
                rounded(cr, -d, 3-d, WIDTH+2*d, HEIGHT+2*d, 18+d)
                cr.set_source_rgba(0, 0, 0, .024*(13-d)/12)
                cr.fill()
        rounded(cr, .5, .5, WIDTH-1, HEIGHT-1, 18)
        color(cr, bg)
        cr.fill_preserve()
        cr.set_line_width(1)
        color(cr, "#E7E7E7" if self.palette == LIGHT else line)
        cr.stroke()
        tip = self.tip/self.factor-PAD
        cr.save()
        if self.edge in ("left", "right"):
            cr.translate(0 if self.edge=="left" else WIDTH, tip)
            cr.rotate(math.pi/2 if self.edge=="left" else -math.pi/2)
        else:
            cr.translate(tip, 0 if self.edge=="top" else HEIGHT)
            if self.edge == "top":
                cr.rotate(math.pi)
        cr.move_to(-10, -1.5)
        cr.line_to(0, 11)
        cr.line_to(10, -1.5)
        color(cr, bg)
        cr.fill()
        cr.restore()
        draw_card(cr, 12, 66, 350, 106, scale)
        color(cr, "#AFFFD2", .65)
        cr.rectangle(212, 81, 1, 60)
        cr.fill()
        for i in range(6):
            y = 204+i*32
            if i == self.active:
                rounded(cr, 12, y, 350, 32, 9)
                color(cr, mint)
                cr.fill()
                cr.arc(351, y+16, 4, 0, math.tau)
                color(cr, "#00723D" if self.palette == LIGHT else accent)
                cr.fill()
            elif i and i-1 != self.active:
                color(cr, line)
                cr.rectangle(13, y, 348, 1)
                cr.fill()
        color(cr, line)
        cr.rectangle(13, 403, 348, 1)
        cr.fill()

    def open_at(self, x, y):
        area, anchor = monitor_anchor(x, y)
        factor = min(1, area[2]/(WIDTH+2*PAD), area[3]/(HEIGHT+2*PAD))
        self.build(factor)
        left, top, self.edge, self.tip = placement(area, anchor, self.p(WIDTH+2*PAD),
                                                   self.p(HEIGHT+2*PAD))
        self.art = None
        self.refresh()
        self.move(left, top)
        self.show_all()
        self.present_with_time(Gdk.CURRENT_TIME)
        if not self.timer:
            self.schedule_tick()

    def schedule_tick(self):
        self.timer = GLib.timeout_add(1005-int(time.time()*1000)%1000, self.tick)

    def tick(self):
        self.timer = None
        if self.get_visible():
            self.refresh()
            self.schedule_tick()
        return False

    def key(self, widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.hide()
            return True
        return False

    def blur(self, *_):
        # A quick hide/show may leave an old FocusOut ahead of the new FocusIn.
        if self.get_mapped() and not self.menu and not self.blur_source:
            self.blur_source = GLib.idle_add(self.check_focus)
        return False

    def check_focus(self):
        self.blur_source = None
        if self.get_mapped() and not self.has_toplevel_focus() and not self.menu:
            self.blurred = time.monotonic()
            self.hide()
        return False

    def hidden(self, *_):
        if self.blur_source:
            GLib.source_remove(self.blur_source)
            self.blur_source = None
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = None
        if self.menu:
            self.menu.popdown()

    def pause_clicked(self):
        if self.owner.state.paused(core.now()):
            self.owner.pause(0)
        elif not self.menu and self.get_mapped():
            self.menu = self.owner.pause_menu()
            self.menu.attach_to_widget(self.pause, None)
            self.menu.connect("deactivate", self.menu_closed)
            self.menu.popup_at_widget(self.pause, Gdk.Gravity.NORTH, Gdk.Gravity.SOUTH,
                                      Gtk.get_current_event())

    def menu_closed(self, menu):
        self.menu = None
        menu.detach()
        GLib.idle_add(menu.destroy)

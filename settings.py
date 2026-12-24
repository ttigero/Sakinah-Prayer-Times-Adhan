# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Arabic settings and the main prayer-time view."""
import time

from gi.repository import Gtk, GLib, Gdk
import sakinah as core
import places
import prayers
from visuals import draw_card, set_icon
from popup import ICONS

INTERVALS = (5, 10, 15, 20, 30, 45, 60)
PRESETS = {"جميع الأذكار": core.CATEGORIES, "الاستغفار فقط": core.CATEGORIES[:1],
           "التسبيح والتحميد": core.CATEGORIES[1:3], "الصلاة على النبي": core.CATEGORIES[5:6],
           "الأدعية": core.CATEGORIES[7:8], "اختيار مخصص": ()}
REPOSITORY = "https://github.com/ttigero/Sakinah-Prayer-Times-Adhan"


def documentation():
    root = core.SCRIPT.parent
    if (root / "LICENSE").is_file():
        return root
    # Also works in an unpacked Debian package, without using the host's files.
    return root.parent / "doc" / "sakinah"


def vbox(gap=0):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=gap)


def label(text="", name="", x=0):
    item = Gtk.Label(label=text, xalign=x)
    if name:
        item.set_name(name)
    return item


def button(title, action):
    btn = Gtk.Button.new_with_label(title)
    btn.connect("clicked", lambda *_: action())
    return btn


def switch(value):
    return Gtk.Switch(active=value, valign=Gtk.Align.CENTER)


def combo(values, index):
    field = Gtk.ComboBoxText()
    for value in values:
        field.append_text(str(value))
    field.set_active(index)
    return field


def spin(a, b, val):
    field = Gtk.SpinButton.new_with_range(a, b, 1)
    field.set_direction(Gtk.TextDirection.LTR)
    field.set_numeric(True)
    field.set_width_chars(3)
    field.set_value(val)
    return field


def row(parent, text, control, second=None):
    line = Gtk.Box(spacing=10)
    title = label(text)
    title.set_mnemonic_widget(control)
    line.pack_start(title, True, True, 0)
    if second:
        line.add(second)
    line.add(control)
    parent.add(line)
    return line


def card(page):
    box = vbox(10)
    box.set_name("group")
    page.pack_start(box, False, False, 0)
    return box


def visible(widget, show):
    widget.set_no_show_all(not show)
    if show:
        widget.show_all()
    else:
        widget.hide()


class QuietTime(Gtk.Box):
    def __init__(self, text, fmt):
        super().__init__(spacing=4)
        self.set_direction(Gtk.TextDirection.LTR)
        self.hours = spin(0, 23, int(text[:2]))
        self.minutes = spin(0, 59, int(text[-2:]))
        self.minutes.connect("output", self.pad)
        self.hours.connect("output", self.pad)
        self.hours.set_width_chars(2)
        self.minutes.set_width_chars(2)
        self.set_name("quiet")
        self.period = combo(["ص", "م"], 0)
        self.add(self.hours)
        self.add(label(":"))
        self.add(self.minutes)
        self.add(self.period)
        self.fmt = 24
        self.format(fmt)

    def pad(self, widget):
        widget.set_text(f"{widget.get_value_as_int():02d}")
        return True

    def hour(self):
        h = self.hours.get_value_as_int()
        return h if self.fmt == 24 else h%12 + self.period.get_active()*12

    def format(self, fmt):
        h = self.hour()
        self.fmt = fmt
        self.hours.set_range(*((1, 12) if fmt == 12 else (0, 23)))
        self.hours.set_value((h%12 or 12) if fmt == 12 else h)
        self.period.set_active(h//12)
        visible(self.period, fmt == 12)

    def value(self):
        return f"{self.hour():02d}:{self.minutes.get_value_as_int():02d}"


class About(Gtk.Dialog):
    """Keep the license, privacy notice and resource credits available offline."""
    def __init__(self, parent):
        super().__init__(title="حول سكينة", transient_for=parent, modal=True,
                         destroy_with_parent=True)
        self.add_button("إغلاق", Gtk.ResponseType.CLOSE)
        self.connect("response", lambda dialog, *_: dialog.destroy())
        box = self.get_content_area()
        box.set_border_width(18)
        box.set_spacing(8)
        logo = Gtk.Image()
        set_icon(logo, "sakinah", 64)
        box.add(logo)
        box.add(label("سكينة  ·  Sakinah", "brand", .5))
        box.add(label("الإصدار  ⁦" + core.VERSION + "⁩    •    المطوّر  ⁦Hamza Obiedat⁩", "", .5))
        for line in ("Copyright (C) 2026 Hamza Obiedat", "GNU GPL v3.0 only  ·  GPL-3.0-only"):
            text = label(line, "sub", .5)
            text.set_direction(Gtk.TextDirection.LTR)
            box.add(text)
        box.add(label("تُحسب المواقيت محليًا. خدمات الموقع اختيارية.", "sub", .5))
        links = Gtk.Box(spacing=8, homogeneous=True)
        for name, target in (("زيارة GitHub", REPOSITORY),
                             ("الإبلاغ عن مشكلة", REPOSITORY + "/issues/new")):
            links.add(Gtk.LinkButton.new_with_label(target, name))
        box.add(links)
        docs = Gtk.Box(spacing=8, homogeneous=True)
        for title, filename in (("عرض الترخيص", "LICENSE"),
                                ("المصادر والتراخيص", "THIRD_PARTY_NOTICES.md"),
                                ("سياسة الخصوصية", "PRIVACY.md")):
            docs.add(button(title, lambda t=title, f=filename: self.show_text(t, f)))
        box.add(docs)

    def show_text(self, title, filename):
        dialog = Gtk.Dialog(title=title, transient_for=self, modal=True, destroy_with_parent=True)
        dialog.add_button("إغلاق", Gtk.ResponseType.CLOSE)
        dialog.connect("response", lambda widget, *_: widget.destroy())
        dialog.set_default_size(660, 480)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        dialog.get_content_area().pack_start(scroll, True, True, 0)
        view = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR,
                            left_margin=20, right_margin=20, top_margin=12, bottom_margin=12)
        if filename != "PRIVACY.md":
            view.set_direction(Gtk.TextDirection.LTR)
        try:
            text = (documentation() / filename).read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            text = "تعذّرت قراءة المستند. تحقق من اكتمال تثبيت سكينة."
        view.get_buffer().set_text(text)
        scroll.add(view)
        dialog.show_all()
        return dialog


class Settings(Gtk.Window):
    def __init__(self, owner):
        super().__init__(title="سكينة")
        self.owner = owner
        self.timer = self.last = None
        self.set_default_size(656, 636)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_icon_from_file(core.ICON)
        self.connect("delete-event", lambda *_: self.hide_on_delete())
        self.minimized = False
        self.connect("window-state-event", self.window_state)
        self.connect("hide", self.on_hide)
        self.connect("show", self.view_changed)
        self.connect("notify::scale-factor", self.rescale)
        cfg = owner.cfg
        body = vbox(12)
        body.set_border_width(18)
        self.add(body)
        header = Gtk.Box(spacing=11)
        self.logo = Gtk.Image()
        set_icon(self.logo, "sakinah", 42)
        header.add(self.logo)
        titles = vbox()
        titles.add(label("سكينة", "brand"))
        self.date = label("", "sub")
        titles.add(self.date)
        header.pack_start(titles, True, True, 0)
        self.city = Gtk.ComboBoxText()
        self.city.set_valign(Gtk.Align.CENTER)
        header.add(label("المدينة", "sub"))
        header.add(self.city)
        body.add(header)
        self.pages = Gtk.Stack()
        self.pages.set_homogeneous(False)
        tabs = Gtk.StackSwitcher(stack=self.pages, homogeneous=False)
        tabs.set_name("tabs")
        body.add(tabs)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(self.pages)
        body.pack_start(scroll, True, True, 0)
        self.home()
        from location_ui import LocationPane
        self.geo = LocationPane(self,cfg)
        self.prayers(cfg)
        self.athkar(cfg)
        self.appearance(cfg)
        self.general(cfg)
        self.status = label("احفظ التغييرات لتطبيقها في الخلفية.", "sub")
        self.status.set_line_wrap(True)
        self.status.set_max_width_chars(38)
        footer = Gtk.Box(spacing=10)
        self.save = button("حفظ وتطبيق", self.commit)
        self.save.set_name("save")
        footer.add(self.save)
        footer.pack_start(self.status, True, True, 0)
        footer.add(button("تجربة الإشعار", owner.test))
        body.add(footer)
        self.pages.connect("notify::visible-child", self.view_changed)
        for field in (self.method,self.asr,self.high,self.fmt,self.mode):
            field.connect("changed", self.preview)
        self.fixed_isha.connect("notify::active",self.preview)
        for field in [*self.offsets,self.fajr_angle,self.isha_angle,self.isha_minutes]:
            field.connect("value-changed", self.preview)
        self.select.connect("changed", self.select_changed)
        self.interval.connect("changed", self.interval_changed)
        self.quiet.connect("notify::active", self.quiet_changed)
        self.select_changed()
        self.interval_changed()
        self.quiet_changed()
        self.calculation_controls()

    def calculation_controls(self):
        custom = self.method.get_active_id()=="custom"
        visible(self.custom_method,custom)
        visible(self.angle_row,not self.fixed_isha.get_active())
        visible(self.interval_row,self.fixed_isha.get_active())

    def reset_method(self):
        self.method.set_active_id("auto")
        self.asr.set_active(0)
        self.high.set_active_id("auto")
        self.fixed_isha.set_active(False)
        for field in self.offsets:
            field.set_value(0)
        self.preview()

    def page(self, key, title):
        panel = vbox(10)
        self.pages.add_titled(panel, key, title)
        return panel

    def home(self):
        page = self.page("home", "الرئيسية")
        banner = Gtk.Overlay()
        art = Gtk.DrawingArea()
        art.connect("draw", self.banner)
        art.set_size_request(-1, 112)
        banner.add(art)
        grid = Gtk.Box(homogeneous=True)
        grid.set_name("hero")
        for title in ("الصلاة القادمة", "الوقت المتبقي"):
            col = vbox()
            col.set_valign(Gtk.Align.CENTER)
            col.add(label(title, "kicker", .5))
            current = label("", "upcoming" if not grid.get_children() else "clock", .5)
            if not grid.get_children():
                self.next = current
            else:
                self.counter = current
                self.counter.set_direction(Gtk.TextDirection.LTR)
            col.add(current)
            grid.add(col)
        banner.add_overlay(grid)
        page.add(banner)
        box = vbox()
        box.set_name("today")
        page.add(box)
        self.rows = []
        for name in core.ROWS:
            line = Gtk.Box(spacing=12)
            image = Gtk.Image()
            line.add(image)
            line.pack_start(label(name), True, True, 0)
            value = label()
            value.set_direction(Gtk.TextDirection.LTR)
            line.add(value)
            line.set_size_request(-1, 36)
            box.add(line)
            self.rows.append((line, image, value))
        link = Gtk.LinkButton.new_with_label("https://awqaf.gov.jo/ar/Pages/PrayerTime", "تقويم الأوقاف")
        self.local_link = link
        self.home_note = row(page,"",link).get_children()[0]
        self.home_note.set_line_wrap(True)
        self.home_note.set_max_width_chars(55)

    def banner(self, widget, cr):
        draw_card(cr, 0, 0, widget.get_allocated_width(), widget.get_allocated_height(),
                  widget.get_scale_factor())

    def prayers(self, cfg):
        page = self.page("prayers", "إعدادات الصلاة")
        self.prayer = switch(cfg["prayers"])
        group = card(page)
        row(group, "إشعار عند دخول وقت الصلاة", self.prayer)
        group.add(label("إعدادات حساب مواقيت الصلاة","section"))
        self.method = Gtk.ComboBoxText()
        self.method.append("auto","تلقائي حسب الدولة")
        for key,profile in prayers.PROFILES.items():
            self.method.append(key,profile.name)
        self.method.set_active_id(cfg["method"])
        row(group,"طريقة الحساب",self.method)
        self.method_hint = label("","sub")
        group.add(self.method_hint)
        preview = Gtk.Box(homogeneous=True)
        preview.set_name("times-preview")
        self.method_times = []
        for name in core.ROWS:
            column = vbox()
            column.add(label(name,"sub",.5))
            value = label("","preview-time",.5)
            value.set_direction(Gtk.TextDirection.LTR)
            column.add(value)
            self.method_times.append(value)
            preview.pack_start(column,True,True,0)
        group.add(preview)
        self.custom_method = vbox(8)
        group.add(self.custom_method)
        def angle(value):
            field = Gtk.SpinButton.new_with_range(1,30,.1)
            field.set_digits(2)
            field.set_direction(Gtk.TextDirection.LTR)
            field.set_value(value)
            return field
        self.fajr_angle = angle(cfg["fajr_angle"])
        self.isha_angle = angle(cfg["isha_angle"])
        self.fixed_isha = switch(cfg["fixed_isha"])
        self.isha_minutes = spin(1,300,cfg["isha_minutes"])
        row(self.custom_method,"زاوية الفجر",self.fajr_angle)
        row(self.custom_method,"مدة ثابتة بعد المغرب",self.fixed_isha)
        self.angle_row = row(self.custom_method,"زاوية العشاء",self.isha_angle)
        self.interval_row = row(self.custom_method,"المدة بين المغرب والعشاء بالدقائق",self.isha_minutes)
        self.asr = combo(["الجمهور (الشافعي والمالكي والحنبلي)","الحنفي"],cfg["asr"]-1)
        row(group,"طريقة حساب صلاة العصر",self.asr)
        self.high = Gtk.ComboBoxText()
        for key,text in prayers.HIGH.items():
            self.high.append(key,text)
        self.high.set_active_id(cfg["high"])
        row(group,"طريقة حساب المناطق ذات خطوط العرض المرتفعة",self.high)
        self.method_note = label("","sub")
        self.method_note.set_line_wrap(True)
        self.method_note.set_max_width_chars(62)
        group.add(self.method_note)
        group.add(button("استعادة الطريقة الموصى بها وتصفير التعديلات",self.reset_method))
        pane = card(page)
        pane.add(label("تعديل مواقيت الصلاة بالدقائق", "section"))
        pane.add(label("القيمة الموجبة تؤخّر الموعد والسالبة تقدّمه. تبقى التعديلات عند تغيير المدينة.", "sub"))
        self.offsets = []
        self.adjusted = []
        for name, value in zip(core.PRAYERS, cfg["adjust"]):
            field = spin(-30, 30, value)
            clock = label()
            clock.set_direction(Gtk.TextDirection.LTR)
            row(pane, name, field, clock)
            self.offsets.append(field)
            self.adjusted.append(clock)

    def athkar(self, cfg):
        page = self.page("athkar", "إعدادات الأذكار")
        group = card(page)
        self.enabled = switch(cfg["dhikr"])
        self.pause = button("", self.pause_clicked)
        row(group, "تفعيل التذكير بالأذكار", self.enabled, self.pause)
        self.minutes = spin(1, 720, cfg["minutes"])
        presets = ["5 دقائق"] + [f"{n} دقيقة" for n in INTERVALS[1:]] + ["مخصص"]
        presets[1] = "10 دقائق"
        self.interval = combo(presets, INTERVALS.index(cfg["minutes"]) if cfg["minutes"] in INTERVALS else 7)
        row(group, "الفترة الزمنية بين التذكيرات", self.interval, self.minutes)
        index = next((i for i, items in enumerate(PRESETS.values())
                      if set(items) == set(cfg["categories"])), len(PRESETS)-1)
        self.select = combo(PRESETS, index)
        row(group, "نوع الأذكار", self.select)
        self.custom = Gtk.Grid(column_homogeneous=True, column_spacing=6, row_spacing=5)
        self.checks = []
        for i, title in enumerate(core.CATEGORIES):
            field = Gtk.CheckButton.new_with_label(title)
            field.set_active(title in cfg["categories"])
            self.custom.attach(field, i%3, i//3, 1, 1)
            self.checks.append(field)
        group.add(self.custom)
        self.order = combo(["عشوائي دون تكرار", "بالتتابع"], int(cfg["order"] == "ordered"))
        row(group, "ترتيب الأذكار", self.order)
        quiet = card(page)
        self.quiet = switch(cfg["quiet"])
        row(quiet, "ساعات الهدوء", self.quiet)
        self.start = QuietTime(cfg["quiet_from"], cfg["time_format"])
        self.end = QuietTime(cfg["quiet_to"], cfg["time_format"])
        self.range = Gtk.Box(spacing=8)
        for text, widget in (("من", self.start), ("إلى", self.end)):
            self.range.pack_start(label(text), True, True, 0)
            self.range.add(widget)
        quiet.add(self.range)
        row(page, "لا تؤثر ساعات الهدوء أو الإيقاف المؤقت على إشعارات الصلاة.",
            button("تجربة إشعار عشوائي", self.try_random))

    def appearance(self, cfg):
        page = self.page("appearance", "المظهر")
        group = card(page)
        self.mode = combo(["حسب النظام", "الوضع الفاتح", "الوضع الداكن"],
                          ["system", "light", "dark"].index(cfg["appearance"]))
        self.fmt = combo(["12 ساعة", "24 ساعة"], int(cfg["time_format"] == 24))
        row(group, "مظهر التطبيق", self.mode)
        row(group, "نظام عرض الوقت", self.fmt)
        self.preview_time = label("", "section")
        self.preview_time.set_direction(Gtk.TextDirection.LTR)
        row(group, "معاينة وقت الصلاة القادمة", self.preview_time)
        page.add(button("عرض مواقيت الصلاة", self.owner.toggle))

    def general(self, cfg):
        page = self.page("general", "عام")
        group = card(page)
        self.login = switch(core.START.exists())
        self.tray_only = switch(cfg["start_in_tray"])
        row(group, "التشغيل عند تسجيل الدخول", self.login)
        row(group, "بدء التشغيل التلقائي في علبة النظام", self.tray_only)
        group.add(label("عند إغلاق النافذة تستمر التذكيرات في الخلفية.", "sub"))
        self.about_button = button("حول سكينة", lambda: About(self).show_all())
        row(card(page), "سكينة  •  " + core.VERSION, button("خروج", self.owner.exit), self.about_button)

    def interval_changed(self, *_):
        visible(self.minutes, self.interval.get_active() == len(INTERVALS))

    def select_changed(self, *_):
        visible(self.custom, self.select.get_active() == len(PRESETS)-1)

    def quiet_changed(self, *_):
        visible(self.range, self.quiet.get_active())

    def categories(self):
        items = PRESETS[self.select.get_active_text()]
        return list(items) or [c for c, w in zip(core.CATEGORIES, self.checks) if w.get_active()]

    def try_random(self):
        cats = self.categories()
        if not cats:
            self.status.set_text("اختر فئة واحدة على الأقل.")
            return
        self.owner.test(True, cats)

    def pause_clicked(self):
        if self.owner.state.paused(core.now()):
            self.owner.pause(0)
        else:
            menu = self.owner.pause_menu()
            menu.attach_to_widget(self.pause, None)
            menu.connect("deactivate", lambda _: GLib.idle_add(menu.destroy))
            menu.popup_at_widget(self.pause, Gdk.Gravity.SOUTH, Gdk.Gravity.NORTH, Gtk.get_current_event())

    def selected(self):
        idx = self.interval.get_active()
        return dict(self.geo.selected(self.owner.cfg), prayers=self.prayer.get_active(),
                    method=self.method.get_active_id(),asr=self.asr.get_active()+1,high=self.high.get_active_id(),
                    fajr_angle=self.fajr_angle.get_value(),isha_angle=self.isha_angle.get_value(),
                    fixed_isha=self.fixed_isha.get_active(),isha_minutes=self.isha_minutes.get_value_as_int(),
                    dhikr=self.enabled.get_active(), adjust=[s.get_value_as_int() for s in self.offsets],
                    minutes=INTERVALS[idx] if idx < len(INTERVALS) else self.minutes.get_value_as_int(),
                    time_format=(12, 24)[self.fmt.get_active()],
                    appearance=("system", "light", "dark")[self.mode.get_active()],
                    categories=self.categories(), order=("shuffle", "ordered")[self.order.get_active()],
                    quiet=self.quiet.get_active(), quiet_from=self.start.value(), quiet_to=self.end.value(),
                    start_in_tray=self.tray_only.get_active())

    def preview(self, *_):
        self.calculation_controls()
        cfg = self.selected()
        self.start.format(cfg["time_format"])
        self.end.format(cfg["time_format"])
        if not cfg["categories"]:
            cfg["categories"] = self.owner.cfg["categories"]
        self.owner.preview(cfg)
        if cfg != self.owner.cfg:
            self.status.set_text("احفظ التغييرات لتطبيقها في الخلفية.")

    def commit(self):
        for field in [*self.offsets, self.minutes, self.fajr_angle, self.isha_angle, self.isha_minutes,
                      self.start.hours, self.start.minutes,
                      self.end.hours, self.end.minutes]:
            field.update()
        cfg = self.selected()
        if not cfg["categories"]:
            self.status.set_text("اختر فئة واحدة على الأقل.")
            return
        if cfg["quiet"] and cfg["quiet_from"] == cfg["quiet_to"]:
            self.status.set_text("اختر وقتين مختلفين لساعات الهدوء.")
            return
        if places.active(cfg) and not core.daily(core.local_now(cfg).date(),cfg).times[0]:
            self.status.set_text(prayers.INVALID)
            return
        try:
            self.owner.apply(cfg, self.login.get_active())
            self.status.set_text("تم الحفظ. يمكنك إغلاق النافذة.")
        except (OSError, ValueError) as exc:
            self.status.set_text("تعذّر الحفظ. " + str(exc))

    def refresh(self):
        cfg = self.owner.display_config
        t = core.local_now(cfg)
        name, event = core.upcoming(t, cfg)
        fmt = cfg["time_format"]
        paused = self.owner.state.paused(t)
        loc = places.active(cfg)
        data = core.daily(t.date(),cfg)
        profile = prayers.profile_for(loc,cfg)
        key = (t.date(), name, event, loc, data, profile, fmt,
               paused, self.owner.dark, self.get_scale_factor())
        self.counter.set_text(core.countdown(t, event))
        if self.last == key:
            return
        self.last = key
        self.geo.refresh()
        visible(self.local_link, bool(loc and loc.code=="JO"))
        self.home_note.set_text(data.note or "مواقيت فلكية تقريبية حسب توقيت المدينة. راجع التقويم المحلي.")
        self.method_hint.set_text("الطريقة الفعّالة    •    "+profile.name if loc else prayers.NO_LOCATION)
        self.method_note.set_text(data.note or "المواقيت المحسوبة تقريبية وقد تختلف عن التقويم الرسمي.")
        self.pause.set_label("استئناف الأذكار" if paused else "إيقاف مؤقت")
        self.date.set_text("  •  ".join(filter(None, (core.arabic_date(t), core.hijri_date(t.date())))))
        display_time = core.marked(event,fmt,core.is_estimated(t,cfg,event))
        self.next.set_text(name + "   \u2066" + display_time + "\u2069")
        self.preview_time.set_text(display_time)
        events = core.rows(t.date(), cfg)
        for i, (line, icon, clock) in enumerate(self.rows):
            active = events[i] == event and event is not None and core.ROWS[i]==name
            line.set_name("active-row" if active else "normal-row")
            color = ("#84E5AD" if active else "#B9C7C0") if self.owner.dark else (
                     "#006837" if active else "#5B7069")
            set_icon(icon, ICONS[i], 21, color)
            text = core.marked(events[i], fmt,i in data.estimated)
            clock.set_text(text)
            self.method_times[i].set_text(text)
        for text, i in zip(self.adjusted, (0,2,3,4,5)):
            text.set_text(core.marked(events[i], fmt,i in data.estimated))

    def rescale(self, *_):
        set_icon(self.logo, "sakinah", 42)
        self.refresh()

    def window_state(self, widget, event):
        if event.changed_mask & Gdk.WindowState.ICONIFIED:
            self.minimized = bool(event.new_window_state & Gdk.WindowState.ICONIFIED)
            self.view_changed()
        return False

    def view_changed(self, *_):
        self.hidden()
        if self.get_visible() and not self.minimized and self.pages.get_visible_child_name() == "home":
            self.tick()

    def tick(self):
        self.refresh()
        self.timer = GLib.timeout_add(1005-int(time.time()*1000)%1000, self.tick)
        return False

    def on_hide(self, *_):
        self.hidden()
        if self.owner.travel.interactive:
            self.owner.travel.cancel()
        self.owner.preview(self.owner.cfg)

    def hidden(self, *_):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = None

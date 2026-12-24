# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Manual city search, permission controls and review of proposed locations."""
from dataclasses import replace
from datetime import datetime
import time
from zoneinfo import available_timezones

from gi.repository import Gtk, GLib, Pango

import places
import providers
import sakinah as core
from settings import label, button, card, combo, row, switch, vbox, visible

HOURS = (0,6,12,24,48,72)


def text_line(text=""):
    line = label(text,"sub")
    line.set_line_wrap(True)
    line.set_max_width_chars(60)
    return line


def bounded(text, count=30):
    return text if len(text)<=count else text[:count-1]+"…"


class Picker:
    """Two paged prefix indexes, with explicit selection before changing coordinates."""
    def __init__(self, parent, title, lookup, changed):
        self.lookup,self.changed = lookup,changed
        self.page = 0
        self.results = []
        self.entry = Gtk.SearchEntry(placeholder_text="بحث بالعربية أو الإنجليزية")
        self.entry.set_width_chars(20)
        row(parent,title,self.entry)
        bar = Gtk.Box(spacing=6)
        self.list = Gtk.ComboBoxText()
        self.list.connect("changed",self.pick)
        self.list.set_hexpand(True)
        self.back = button("السابق",lambda:self.load(self.page-1))
        self.more = button("التالي",lambda:self.load(self.page+1))
        for widget in (self.list,self.back,self.more):
            bar.add(widget)
        parent.add(bar)
        self.entry.connect("search-changed",lambda *_:self.load())

    def load(self,page=0):
        self.page = page
        self.list.remove_all()
        self.results = self.lookup(self.entry.get_text(),page)
        for title,value in self.results:
            self.list.append_text(bounded(title,45))
        self.back.set_sensitive(page>0)
        self.more.set_sensitive(len(self.results)==30)
        if not self.results:
            self.list.append_text("لا توجد نتائج")
            self.list.set_active(0)
        elif len(self.results)==1 and self.entry.get_text().strip():
            self.list.set_active(0)
        else:
            self.list.prepend_text("اختر من النتائج")
            self.list.set_active(0)

    def pick(self,*_):
        i = self.list.get_active() - int(len(self.list.get_model())>len(self.results))
        if 0<=i<len(self.results):
            self.changed(self.results[i][1])


class ManualDialog(Gtk.Dialog):
    def __init__(self,window,loc):
        super().__init__(title="اختيار الموقع يدويًا",transient_for=window,modal=True)
        self.add_button("إلغاء",Gtk.ResponseType.CANCEL)
        self.add_button("معاينة الموقع",Gtk.ResponseType.OK).set_name("save")
        self.set_default_size(550,650)
        panel = self.get_content_area()
        panel.set_border_width(15)
        panel.set_spacing(10)
        outer = Gtk.ScrolledWindow()
        outer.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        panel.pack_start(outer,True,True,0)
        body = vbox(10)
        outer.add(body)
        self.filter_code = self.code = self.country_name = ""
        self.chosen = None
        self.updating = False
        self.zone_timer = None
        box = card(body)
        self.countries = Picker(box,"الدولة",self.country_search,self.country_changed)
        self.countries.entry.set_placeholder_text("جميع الدول")
        self.countries.entry.connect("search-changed",self.clear_filter)
        self.cities = Picker(box,"المدينة",self.city_search,self.city_changed)
        self.selection = text_line("يمكن البحث عن مدينة في جميع الدول.")
        box.add(self.selection)
        custom = card(body)
        custom.add(label("الموقع والإحداثيات", "section"))
        self.city = Gtk.Entry(max_length=120)
        row(custom,"اسم المدينة",self.city)
        self.lat = Gtk.Entry(width_chars=18,placeholder_text="−90 … 90")
        self.lon = Gtk.Entry(width_chars=18,placeholder_text="−180 … 180")
        for field,title in ((self.lat,"خط العرض"),(self.lon,"خط الطول")):
            field.set_direction(Gtk.TextDirection.LTR)
            row(custom,title,field)
            field.connect("changed",self.coordinate_changed)
        self.zone = Gtk.ComboBoxText.new_with_entry()
        self.zone.set_direction(Gtk.TextDirection.LTR)
        model = self.zone.get_model()
        for tz in sorted(available_timezones()-{"localtime","posixrules"}):
            self.zone.append_text(tz)
        entry = self.zone.get_child()
        entry.set_width_chars(25)
        completion = Gtk.EntryCompletion()
        completion.set_model(model)
        completion.set_text_column(0)
        entry.set_completion(completion)
        self.override = switch(False)
        row(custom,"تجاوز المنطقة الزمنية",self.override)
        self.override.connect("notify::active",self.toggle_zone)
        row(custom,"المنطقة الزمنية",self.zone)
        self.zone.set_sensitive(False)
        self.message = text_line()
        panel.add(self.message)
        self.countries.load()
        if loc:
            self.city_changed(loc)
        self.cities.load()
        self.connect("destroy",self.cancel_timer)

    def country_search(self,text,page):
        return [(ar+" · "+en,(cc,ar)) for cc,ar,en in places.countries(text,page=page)]

    def clear_filter(self,entry):
        if not entry.get_text().strip() and self.filter_code:
            self.filter_code = ""
            self.cities.load()

    def country_changed(self,choice):
        if self.filter_code==choice[0]:
            return
        self.code,self.country_name = choice
        self.filter_code = self.code
        if not self.countries.entry.get_text():
            self.countries.entry.set_text(self.country_name)
        self.selection.set_text(self.country_name+"  •  اختر مدينة أو أدخل الإحداثيات.")
        self.chosen = None
        for field in (self.city,self.lat,self.lon):
            field.set_text("")
        self.cities.entry.set_text("")
        self.cities.load()

    def city_search(self,text,page):
        results = []
        for loc,en in places.search(self.filter_code,text,page=page):
            names = dict.fromkeys((loc.city,en,loc.region,loc.code))
            results.append((" · ".join(filter(None,names)),loc))
        return results

    def city_changed(self,loc):
        self.cancel_timer()
        self.updating = True
        self.chosen = loc
        self.code,self.country_name = loc.code,loc.country
        self.selection.set_text("  •  ".join(filter(None,(loc.label,loc.region))))
        self.city.set_text(loc.city)
        self.lat.set_text(str(loc.latitude))
        self.lon.set_text(str(loc.longitude))
        self.override.set_active(loc.override)
        self.zone.get_child().set_text(loc.timezone)
        self.message.set_text("")
        self.updating = False

    def cancel_timer(self,*_):
        if self.zone_timer:
            GLib.source_remove(self.zone_timer)
            self.zone_timer = None

    def toggle_zone(self,*_):
        self.zone.set_sensitive(self.override.get_active())
        self.coordinate_changed()

    def coordinate_changed(self,*_):
        self.cancel_timer()
        if not self.updating and not self.override.get_active():
            self.zone.get_child().set_text("")
            self.zone_timer = GLib.timeout_add(300,self.resolve_zone)

    def coordinates(self):
        try:
            lat,lon = [float(entry.get_text().replace("−","-").replace(",",".")) for entry in (self.lat,self.lon)]
        except ValueError:
            raise ValueError("أدخل الإحداثيات بالأرقام العشرية.") from None
        places.check_coordinates(lat,lon)
        return lat,lon

    def resolve_zone(self):
        self.zone_timer = None
        try:
            zone = places.timezone_at(*self.coordinates())
            self.zone.get_child().set_text(zone)
            self.message.set_text("حُددت المنطقة الزمنية محليًا.")
        except ValueError as error:
            self.message.set_text(str(error))
        return False

    def value(self):
        lat,lon = self.coordinates()
        city = self.city.get_text().strip()
        if not city or not self.code:
            raise ValueError("اختر الدولة وحدّد اسم المدينة.")
        chosen = self.chosen
        same = chosen and (lat,lon)==(chosen.latitude,chosen.longitude)
        override = self.override.get_active()
        if override:
            zone = self.zone.get_child().get_text().strip()
        elif same and not chosen.override:
            zone = chosen.timezone
        else:
            zone = places.timezone_at(lat,lon)
        source = ("legacy" if chosen and chosen.source=="legacy" else "manual") if same else "coordinates"
        return places.Location(self.country_name,self.code,city,chosen.region if same else "",
                               lat,lon,zone,source,updated=int(time.time()),override=override)

    def choose(self):
        self.show_all()
        while self.run()==Gtk.ResponseType.OK:
            try:
                return self.value()
            except ValueError as error:
                self.message.set_text(str(error))
        return None


class LocationPane:
    def __init__(self, window, cfg):
        self.window = window
        self.travel = window.owner.travel
        self.loading = True
        self.changed = False
        self.probe = None
        self.services = ""
        page = window.page("location","الموقع الجغرافي")
        current = card(page)
        self.automatic = switch(cfg["auto_location"])
        row(current,"تحديد الموقع تلقائيًا",self.automatic)
        self.current = label("","section")
        self.current.set_ellipsize(Pango.EllipsizeMode.END)
        self.current.set_max_width_chars(38)
        row(current,"الموقع الحالي",self.current)
        self.source,self.zone,self.accuracy,self.updated = (label() for _ in range(4))
        self.zone.set_direction(Gtk.TextDirection.LTR)
        for title,value in (("طريقة تحديد الموقع",self.source),("المنطقة الزمنية",self.zone),
                            ("دقة الموقع",self.accuracy),("آخر تحديث للموقع",self.updated)):
            row(current,title,value)
        actions = Gtk.Box(spacing=8,homogeneous=True)
        self.detect = button("تحديد موقعي الآن",self.request)
        self.detect.set_name("save")
        actions.add(self.detect)
        actions.add(button("تغيير الموقع يدويًا",self.manual))
        current.add(actions)
        self.message = text_line()
        current.add(self.message)
        options = card(page)
        self.allow_ip = switch(cfg["allow_ip"])
        self.start = switch(cfg["update_start"])
        self.network = switch(cfg["update_network"])
        self.saved = switch(cfg["use_saved"])
        row(options,"السماح بتحديد الموقع عبر عنوان الإنترنت",self.allow_ip)
        self.ip_hint = text_line("ترى خدمة ipwho.is عنوان الإنترنت عند طلب الموقع التقريبي. قد تؤثر الشبكات المؤسسية والوكيل وVPN في النتيجة. لن يُعتمد الموقع دون موافقتك.")
        options.add(self.ip_hint)
        self.try_ip = button("تحديد تقريبي عبر الإنترنت",lambda:self.travel.start(True,True))
        options.add(self.try_ip)
        row(options,"تحديث الموقع عند تشغيل التطبيق",self.start)
        row(options,"تحديث الموقع عند تغيير الشبكة",self.network)
        row(options,"استخدام آخر موقع محفوظ عند تعذر الاتصال",self.saved)
        self.period = combo(["بدون تحديث دوري","كل 6 ساعات","كل 12 ساعة","كل يوم","كل يومين","كل 3 أيام"],
                            HOURS.index(cfg["refresh_hours"]))
        row(options,"تحديث الموقع دوريًا",self.period)
        extra = card(page)
        self.advanced = Gtk.Expander(label="الإعدادات المتقدمة للموقع")
        self.details = text_line()
        self.details.set_selectable(True)
        self.advanced.add(self.details)
        extra.add(self.advanced)
        self.edit = button("تعديل الإحداثيات والمنطقة الزمنية",self.manual)
        self.clear = button("مسح الموقع المحفوظ",self.forget)
        extra.add(self.edit)
        extra.add(self.clear)
        self.advanced.connect("notify::expanded",self.show_advanced)
        self.load(cfg)
        self.show_advanced()
        self.automatic.connect("notify::active",self.options_changed)
        self.allow_ip.connect("notify::active",self.options_changed)
        self.window.city.connect("changed",self.header_changed)

    def load(self,cfg):
        self.loading = True
        self.loc = places.active(cfg)
        self.changed = False
        for field,key in ((self.automatic,"auto_location"),(self.allow_ip,"allow_ip"),
                          (self.start,"update_start"),(self.network,"update_network"),(self.saved,"use_saved")):
            field.set_active(cfg[key])
        self.period.set_active(HOURS.index(cfg["refresh_hours"]))
        self.loading = False
        self.options_changed(cancel=False)
        self.update_header()
        self.status(self.travel.message)
        self.refresh()

    def update_header(self):
        self.loading = True
        combo = self.window.city
        combo.remove_all()
        self.quick = []
        if self.loc and self.loc.code=="JO" and self.loc.source=="legacy":
            self.quick = list(places.CITIES)
        elif self.loc:
            self.quick = [self.loc.city]
        for name in self.quick:
            combo.append_text(bounded(name,16))
        combo.append_text("تغيير الموقع…")
        combo.set_active(self.quick.index(self.loc.city) if self.loc else 0)
        combo.set_tooltip_text(self.loc.label if self.loc else "اختر الموقع")
        self.loading = False

    def header_changed(self,widget):
        if self.loading:
            return
        index = widget.get_active()
        if index == len(self.quick):
            self.window.pages.set_visible_child_name("location")
            self.update_header()
        elif 0<=index<len(self.quick) and self.quick[index]!=self.loc.city:
            self.choose(replace(places.legacy(self.quick[index]),updated=int(time.time())))

    def show_advanced(self,*_):
        active = self.advanced.get_expanded()
        visible(self.edit,active)
        visible(self.clear,active)
        if active and not self.probe and not self.services:
            self.probe = providers.Request(providers.capabilities,self.probed,8)
        self.refresh()

    def probed(self,result,error):
        self.probe = None
        self.services = " · ".join(result or []) or "غير متاحة"
        self.refresh()

    def options_changed(self,*_,cancel=True):
        if self.loading:
            return
        auto = self.automatic.get_active()
        for field in (self.start,self.network,self.period,self.saved):
            field.set_sensitive(auto)
        if not self.allow_ip.get_active():
            self.travel.ip.clear()
        visible(self.try_ip,self.allow_ip.get_active())
        visible(self.ip_hint,self.allow_ip.get_active())
        if cancel and self.travel.request:
            self.travel.cancel()

    def refresh(self):
        loc = self.loc
        self.current.set_text(loc.label if loc else "لم يتم اختيار موقع")
        self.current.set_tooltip_text(loc.label if loc else "")
        self.source.set_text(places.SOURCES[loc.source] if loc else "—")
        self.zone.set_text(loc.timezone if loc else "—")
        self.accuracy.set_text(f"{loc.accuracy:,.0f} م" if loc and loc.accuracy is not None else "غير متوفرة")
        stamp = "—"
        if loc and loc.updated:
            dt = datetime.fromtimestamp(loc.updated,loc.zone)
            stamp = dt.strftime("%Y-%m-%d")+"  "+core.clock(dt,self.window.owner.display_config["time_format"])
        self.updated.set_text(stamp)
        self.clear.set_sensitive(bool(loc or places.active(self.window.owner.cfg)))
        coords = f"{loc.latitude:.6f}  /  {loc.longitude:.6f}" if loc else "—"
        self.details.set_text(f"خط العرض / خط الطول     ⁦{coords}⁩\n"
                              f"المنطقة الزمنية     {self.zone.get_text()}  "
                              + ("(يدوي)" if loc and loc.override else "")+
                              f"\nالمصدر     {self.source.get_text()}\nآخر تحديث     {stamp}\n"
                              f"إذن الموقع     {self.travel.permission}\nخدمات النظام     {self.services or '…'}")

    def status(self,text):
        self.message.set_text(text or "يُحسب الوقت محليًا. يتطلب التحديد التلقائي إذن النظام.")
        self.detect.set_label("إلغاء الطلب" if self.travel.request else "تحديد موقعي الآن")
        self.refresh()

    def request(self):
        if self.travel.request:
            self.travel.cancel()
        else:
            self.travel.start(True)

    def choose(self,loc,automatic=False):
        self.travel.cancel()
        self.loc = loc
        self.changed = True
        self.automatic.set_active(automatic)
        self.update_header()
        self.status("الموقع قيد المعاينة. اضغط «حفظ وتطبيق» لتحديث الإشعارات.")
        self.window.preview()

    def manual(self):
        self.travel.cancel()
        dialog = ManualDialog(self.window,self.loc)
        try:
            loc = dialog.choose()
            if loc:
                self.choose(loc)
        finally:
            dialog.destroy()

    def confirm(self,loc):
        warning = ("تم تحديد موقعك بشكل تقريبي عبر عنوان الإنترنت. قد يكون الموقع غير دقيق عند استخدام VPN أو وكيل أو شبكة مؤسسة."
                   if loc.source=="ip" else "تحقق من المنطقة الزمنية والمدينة المقترحة، خاصةً بالقرب من الحدود.")
        dialog = Gtk.MessageDialog(transient_for=self.window,modal=True,message_type=Gtk.MessageType.QUESTION,
                                   text=loc.label)
        dialog.format_secondary_text(loc.timezone+"\n"+warning)
        dialog.add_button("إلغاء",Gtk.ResponseType.CANCEL)
        dialog.add_button("معاينة الموقع",Gtk.ResponseType.OK)
        approved = dialog.run()==Gtk.ResponseType.OK
        dialog.destroy()
        if approved:
            self.choose(loc,self.automatic.get_active())
            if loc.source!="ip":
                self.travel.permission = "مسموح لهذا الطلب"
        else:
            self.travel.ip.clear()
            self.status("لم يُغيّر الموقع.")

    def forget(self):
        dialog = Gtk.MessageDialog(transient_for=self.window,modal=True,
            message_type=Gtk.MessageType.QUESTION,text="مسح الموقع وتعطيل التحديد التلقائي؟")
        dialog.format_secondary_text("تتوقف إشعارات الصلاة إلى أن تختار موقعًا جديدًا. تستمر الأذكار.")
        dialog.add_button("إلغاء",Gtk.ResponseType.CANCEL)
        dialog.add_button("مسح",Gtk.ResponseType.OK)
        delete = dialog.run()==Gtk.ResponseType.OK
        dialog.destroy()
        if delete:
            try:
                self.services = ""
                self.travel.forget()
            except OSError:
                self.status("تعذّر مسح الموقع من ملف الإعدادات.")

    def selected(self,cfg):
        auto = self.automatic.get_active()
        loc = replace(self.loc,mode="auto" if auto else "manual") if self.loc else None
        cfg = places.assign(cfg,loc)
        cfg.update(auto_location=auto,allow_ip=self.allow_ip.get_active(),
                   update_start=self.start.get_active(),update_network=self.network.get_active(),
                   use_saved=self.saved.get_active(),refresh_hours=HOURS[self.period.get_active()])
        if loc and self.changed and loc.source in ("portal","geoclue"):
            cfg["location_denied"] = False
        return cfg

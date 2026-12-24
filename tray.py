# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""StatusNotifierItem, DBusMenu and a legacy XEmbed fallback for GTK3."""
from gi.repository import Gio, GLib
from artwork import icon

V = GLib.Variant
WATCHER = "org.kde.StatusNotifierWatcher"
SNI = "org.kde.StatusNotifierItem"
MENU = "com.canonical.dbusmenu"
ITEM_PATH = "/StatusNotifierItem"
MENU_PATH = "/Menu"

ITEM_XML = """
<node><interface name="org.kde.StatusNotifierItem">
 <method name="Activate"><arg type="i"/><arg type="i"/></method>
 <method name="SecondaryActivate"><arg type="i"/><arg type="i"/></method>
 <method name="ContextMenu"><arg type="i"/><arg type="i"/></method>
 <method name="Scroll"><arg type="i"/><arg type="s"/></method>
 <property name="Category" type="s" access="read"/>
 <property name="Id" type="s" access="read"/>
 <property name="Title" type="s" access="read"/>
 <property name="Status" type="s" access="read"/>
 <property name="WindowId" type="i" access="read"/>
 <property name="IconName" type="s" access="read"/>
 <property name="IconPixmap" type="a(iiay)" access="read"/>
 <property name="OverlayIconName" type="s" access="read"/>
 <property name="OverlayIconPixmap" type="a(iiay)" access="read"/>
 <property name="AttentionIconName" type="s" access="read"/>
 <property name="AttentionIconPixmap" type="a(iiay)" access="read"/>
 <property name="AttentionMovieName" type="s" access="read"/>
 <property name="ToolTip" type="(sa(iiay)ss)" access="read"/>
 <property name="ItemIsMenu" type="b" access="read"/>
 <property name="Menu" type="o" access="read"/>
 <signal name="NewIcon"/><signal name="NewToolTip"/>
 <signal name="NewStatus"><arg type="s"/></signal>
</interface></node>"""

MENU_XML = """
<node><interface name="com.canonical.dbusmenu">
 <property name="Version" type="u" access="read"/>
 <property name="TextDirection" type="s" access="read"/>
 <property name="Status" type="s" access="read"/>
 <property name="IconThemePath" type="as" access="read"/>
 <method name="GetLayout"><arg type="i"/><arg type="i"/><arg type="as"/>
  <arg type="u" direction="out"/><arg type="(ia{sv}av)" direction="out"/></method>
 <method name="GetGroupProperties"><arg type="ai"/><arg type="as"/>
  <arg type="a(ia{sv})" direction="out"/></method>
 <method name="GetProperty"><arg type="i"/><arg type="s"/><arg type="v" direction="out"/></method>
 <method name="Event"><arg type="i"/><arg type="s"/><arg type="v"/><arg type="u"/></method>
 <method name="EventGroup"><arg type="a(isvu)"/><arg type="ai" direction="out"/></method>
 <method name="AboutToShow"><arg type="i"/><arg type="b" direction="out"/></method>
 <method name="AboutToShowGroup"><arg type="ai"/><arg type="ai" direction="out"/>
  <arg type="ai" direction="out"/></method>
 <signal name="LayoutUpdated"><arg type="u"/><arg type="i"/></signal>
</interface></node>"""


def pixmaps():
    # RGBA -> network-order ARGB. Some hosts ignore a local icon file name.
    result = []
    for size in (16, 22, 24, 32, 48, 64):
        rgba = icon("tray", size).get_pixels()
        argb = bytearray(len(rgba))
        for pos in range(4):
            argb[pos::4] = rgba[(pos-1)%4::4]
        # Build a single byte array per size instead of a variant per channel.
        payload = V.new_from_bytes(GLib.VariantType.new("ay"), GLib.Bytes.new(bytes(argb)), True)
        result.append(V.new_tuple(V("i", size), V("i", size), payload))
    return V.new_array(GLib.VariantType.new("(iiay)"), result)


class Tray:
    def __init__(self, owner, bus):
        self.owner = owner
        self.bus = bus
        self.registrations = []
        self.legacy = self.watch = self.signal = self.retry = self.context = None
        self.watcher = None
        self.actions = owner.menu_actions()
        if not bus:
            self.fallback()
            return
        self.properties = {
            "Category": V("s", "ApplicationStatus"), "Id": V("s", "sakinah"),
            "Title": V("s", "سكينة"), "Status": V("s", "Active"),
            "WindowId": V("i", 0), "IconName": V("s", ""), "IconPixmap": pixmaps(),
            "OverlayIconName": V("s", ""), "OverlayIconPixmap": V("a(iiay)", []),
            "AttentionIconName": V("s", ""), "AttentionIconPixmap": V("a(iiay)", []),
            "AttentionMovieName": V("s", ""), "ItemIsMenu": V("b", False),
            "Menu": V("o", MENU_PATH), "ToolTip": V("(sa(iiay)ss)", ("", [], "سكينة", "مواقيت الصلاة"))}
        self.menu_props = {"Version": V("u", 3), "TextDirection": V("s", "rtl"),
                           "Status": V("s", "normal"), "IconThemePath": V("as", [])}
        for xml, path in ((ITEM_XML, ITEM_PATH), (MENU_XML, MENU_PATH)):
            info = Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0]
            register = getattr(bus, "register_object_with_closures2", bus.register_object)
            self.registrations.append(register(path, info, self.called, self.prop, None))
        self.watch = Gio.bus_watch_name_on_connection(
            bus, WATCHER, Gio.BusNameWatcherFlags.NONE, self.register, self.fallback)
        self.signal = bus.signal_subscribe(WATCHER, WATCHER, "StatusNotifierHostRegistered",
                                           None, None, Gio.DBusSignalFlags.NONE, self.host_ready)

    def host_ready(self, *_):
        if self.watcher:
            self.register(self.bus, WATCHER, self.watcher)

    def register(self, bus, name, unique):
        self.watcher = unique
        if self.retry:
            GLib.source_remove(self.retry)
            self.retry = None
        bus.call(unique, "/StatusNotifierWatcher", WATCHER, "RegisterStatusNotifierItem",
                 V("(s)", (ITEM_PATH,)), None, Gio.DBusCallFlags.NONE, 3000,
                 None, self.registered, unique)

    def registered(self, bus, result, unique):
        if unique != self.watcher:
            return
        try:
            bus.call_finish(result)
            if self.legacy:
                self.legacy.set_visible(False)
                self.legacy = None
        except GLib.Error:
            self.fallback()
            def again():
                self.retry = None
                self.register(bus, WATCHER, unique)
                return False
            self.retry = GLib.timeout_add_seconds(15, again)

    def fallback(self, *_):
        self.watcher = None
        if self.retry:
            GLib.source_remove(self.retry)
            self.retry = None
        if not self.owner.init_ui():
            return
        from gi.repository import Gdk, Gtk
        if self.legacy is None and "X11" in type(Gdk.Display.get_default()).__name__:
            self.legacy = Gtk.StatusIcon.new_from_pixbuf(icon("tray", 32))
            self.legacy.set_tooltip_text("سكينة")
            self.legacy.connect("activate", lambda *_: self.owner.toggle())
            self.legacy.connect("popup-menu", lambda *_: self.show_menu(0, 0))
            self.legacy.set_visible(True)

    def prop(self, bus, sender, path, iface, key):
        return (self.properties if iface == SNI else self.menu_props).get(key)

    def called(self, bus, sender, path, iface, method, params, invocation):
        args = params.unpack()
        if iface == SNI:
            invocation.return_value(None)
            if method == "Activate":
                self.owner.toggle(*args)
            elif method in ("ContextMenu", "SecondaryActivate"):
                self.show_menu(*args)
            return
        props = {0: {"children-display": V("s", "submenu")}}
        for i, (title, callback) in enumerate(self.actions, 1):
            props[i] = {"label": V("s", title), "enabled": V("b", True), "visible": V("b", True)}
        reply = None
        if method == "GetLayout":
            root, depth, keys = args
            children = [V("(ia{sv}av)", (i, p, [])) for i, p in props.items() if i and not root and depth]
            reply = V("(u(ia{sv}av))", (1, (root, props.get(root, {}), children)))
        elif method == "GetGroupProperties":
            reply = V("(a(ia{sv}))", ([(i, props[i]) for i in (args[0] or props) if i in props],))
        elif method == "GetProperty":
            reply = V("(v)", (props.get(args[0], {}).get(args[1], V("s", "")),))
        elif method == "AboutToShow":
            reply = V("(b)", (False,))
        elif method == "AboutToShowGroup":
            reply = V("(aiai)", ([], []))
        elif method in ("Event", "EventGroup"):
            bad = []
            for i, kind, data, stamp in ([args] if method == "Event" else args[0]):
                if not 1 <= i <= len(self.actions):
                    bad.append(i)
                elif kind == "clicked":
                    GLib.idle_add(self.dispatch, i)
            if method == "EventGroup":
                reply = V("(ai)", (bad,))
        invocation.return_value(reply)

    def dispatch(self, item):
        self.actions[item-1][1]()
        return False

    def show_menu(self, x, y):
        if self.owner.popup:
            self.owner.popup.hide()
        if not self.context:
            self.context = self.owner.gtk_menu(self.actions)
        from gi.repository import Gtk
        self.context.popup(None, None, None, None, 3, Gtk.get_current_event_time())

    def close(self):
        self.watcher = None
        if self.watch:
            Gio.bus_unwatch_name(self.watch)
        if self.signal:
            self.bus.signal_unsubscribe(self.signal)
        if self.retry:
            GLib.source_remove(self.retry)
        if self.context:
            self.context.destroy()
        if self.legacy:
            self.legacy.set_visible(False)
        for registration in self.registrations:
            self.bus.unregister_object(registration)

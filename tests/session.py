# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Integration tests on an isolated bus. Run under dbus-run-session and Xvfb."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from gi.repository import Gio, GLib

DEST = "org.sakinah.Desktop"
SNI = "org.kde.StatusNotifierItem"
WATCHER = "org.kde.StatusNotifierWatcher"
NOTIFY = "org.freedesktop.Notifications"
MENU = "com.canonical.dbusmenu"
V = GLib.Variant
APP = os.environ.get("SAKINAH_BIN", str(Path(__file__).resolve().parents[1]/"sakinah.py"))
HOST_XML = """<node>
 <interface name="org.kde.StatusNotifierWatcher">
  <method name="RegisterStatusNotifierItem"><arg type="s"/></method>
 </interface>
 <interface name="org.freedesktop.Notifications">
  <method name="Notify">
   <arg type="s"/><arg type="u"/><arg type="s"/><arg type="s"/><arg type="s"/>
   <arg type="as"/><arg type="a{sv}"/><arg type="i"/><arg type="u" direction="out"/>
  </method>
 </interface>
</node>"""


def wait_for(condition):
    context = GLib.MainContext.default()
    until = time.monotonic()+5
    while time.monotonic() < until:
        while context.pending():
            context.iteration(False)
        if condition():
            return
        time.sleep(.035)
    raise AssertionError("Timed out waiting for "+str(condition))


def shown(title):
    return subprocess.call(["xdotool", "search", "--onlyvisible", "--name", title],
                           stdout=subprocess.DEVNULL) == 0


class Session(unittest.TestCase):
    def test_first_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, XDG_CONFIG_HOME=tmp)
            proc = subprocess.Popen([sys.executable, APP, "--background"], env=env)
            try:
                wait_for(lambda: shown("^سكينة$"))
                self.assertFalse((Path(tmp)/"sakinah/settings.json").exists())
                self.assertFalse((Path(tmp)/"autostart/sakinah.desktop").exists())
                self.assertFalse(shown("مواقيت اليوم"))
            finally:
                if proc.poll() is None:
                    proc.terminate()
                self.assertEqual(proc.wait(5),0)

    def call(self, iface, name, params):
        path = "/Menu" if iface == MENU else "/StatusNotifierItem"
        return self.bus.call_sync(DEST, path, iface, name, params, None, 0, 4000, None).unpack()

    def event(self, num):
        self.call(MENU, "Event", V("(isvu)", (num, "clicked", V("s", ""), 0)))

    def handle(self, conn, sender, path, iface, method, params, invocation):
        if iface == WATCHER:
            self.registered.append((sender, params.unpack()[0]))
            invocation.return_value(None)
        else:
            self.notifications.append(params.unpack())
            invocation.return_value(V("(u)", (11,)))

    def start_host(self, name):
        return Gio.bus_own_name_on_connection(self.bus, name, Gio.BusNameOwnerFlags.NONE, None, None)

    def test_tray(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.registered, self.notifications = [], []
        for iface, path in zip(Gio.DBusNodeInfo.new_for_xml(HOST_XML).interfaces,
                               ["/StatusNotifierWatcher", "/org/freedesktop/Notifications"]):
            register = getattr(self.bus, "register_object_with_closures2", self.bus.register_object)
            register(path, iface, self.handle, None, None)
        watcher = self.start_host(WATCHER)
        self.start_host(NOTIFY)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"sakinah"
            folder.mkdir()
            settings = folder/"settings.json"
            original = json.dumps(dict(city="جرش", adjust=[2, 0, -1, 3, 0], prayers=False,
                                       dhikr=True, minutes=45))
            settings.write_text(original)
            env = dict(os.environ, XDG_CONFIG_HOME=tmp)
            def launch(*args):
                return subprocess.Popen([sys.executable, APP, *args], env=env)
            proc = launch("--background")
            try:
                wait_for(lambda: len(self.registered) == 1)
                self.assertFalse(shown("^سكينة"))
                self.assertEqual(self.registered[0][1], "/StatusNotifierItem")
                self.assertEqual(launch("--background").wait(5), 0)
                self.assertEqual(len(self.registered), 1)
                props = self.call("org.freedesktop.DBus.Properties", "GetAll", V("(s)", (SNI,)))[0]
                self.assertEqual(props["Status"], "Active")
                self.assertTrue(len(props["IconPixmap"]) >= 3)
                self.assertFalse(props["ItemIsMenu"])
                self.assertEqual(props["Menu"], "/Menu")
                layout = self.call(MENU, "GetLayout", V("(iias)", (0, -1, [])))
                self.assertEqual(len(layout[1][2]), 8)
                for on in [True, False]:
                    self.call(SNI, "Activate", V("(ii)", (400, 10)))
                    wait_for(lambda: shown("مواقيت اليوم") == on)
                self.event(1)
                wait_for(lambda: shown("مواقيت اليوم"))
                self.event(2)
                wait_for(lambda: shown("^سكينة$") and not shown("مواقيت اليوم"))
                self.event(3)
                wait_for(lambda: len(self.notifications)==1)
                self.assertTrue(self.notifications[0][6]["suppress-sound"])
                self.assertIn("جرش", self.notifications[0][4])
                state = folder/"state.json"
                for choice, minutes in [(4, 15), (5, 30), (6, 60), (7, 0)]:
                    self.event(choice)
                    expected = time.time()+60*minutes if minutes else 0
                    wait_for(lambda: state.exists() and abs(json.loads(state.read_text())["pause"]-expected)<3)
                Gio.bus_unown_name(watcher)
                time.sleep(.25)
                self.assertEqual(launch("--popup").wait(5), 0)
                wait_for(lambda: shown("مواقيت اليوم"))
                self.start_host(WATCHER)
                wait_for(lambda: len(self.registered) == 2)
                self.assertEqual(self.registered[0], self.registered[1])
                self.assertEqual(settings.read_text(), original)
                self.event(8)
                self.assertEqual(proc.wait(5), 0)
                self.assertFalse(shown("^سكينة"))
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(5)


if __name__ == "__main__":
    if not os.getenv("SAKINAH_PRIVATE_TEST"):
        sys.exit("Use a private session bus and set SAKINAH_PRIVATE_TEST=1")
    unittest.main(verbosity=2)

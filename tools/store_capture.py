#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Capture actual Sakinah windows on a dedicated Xvfb screen. No live desktop capture."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist/deepin-store/screenshots"


def capture():
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, GLib
    sys.path.insert(0, os.getenv("SAKINAH_APP_DIR") or str(ROOT))
    import sakinah as core
    from desktop import Application
    from dataclasses import replace

    OUT.mkdir(parents=True, exist_ok=True)
    city = core.places.search("SA","Riyadh",1)[0][0]
    cfg = core.places.assign(core.DEFAULT, replace(city,updated=int(time.time())))
    cfg.update(appearance="light",quiet=True,categories=list(core.CATEGORIES[:4]))
    core.store_config(cfg)
    app = Application()
    finished = False

    def pump():
        ctx = GLib.MainContext.default()
        until = time.monotonic()+.35
        while time.monotonic()<until:
            while ctx.pending():
                ctx.iteration(False)
            time.sleep(.005)

    def shoot():
        nonlocal finished
        try:
            w = app.window
            root = Gdk.get_default_root_window()
            assert (root.get_width(),root.get_height())==(1500,1000)
            subprocess.run(["xsetroot","-solid","#dce9e4"],check=True)
            for page, theme, height, name in (
                    ("home",1,700,"01-prayer-times"),
                    ("location",1,886,"02-location-settings"),
                    ("prayers",1,990,"03-prayer-calculations"),
                    ("athkar",1,746,"04-athkar-settings"),
                    ("home",2,700,"05-dark-mode")):
                w.mode.set_active(theme)
                w.pages.set_visible_child_name(page)
                w.resize(862,height)
                w.move((1500-862)//2,(1000-height)//2)
                pump()
                scroll=w.pages.get_parent().get_parent().get_vadjustment()
                scroll.set_value(0)
                pump()
                clip = scroll.get_upper()-scroll.get_page_size()
                print(name, w.get_size(), "scroll",clip,flush=True)
                assert clip<=1, (page,clip)
                image = Gdk.pixbuf_get_from_window(root,0,0,1500,1000)
                path=OUT/(name+".png")
                image.savev(str(path),"png",["compression"],["9"])
                assert path.stat().st_size<2000000
            finished = True
        finally:
            app.quit()
        return False

    GLib.idle_add(shoot)
    app.run(["sakinah","settings"])
    return 0 if finished else 1


if __name__=="__main__":
    if sys.argv[1:]==["--isolated"] and os.getenv("SAKINAH_CAPTURE")=="private":
        raise SystemExit(capture())
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,SAKINAH_CAPTURE="private",XDG_CONFIG_HOME=tmp,
                 NO_AT_BRIDGE="1",GTK_USE_PORTAL="0",GIO_USE_VFS="local",
                 GDK_BACKEND="x11",GSETTINGS_BACKEND="memory",GDK_SCALE="1",GDK_DPI_SCALE="1")
        subprocess.run(["xvfb-run","-a","-s","-screen 0 1500x1000x24",
                        "dbus-run-session","--",sys.executable,"-B",__file__,"--isolated"],
                       env=env,check=True)

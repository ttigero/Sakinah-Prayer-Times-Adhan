# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Shared, process-local Cairo fonts, artwork and popup placement."""
import ctypes
import math
import os
from functools import lru_cache

import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, PangoCairo, GLib
from sakinah import ASSETS
from artwork import icon


@lru_cache(None)
def init_fonts():
    lib = ctypes.CDLL("libfontconfig.so.1")
    add = lib.FcConfigAppFontAddFile
    add.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    add.restype = ctypes.c_int
    for file in (ASSETS / "fonts").glob("*.ttf"):
        if not add(None, os.fsencode(file)):
            raise RuntimeError(str(file))
    PangoCairo.FontMap.get_default().changed()
    Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)


def set_icon(widget, name, size, color=""):
    scale = widget.get_scale_factor()
    widget.set_from_surface(Gdk.cairo_surface_create_from_pixbuf(
        icon(name, size * scale, color), scale, None))


@lru_cache(6)
def mosque(width, height):
    try:
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(
            str(ASSETS / "images/prayer_card_background.png"), max(width, height*3), -1, True)
    except GLib.Error:
        return None


def rounded(cr, x, y, w, h, r):
    cr.new_sub_path()
    for i, (cx, cy) in enumerate(((x+w-r, y+r), (x+w-r, y+h-r),
                                   (x+r, y+h-r), (x+r, y+r))):
        cr.arc(cx, cy, r, (i-1)*math.pi/2, i*math.pi/2)
    cr.close_path()


def color(cr, value, alpha=1):
    cr.set_source_rgba(*(n/255 for n in bytes.fromhex(value[1:])), alpha)


def draw_card(cr, x, y, w, h, scale):
    cr.save()
    rounded(cr, x, y, w, h, 14)
    cr.clip()
    gradient = cairo.LinearGradient(0, y, 0, y+h)
    gradient.add_color_stop_rgb(0, 0, .32, .22)
    gradient.add_color_stop_rgb(1, 0, .24, .16)
    cr.set_source(gradient)
    cr.paint()
    image = mosque(round(w*scale), round(h*scale))
    if image:
        cr.translate(x+w/2, y+h)
        cr.scale(1/scale, 1/scale)
        Gdk.cairo_set_source_pixbuf(cr, image, -image.get_width()/2, -image.get_height())
        cr.paint()
    cr.restore()


def placement(area, anchor, width, height):
    """Fit the entire window, including transparent margins, into a work area."""
    left, top, w, h = area
    x, y = anchor
    right, bottom = left+w, top+h
    edge = min(("bottom", "top", "left", "right"),
               key={"bottom": bottom-y, "top": y-top, "left": x-left, "right": right-x}.get)
    def clamp(v, low, high):
        return max(low, min(high, int(v)))
    px = clamp(x-width//2, left, right-width)
    py = clamp(y-height//2, top, bottom-height)
    if edge in ("bottom", "top"):
        py = clamp(y-height-13 if edge == "bottom" else y+13, top, bottom-height)
        tip = clamp(x-px, 42, width-42)
    else:
        px = clamp(x-width-13 if edge == "right" else x+13, left, right-width)
        tip = clamp(y-py, 42, height-42)
    return px, py, edge, tip


def monitor_anchor(x, y):
    display = Gdk.Display.get_default()
    pointer = display.get_default_seat().get_pointer()
    _, mx, my = pointer.get_position()
    # DDE's Qt dock may send scale-adjusted coordinates while GDK uses X pixels.
    # A pointer on a panel is the most accurate cross-toolkit anchor.
    monitor = display.get_monitor_at_point(mx, my)
    work = monitor.get_workarea()
    if ((x, y) in ((0, 0), (-1, -1)) or not (work.x <= mx < work.x+work.width
                                                and work.y <= my < work.y+work.height)):
        x, y = mx, my
    monitor = display.get_monitor_at_point(x, y)
    work = monitor.get_workarea()
    return (work.x, work.y, work.width, work.height), (x, y)

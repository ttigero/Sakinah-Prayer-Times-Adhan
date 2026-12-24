# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Load small SVG pixmaps without initializing a graphical session."""
from functools import lru_cache

import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf
from sakinah import ASSETS


@lru_cache(32)
def svg(name):
    return (ASSETS / "icons" / (name+".svg")).read_bytes()


@lru_cache(96)
def icon(name, size, color=""):
    data = svg(name)
    if color:
        data = data.replace(b"currentColor", color.encode())
    loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
    loader.set_size(size, size)
    loader.write(data)
    loader.close()
    return loader.get_pixbuf()

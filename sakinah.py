#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""سكينة • worldwide offline prayer and Athkar reminders."""
import argparse
import fcntl
import json
import os
import random
import re
from copy import deepcopy
from bisect import bisect_right
import sys
import tempfile
import time
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from dataclasses import asdict, replace
from pathlib import Path
from zoneinfo import ZoneInfo

import places
import prayers
from places import CITIES

ZONE = ZoneInfo("Asia/Amman")
PRAYERS = ("الفجر", "الظهر", "العصر", "المغرب", "العشاء")
ROOT = Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config")
DIR = ROOT/"sakinah"
CONFIG = DIR/"settings.json"
START = ROOT/"autostart"/"sakinah.desktop"
SCRIPT = Path(__file__).resolve()
VERSION = "0.4.0"
ASSETS = SCRIPT.parent / "assets"
ICON = str(ASSETS / "icons/sakinah.svg")
ATHKAR = json.loads((ASSETS / "athkar.json").read_text(encoding="utf-8"))
CATEGORIES = tuple(ATHKAR)
ROWS = (PRAYERS[0], "الشروق", *PRAYERS[1:])
DEFAULT = dict(city="", location=None, prayers=True, dhikr=True, minutes=30, adjust=[0]*5,
               time_format=12, appearance="system", categories=list(CATEGORIES),
               order="shuffle", quiet=False, quiet_from="23:00", quiet_to="07:00",
               start_in_tray=True, location_denied=False, auto_location=False, allow_ip=False, update_start=True,
               update_network=False, use_saved=True, refresh_hours=24, method="auto",
               asr=1, high="auto", fajr_angle=18.0, isha_angle=17.0, fixed_isha=False,
               isha_minutes=90)


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except FileNotFoundError:
        pass
    except (OSError, ValueError, RecursionError):
        print("تعذّرت قراءة ملف الإعدادات أو حالة التذكيرات.", file=sys.stderr)
    return {}


def read_config():
    """Migrate per field, leaving other preferences and unknown keys intact."""
    cfg = read_json(CONFIG)
    try:
        # Only migrate a legacy city when no new location field exists.
        location = places.active(cfg) if "location" not in cfg or cfg["location"] else None
    except (TypeError, ValueError, KeyError):
        location = None

    def valid(k, v):
        if k in ("fajr_angle","isha_angle"):
            return type(v) in (int,float) and 1 <= v <= 30
        if type(v) is not type(DEFAULT[k]):
            return False
        if k == "adjust":
            return len(v) == 5 and all(type(n) is int and abs(n) <= 30 for n in v)
        if k == "categories":
            return bool(v) and all(c in CATEGORIES for c in v)
        if k in ("quiet_from", "quiet_to"):
            return bool(re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", v))
        if k == "minutes":
            return 1 <= v <= 720
        if k=="isha_minutes":
            return 1 <= v <= 300
        choices = {"asr": (1,2), "method": ("auto",*prayers.PROFILES), "high": prayers.HIGH,
                   "refresh_hours": (0,6,12,24,48,72), "time_format": (12, 24),
                   "appearance": ("system", "light", "dark"), "order": ("shuffle", "ordered")}
        return k not in choices or v in choices[k]

    for k, default in DEFAULT.items():
        if not valid(k, cfg.get(k)):
            cfg[k] = deepcopy(default)
    # Repeated categories in a hand-edited profile would rebuild the shuffle
    # bag on every tick, starving some reminders in sequential mode.
    cfg["categories"] = list(dict.fromkeys(cfg["categories"]))
    if location:
        location = replace(location,mode="auto" if cfg["auto_location"] else "manual")
    cfg["location"] = asdict(location) if location else None
    cfg["city"] = location.city if location else ""
    return cfg


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as f:
        try:
            f.write(content)
            f.close()
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)

def save(cfg, login):
    if login:
        path = str(SCRIPT)
        if any(c in path for c in '\r\n'):
            raise ValueError("يرجى تغيير مسار البرنامج")
        arg = ''.join(("\\"+c if c in '\\"$`' else c) for c in path)
        arg = arg.replace("\\","\\\\").replace("%","%%")
        option = " --background" if cfg["start_in_tray"] else ""
        atomic(START, '[Desktop Entry]\nType=Application\nName=Sakinah\n'
               f'Exec=/usr/bin/python3 "{arg}"{option}\nTerminal=false\n')
    else:
        START.unlink(missing_ok=True)
    store_config(cfg)

def store_config(cfg):
    atomic(CONFIG,json.dumps(cfg,ensure_ascii=False,indent=2)+"\n")


def schedule(day,city,adjust,sunrise=False):
    """Compatibility API for the original Jordanian profiles."""
    data = prayers.calculate(day,places.legacy(city),prayers.PROFILES["jordan"],1,"auto",adjust or (0,)*5)
    return (data.rows[1],) if sunrise else data.times


schedule.cache_info = prayers.calculate.cache_info
def clear_calculations():
    timeline.cache_clear()
    prayers.calculate.cache_clear()
    prayers.parallel.cache_clear()


schedule.cache_clear = clear_calculations


def daily(day,cfg):
    loc = places.active(cfg)
    return timeline(day,loc,prayers.profile_for(loc,cfg),cfg["asr"],cfg["high"],tuple(cfg["adjust"]))[0]


def times(day,cfg):
    return daily(day,cfg).times


def now():
    return datetime.now(timezone.utc)


def local_now(cfg, instant=None):
    loc = places.active(cfg)
    return (instant or now()).astimezone(loc.zone if loc else None)


def marked(event, fmt, estimated=False):
    return ("≈ " if estimated and event else "") + clock(event,fmt)


def clock(t, fmt=12):
    if t is None:
        return "—"
    if fmt == 24:
        return t.strftime("%H:%M")
    period = "ص" if t.hour < 12 else "م"
    return f"{t.hour % 12 or 12:02d}:{t.minute:02d} {period}"


def countdown(t, event):
    if event is None:
        return "—"
    remaining = max(0, int(event.timestamp()) - int(t.timestamp()))
    hours, leftover = divmod(remaining, 3600)
    return f"{hours:02d}:{leftover // 60:02d}:{leftover % 60:02d}"


def arabic_date(day):
    days = "الاثنين الثلاثاء الأربعاء الخميس الجمعة السبت الأحد".split()
    months = "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split()
    return f"{days[day.weekday()]}، {day.day} {months[day.month-1]} {day.year}"


def hijri_date(day):
    from ummalqura import MONTH_STARTS, HIJRI_OFFSET, GREGORIAN_RANGE
    months = ("محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة",
              "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة")
    delta = (day - date(*GREGORIAN_RANGE[0])).days
    if delta < 0 or day > date(*GREGORIAN_RANGE[1]):
        return ""
    mjd = MONTH_STARTS[0] + delta
    i = bisect_right(MONTH_STARTS, mjd) - 1
    year, month = divmod(HIJRI_OFFSET + i, 12)
    return f"{mjd - MONTH_STARTS[i] + 1} {months[month]} {year + 1} هـ"


def rows(day, cfg):
    return daily(day,cfg).rows


@lru_cache(16)
def timeline(day,*params):
    """A solar day's Fajr or Isha may fall on a neighboring civil date."""
    today = prayers.calculate(day,*params)
    if not today.times[0]:
        return today,()
    events = []
    previous = None
    for offset in (-1,0,1):
        nominal = day+timedelta(days=offset)
        data = prayers.calculate(nominal,*params)
        # A custom interval or manual adjustment can overlap tomorrow's Fajr.
        # Do not arm reversed or simultaneous prayers.
        if previous and data.times[0] and previous.timestamp()>=data.times[0].timestamp():
            return prayers.Daily(note=prayers.INVALID),()
        previous = data.times[-1]
        for index, event in enumerate(data.times):
            if event:
                events.append((event.timestamp(),nominal,index,event,(0,2,3,4,5)[index] in data.estimated))
    return today,tuple(events)


def occurrences(t,cfg):
    loc = places.active(cfg)
    day = t.astimezone(loc.zone if loc else None).date()
    return timeline(day,loc,prayers.profile_for(loc,cfg),cfg["asr"],cfg["high"],tuple(cfg["adjust"]))[1]


def upcoming(t, cfg):
    day = local_now(cfg,t).date()
    for stamp,nominal,index,event,_ in occurrences(t,cfg):
        if stamp > t.timestamp():
            return ("فجر الغد" if nominal>day and index==0 else PRAYERS[index]),event
    return "اختر الموقع" if not places.active(cfg) else "راجع الإعدادات",None


def is_estimated(t,cfg,event):
    return event is not None and any(stamp==event.timestamp() and estimated
        for stamp,_,_,_,estimated in occurrences(t,cfg))


def listing(day, cfg):
    loc = places.active(cfg)
    data = daily(day,cfg)
    if loc:
        print(loc.label, day, "•",loc.timezone,"•",prayers.profile_for(loc,cfg).name, "• مواقيت تقريبية")
        for i,(name, event) in enumerate(zip(ROWS, data.rows)):
            print(name, marked(event, cfg["time_format"],i in data.estimated))
    if data.note:
        print(data.note)


def prayer_notice(name, event, cfg, estimated=False):
    loc = places.active(cfg)
    city = loc.city if loc else ""
    return "حان وقت صلاة " + name, city + " • \u2066" + marked(event, cfg["time_format"], estimated) + "\u2069"


def notice_args(title,body):
    from gi.repository import GLib
    return GLib.Variant("(susssasa{sv}i)", ("سكينة",0,ICON,title,body,[],
        {"suppress-sound": GLib.Variant("b",True),
         "transient": GLib.Variant("b",True)}, 11000))

def notify(title,body):
    from gi.repository import Gio, GLib
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    bus.set_exit_on_close(False)
    bus.call_sync("org.freedesktop.Notifications", "/org/freedesktop/Notifications",
                  "org.freedesktop.Notifications", "Notify", notice_args(title,body),
                  GLib.VariantType.new("(u)"), Gio.DBusCallFlags.NONE, 4000, None)

DHIKR_TITLE = "سكينة | تذكير بالذكر"


def phrases(cfg):
    return [p for category in CATEGORIES if category in cfg["categories"] for p in ATHKAR[category]]


def quiet(t, cfg):
    if not cfg["quiet"]:
        return False
    a, b, current = cfg["quiet_from"], cfg["quiet_to"], clock(t, 24)
    return a <= current < b if a <= b else current >= a or current < b


class Reminders:
    """One scheduler for desktop and headless mode. Commit only delivered phrases."""
    def __init__(self, path=None):
        self.path = path
        data = read_json(path) if path else {}
        self.sent = data.get("sent", {})
        if not isinstance(self.sent, dict):
            self.sent = {}
        pause = data.get("pause")
        self.pause = pause if type(pause) is int and 0 < pause < 2**40 else 0
        self.last = data.get("last")
        self.collection = data.get("collection")
        self.bag = data.get("bag", [])
        self.interval = self.next_dhikr = None
        self.last_prayer = data.get("last_prayer", {})
        if not isinstance(self.last_prayer,dict):
            self.last_prayer = {}
        self.ignore_before = 0

    def moved(self,t):
        # Never replay a prayer whose minute had begun before the location changed.
        self.ignore_before = t.timestamp()

    def persist(self):
        if self.path:
            state = {k: getattr(self, k) for k in ("sent", "pause", "last", "collection", "bag","last_prayer")}
            atomic(self.path, json.dumps(state, ensure_ascii=False))

    def set_pause(self, t, minutes):
        self.pause = int(t.timestamp()) + minutes * 60 if minutes else 0
        self.persist()

    def paused(self, t):
        return self.pause > t.timestamp()

    def next_phrase(self, cfg):
        pool = phrases(cfg)
        key = [cfg["order"], pool]
        if (self.collection != key or not isinstance(self.bag, list) or not self.bag
                or any(p not in pool for p in self.bag) or len(set(self.bag)) != len(self.bag)):
            self.collection = key
            self.bag = pool.copy()
            if cfg["order"] == "shuffle":
                random.shuffle(self.bag)
            if self.bag[0] == self.last and len(self.bag) > 1:
                self.bag.append(self.bag.pop(0))
        return self.bag[0]

    def tick(self, t, seconds, cfg, send):
        interval = cfg["minutes"]*60 if cfg["dhikr"] else 0
        if interval != self.interval:
            self.interval = interval
            self.next_dhikr = seconds + interval
        t = local_now(cfg,t)
        if cfg["prayers"]:
            for stamp,day,i,event,estimated in occurrences(t,cfg):
                delta = t.timestamp()-stamp
                if -12 <= delta < 60 and stamp>=self.ignore_before:
                    self.next_dhikr = max(self.next_dhikr, seconds + min(120, interval))
                    key, name = day.isoformat(), PRAYERS[i]
                    previous = self.last_prayer.get(name)
                    near = type(previous) is int and abs(stamp-previous)<3600
                    if 0<=delta and self.sent.get(name)!=key and not near:
                        send(*prayer_notice(name,event,cfg,estimated))
                        self.sent[name] = key
                        self.last_prayer[name] = int(stamp)
                        self.persist()
                    return
        if interval and seconds >= self.next_dhikr:
            self.next_dhikr = seconds + interval
            if not quiet(t, cfg) and not self.paused(t):
                send(DHIKR_TITLE, self.next_phrase(cfg))
                self.last = self.bag.pop(0)
                self.persist()


def acquire_lock():
    DIR.mkdir(parents=True, exist_ok=True)
    lock = (DIR/"running.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return lock
    except BlockingIOError:
        lock.close()
        return None


def worker(send=notify):
    """Headless fallback for sessions without a graphical display."""
    lock = acquire_lock()
    if not lock:
        return
    with lock:
        state = Reminders(DIR/"state.json")
        stamp = None
        while CONFIG.exists() and SCRIPT.exists():
            version = CONFIG.stat()
            key = (version.st_ino, version.st_mtime_ns)
            if stamp != key:
                cfg = read_config()
                stamp = key
            if not cfg["prayers"] and not cfg["dhikr"]:
                return
            try:
                state.tick(now(), time.monotonic(), cfg, send)
            except Exception as exc:
                print("Notification error:", exc, file=sys.stderr)
            delay = min(15., 60-time.time()%60)
            if state.interval:
                delay = min(delay, max(5., state.next_dhikr-time.monotonic()))
            time.sleep(delay)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--times", action="store_true", help="Show today's approximate prayer times")
    group.add_argument("--test", action="store_true", help="Send a test notification")
    group.add_argument("--background", action="store_true", help="Run saved reminders in the tray")
    group.add_argument("--popup", action="store_true", help="Toggle the prayer popup")
    arg = parser.parse_args()
    if arg.times:
        cfg = read_config()
        listing(local_now(cfg).date(), cfg)
    elif arg.test:
        notify(DHIKR_TITLE, random.choice(phrases(read_config())))
    elif arg.background and not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        worker()
    else:
        from desktop import run
        return run("tray" if arg.background else "popup" if arg.popup else "settings")


if __name__ == "__main__":
    sys.modules["sakinah"] = sys.modules[__name__]
    sys.exit(main())

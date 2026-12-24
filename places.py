# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Location values and read-only, indexed offline geographic lookups."""
from contextlib import closing
from dataclasses import dataclass, asdict
from functools import lru_cache
from math import radians, cos, asin, sin, sqrt
from pathlib import Path
import struct
import time
from zoneinfo import ZoneInfo
import zlib


DATA = Path(__file__).resolve().parent/"assets/geo"
SOURCES = {"manual": "اختيار يدوي", "coordinates": "إحداثيات يدوية",
           "portal": "خدمات الموقع في النظام", "geoclue": "GeoClue",
           "ip": "عنوان الإنترنت (تقريبي)", "legacy": "مدن الأردن"}
CITIES = {
    "عمّان": (31.953, 35.91), "إربد": (32.56, 35.85), "الزرقاء": (32.07, 36.09),
    "السلط": (32.04, 35.73), "المفرق": (32.34, 36.21), "مادبا": (31.72, 35.79),
    "جرش": (32.28, 35.90), "عجلون": (32.33, 35.75), "الكرك": (31.18, 35.70),
    "الطفيلة": (30.84, 35.60), "معان": (30.19, 35.73), "العقبة": (29.53, 35.01),
    "الرمثا": (32.56, 36.01), "الرصيفة": (32.02, 36.04), "وادي موسى": (30.32, 35.48),
}



def normalize(text):
    import unicodedata
    s = unicodedata.normalize("NFKD", text.casefold()).translate(str.maketrans("ىةøł", "يهol"))
    return "".join(c for c in s if c.isalnum() and c != "ـ")


def check_coordinates(lat, lon):
    if (type(lat) not in (float, int) or type(lon) not in (float, int)
            or not -90 <= lat <= 90 or not -180 <= lon <= 180):
        raise ValueError("تحقق من خط العرض وخط الطول.")


@dataclass(frozen=True)
class Location:
    country: str
    code: str
    city: str
    region: str
    latitude: float
    longitude: float
    timezone: str
    source: str = "manual"
    accuracy: float = None
    updated: int = 0
    mode: str = "manual"
    override: bool = False

    def __post_init__(self):
        check_coordinates(self.latitude, self.longitude)
        if (not all(isinstance(v, str) and len(v) <= 180
                    and not any(ord(c)<32 or 0xD800 <= ord(c) <= 0xDFFF for c in v)
                    for v in (self.city, self.region, self.country, self.code, self.timezone))
                or not self.city.strip() or not self.country.strip()
                or len(self.code) != 2 or not self.code.isascii() or not self.code.isalpha()
                or not isinstance(self.source, str) or self.source not in SOURCES
                or self.mode not in ("manual","auto") or type(self.override) is not bool
                or type(self.updated) is not int or not 0 <= self.updated < 2**36
                or (self.accuracy is not None and (type(self.accuracy) not in (int,float)
                    or not 0 <= self.accuracy <= 100000))):
            raise ValueError("بيانات الموقع غير صالحة.")
        try:
            ZoneInfo(self.timezone)
        except (KeyError, ValueError):
            raise ValueError("اختر منطقة زمنية متاحة على جهازك.") from None

    @property
    def label(self):
        return self.city + "، " + self.country

    @property
    def zone(self):
        return ZoneInfo(self.timezone)


@lru_cache(32)
def legacy(city):
    return Location("الأردن", "JO", city, "", *CITIES[city], "Asia/Amman", source="legacy")


def active(cfg):
    value = cfg.get("location")
    if value:
        return Location(**value)
    if cfg.get("city") in CITIES:
        return legacy(cfg["city"])
    return None


def assign(cfg, location):
    return dict(cfg, location=asdict(location) if location else None,
                city=location.city if location else "", auto_location=bool(location and location.mode=="auto"))


def connect(name):
    import sqlite3
    uri = (DATA/(name+".sqlite3")).as_uri()
    return sqlite3.connect(uri+"?mode=ro&immutable=1",uri=True)


def countries(query="", limit=30, page=0):
    key = normalize(query)
    with closing(connect("places")) as db:
        return db.execute("""SELECT DISTINCT code,ar,en FROM country_name JOIN country ON country=code
            WHERE key>=? AND key<? ORDER BY ar LIMIT ? OFFSET ?""",
            (key, key+chr(0x10ffff),limit,page*limit)).fetchall()


def search(code="", query="", limit=30, page=0):
    """Return a page of (location, English name) pairs. Prefix search uses both scripts."""
    key = normalize(query)
    sql = """SELECT c.country,k.ar,c.ar,c.en,region,lat,lon,tz FROM city c
             JOIN country k ON k.code=c.country WHERE 1"""
    args = []
    if key:
        sql += " AND c.id IN (SELECT city FROM alias WHERE key>=? AND key<?"
        args += [key,key+chr(0x10ffff)]
        if code:
            sql += " AND country=?"
            args.append(code)
        sql += ")"
    if code:
        sql += " AND c.country=?"
        args.append(code)
    sql += " ORDER BY population DESC,c.id LIMIT ? OFFSET ?"
    with closing(connect("places")) as db:
        return [(Location(country, cc, ar or en, region, lat/1e5, lon/1e5, zone),en)
                for cc,country,ar,en,region,lat,lon,zone in db.execute(sql,(*args,limit,page*limit))]


def contains(data, x, y):
    """Even-odd crossing test, including holes. Input is delta-coded in microdegrees."""
    points = zlib.decompress(data)
    pos = 0
    inside = False
    while pos < len(points):
        n, = struct.unpack_from("<I",points,pos)
        pos += 4
        a,b = struct.unpack_from("<ii",points,pos)
        pos += 8
        end = pos+(n-1)*8
        for dx,dy in struct.iter_unpack("<ii",points[pos:end]):
            if (b>y) != (b+dy>y) and x < a+dx*(y-b)/dy:
                inside = not inside
            a += dx
            b += dy
        pos = end
    return inside


def zones_at(lat, lon):
    check_coordinates(lat,lon)
    lat = min(89.999999,lat)
    lon = -180 if lon==180 else lon
    with closing(connect("zones")) as db:
        rows = db.execute("""SELECT tz,rings FROM bounds b JOIN polygon p ON b.id=p.id
           WHERE xmin<=? AND xmax>=? AND ymin<=? AND ymax>=?""",(lon,lon,lat,lat))
        return sorted({tz for tz,data in rows if contains(data,lon*1e6,lat*1e6)})


def timezone_at(lat,lon):
    matches = zones_at(lat,lon)
    if len(matches)!=1:
        raise ValueError("تعذّر حسم المنطقة الزمنية قرب الحدود. اخترها يدويًا.")
    try:
        ZoneInfo(matches[0])
    except KeyError:
        raise ValueError("حدّث بيانات المناطق الزمنية أو اختر المنطقة يدويًا.") from None
    return matches[0]


def distance(a,b,c,d):
    h = sin(radians(a-c)/2)**2 + cos(radians(a))*cos(radians(c))*sin(radians(b-d)/2)**2
    return 12742000*asin(sqrt(min(h,1)))


def reverse(lat,lon,source,accuracy=None,updated=None):
    """Label a fix, retaining its coordinates. Return (candidate, review_required)."""
    zone = timezone_at(lat,lon)
    if accuracy is not None and (type(accuracy) not in (float,int) or not 0<=accuracy<=100000):
        raise ValueError("دقة الموقع غير كافية. اختر المدينة يدويًا.")
    candidates = []
    with closing(connect("places")) as db:
        for radius in (.12,.6,2,5):
            width = min(180,radius/max(.001,cos(radians(lat))))
            for center in (lon,lon-360,lon+360):
                if abs(center)-width>180:
                    continue
                rows = db.execute("""SELECT c.country,k.ar,c.ar,c.en,region,lat,lon,tz,population
                    FROM city c JOIN country k ON k.code=c.country
                    WHERE lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?""",
                    ((lat-radius)*1e5,(lat+radius)*1e5,(center-width)*1e5,(center+width)*1e5))
                for code,country,ar,en,region,y,x,tz,pop in rows:
                    d = distance(lat,lon,y/1e5,x/1e5)
                    candidates.append((d,code,country,ar or en,region,tz,pop))
            if candidates:
                break
    if not candidates:
        raise ValueError("لم يُعثر على مدينة قريبة. أدخل موقعك يدويًا.")
    candidates.sort()
    nearest = candidates[0]
    # Prefer the principal city over a nearby suburb within the same urban area.
    same = [p for p in candidates if p[5]==zone and p[0]<=nearest[0]+5000]
    chosen = max(same,key=lambda p:p[6]) if same else nearest
    d,code,country,city,region,tz,_ = chosen
    review = (source=="ip" or accuracy is None or accuracy>5000 or tz!=zone or d>25000
              or any(p[1]!=code and p[0]<=d+max(5000,accuracy or 0) for p in candidates))
    if not review and accuracy:
        step = accuracy/111000
        dx = step/max(.001,cos(radians(lat)))
        for a,b in ((step,0),(-step,0),(0,dx),(0,-dx)):
            if zones_at(min(90,max(-90,lat+a)),(lon+b+180)%360-180) != [zone]:
                review = True
                break
    return Location(country,code,city,region,lat,lon,zone,source,accuracy,
                    int(time.time()) if updated is None else updated,"auto"),review

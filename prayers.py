# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Offline solar events. All arithmetic is on UTC instants until final display."""
from bisect import bisect_right
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from math import acos, atan, atan2, asin, ceil, cos, degrees, floor, radians, sin, tan

from places import CITIES, check_coordinates
from ummalqura import GREGORIAN_RANGE, MONTH_STARTS

DAY = timedelta(days=1)
NO_LOCATION = "اختر موقعك الجغرافي لحساب مواقيت الصلاة."
INVALID = "تعذّر ترتيب المواقيت. راجع الموقع وطريقة الحساب وتعديل الدقائق."


@dataclass(frozen=True)
class Profile:
    name: str
    fajr: float
    isha: float
    interval: int = 0
    ramadan: int = 0
    # Fajr, sunrise, Dhuhr, Asr, Maghrib, Isha. See docs/WORLD.md.
    offsets: tuple = (0,0,1,0,0,0)
    round_up: bool = False


ZERO = (0,)*6
PROFILES = {
    "mwl": Profile("رابطة العالم الإسلامي",18,17),
    "makkah": Profile("جامعة أم القرى، مكة",18.5,0,90,120,ZERO),
    "egypt": Profile("الهيئة المصرية العامة للمساحة",19.5,17.5),
    "karachi": Profile("جامعة العلوم الإسلامية، كراتشي",18,18),
    "isna": Profile("الجمعية الإسلامية لأمريكا الشمالية",15,15),
    "dubai": Profile("دبي",18.2,18.2,offsets=(0,-3,3,3,3,0)),
    "kuwait": Profile("الكويت",18,17.5,offsets=ZERO),
    "qatar": Profile("قطر",18,0,90,offsets=ZERO),
    "singapore": Profile("سنغافورة",20,18,round_up=True),
    "turkey": Profile("ديانت التركية (تقريبي)",18,17,offsets=(0,-7,5,4,7,0)),
    "jordan": Profile("الأردن (سكينة)",18,18,offsets=ZERO),
    "custom": Profile("مخصص",18,17,offsets=ZERO),
}
RECOMMENDED = {"JO":"jordan","SA":"makkah","EG":"egypt","AE":"dubai","KW":"kuwait",
               "QA":"qatar","TR":"turkey","PK":"karachi","US":"isna","CA":"isna",
               "SG":"singapore","MY":"singapore","ID":"singapore"}
HIGH = {"auto":"تلقائي", "middle":"منتصف الليل", "seventh":"سُبع الليل","angle":"حسب الزاوية"}


def method_for(location, method):
    if method != "auto":
        return method
    return RECOMMENDED.get(location.code if location else "", "mwl")


def profile_for(location,cfg):
    key = method_for(location,cfg["method"])
    if key == "custom":
        return Profile("مخصص",cfg["fajr_angle"],cfg["isha_angle"],
                       cfg["isha_minutes"] if cfg["fixed_isha"] else 0,offsets=ZERO)
    return PROFILES[key]


def ramadan_evening(day):
    # Isha belongs to the Hijri day which begins at this sunset.
    tomorrow = day+DAY
    start = date(*GREGORIAN_RANGE[0])
    if not start <= tomorrow <= date(*GREGORIAN_RANGE[1]):
        return None
    return (bisect_right(MONTH_STARTS,MONTH_STARTS[0]+(tomorrow-start).days)-1)%12 == 8


@dataclass(frozen=True)
class Daily:
    rows: tuple = (None,)*6
    estimated: tuple = ()
    note: str = ""

    @property
    def times(self):
        return self.rows[:1]+self.rows[2:]


def sun(days):
    # Low-precision apparent Sun, days from J2000 noon. Equation of time in minutes.
    L = (280.459 + 0.98564736 * days) % 360
    g = radians(357.529 + 0.98560028 * days)
    e = radians(23.439 - 0.00000036 * days)
    lon = radians(L + 1.915*sin(g) + 0.020*sin(2*g))
    ra = degrees(atan2(cos(e)*sin(lon), cos(lon)))
    return asin(sin(e)*sin(lon)), 4*((L-ra+180)%360-180)


def solar_minute(day,lat,lon,kind,angle=0,factor=1):
    """Solar hour angle iteration from Sakinah 0.2, with guarded polar domains."""
    days = (day-date(2000,1,1)).days-.5
    lat = radians(lat)
    minute = 720-4*lon
    for _ in range(3):
        dec, eq = sun(days+minute/1440)
        noon = 720-4*lon-eq
        if kind == "noon":
            minute = noon
            continue
        if kind == "asr":
            if abs(lat-dec)>=radians(90):
                return None
            h = atan(1/(factor+tan(abs(lat-dec))))
        else:
            h = radians(-angle)
        denom = cos(lat)*cos(dec)
        if abs(denom)<1e-12:
            return None
        ratio = (sin(h)-sin(lat)*sin(dec))/denom
        if abs(ratio)>1:
            return None
        minute = noon + (-4 if kind=="morning" else 4)*degrees(acos(ratio))
    return minute


def utc_day(local_date,location):
    """Choose the solar transit falling on the requested civil day, including UTC+14."""
    day = local_date
    for _ in range(3):
        base = datetime.combine(day,datetime.min.time(),tzinfo=timezone.utc)
        noon = solar_minute(day,location.latitude,location.longitude,"noon")
        actual = (base+timedelta(minutes=noon)).astimezone(location.zone).date()
        if actual==local_date:
            return day,base
        day += local_date-actual
    return None,None  # skipped civil date


def surfaces(day,lat,lon,factor):
    rise = solar_minute(day,lat,lon,"morning",.833)
    sunset = solar_minute(day,lat,lon,"evening",.833)
    prev = solar_minute(day-DAY,lat,lon,"evening",.833)
    after = solar_minute(day+DAY,lat,lon,"morning",.833)
    asr = solar_minute(day,lat,lon,"asr",factor=factor)
    if None in (rise,sunset,prev,after,asr):
        return None
    if prev-1440 < rise < asr < sunset < after+1440:
        return rise, sunset, prev-1440, after+1440, asr
    return None


@lru_cache(32)
def parallel(day,lat,lon,asr_factor,profile):
    # Aqrab al-balad: nearest usable parallel on the same meridian.
    def usable(latitude):
        result = surfaces(day,latitude,lon,asr_factor)
        if result:
            # At the winter horizon the sun's center may never clear the horizon,
            # or the rounded Asr may coincide with Dhuhr. Seek a usable parallel.
            rounding = ceil if profile.round_up else round
            noon = solar_minute(day,latitude,lon,"noon")
            if rounding(result[4])+profile.offsets[3] > rounding(noon)+profile.offsets[2]:
                return result
        return None

    events = usable(lat)
    while not events and abs(lat)>0:
        lat = (1 if lat>0 else -1)*max(0,abs(lat)-.5)
        events = usable(lat)
    return lat,events


@lru_cache(128)
def calculate(local_date, location, profile, asr_factor, high, adjust):
    if not location:
        return Daily(note=NO_LOCATION)
    lat,lon = location.latitude, location.longitude
    check_coordinates(lat,lon)
    day, base = utc_day(local_date,location)
    if day is None:
        return Daily(note="هذا التاريخ غير موجود في المنطقة الزمنية المحددة.")
    jordan = profile == PROFILES["jordan"] and location.code=="JO"
    # The old Amman timetable spans east at dawn and west later. Never replace
    # measured coordinates, even for a GPS fix in one of these cities.
    legacy = (jordan and location.source=="legacy"
              and CITIES.get(location.city)==(lat,lon))
    regional = legacy and location.city in ("عمّان","الزرقاء","الرصيفة")
    if regional:
        lat,lon = 31.98,35.82
    estimated = set()
    note = ""
    original = lat
    lat,events = parallel(day,lat,lon,asr_factor,profile)
    if not events:
        return Daily(note=INVALID)
    if lat!=original:
        estimated.update(range(6))
        note = "تقدير قطبي وفق أقرب خط عرض تتوفر فيه المواقيت."
    rise, sunset, prev, after, asr = events
    dawn_lon = 36.03 if regional else lon
    if regional:
        rise = solar_minute(day,lat,dawn_lon,"morning",.833)
    fajr = solar_minute(day,lat,dawn_lon,"morning",profile.fajr)
    noon = solar_minute(day,lat,lon,"noon")
    isha = solar_minute(day,lat,lon,"evening",profile.isha) if not profile.interval else None
    if high=="auto":
        high = "seventh" if abs(location.latitude)>48 else "middle"
    if high=="middle" and abs(original)>65:
        # Neighboring polar days may use different parallels. Both sides of
        # midnight must use the very same sunset/sunrise pair.
        _,before = parallel(day-DAY,original,lon,asr_factor,profile)
        _,following = parallel(day+DAY,original,lon,asr_factor,profile)
        if not before or not following:
            return Daily(note=INVALID)
        prev,after = before[1]-1440,following[0]+1440

    def fraction(angle):
        return {"middle":.5,"seventh":1/7,"angle":angle/60}[high]
    earliest = rise - (rise-prev)*fraction(profile.fajr)
    latest = sunset + (after-sunset)*fraction(profile.isha)
    if fajr is None or fajr < earliest:
        # Give consecutive prayers separate minutes at the same night midpoint.
        fajr = floor(earliest)+1 if high=="middle" else earliest
        estimated.add(0)
    if profile.interval:
        fasting = ramadan_evening(local_date) if profile.ramadan else False
        isha = sunset + (profile.ramadan if fasting else profile.interval)
        if fasting is None:
            estimated.add(5)
            note = "خارج نطاق تقويم أم القرى. استُخدمت مدة العشاء المعتادة."
    elif isha is None or isha > latest:
        isha = floor(latest) if high=="middle" else latest
        estimated.add(5)
    if estimated and not note:
        note = "الأوقات المعلّمة بعلامة ≈ تقديرية وفق قاعدة خطوط العرض المرتفعة."
    margin = 0
    if jordan:
        margin = {"العقبة":3,"إربد":6,"معان":6,"الرمثا":6,"المفرق":6}.get(location.city,7)
    offsets = (adjust[0],0,adjust[1],adjust[2],adjust[3]+margin,adjust[4])
    rounding = ceil if profile.round_up else round
    values = [rounding(m)+a+b for m,a,b in zip((fajr,rise,noon,asr,sunset,isha),offsets,profile.offsets)]
    if any(b<=a for a,b in zip(values,values[1:])):
        return Daily(note=INVALID)
    rows = tuple((base+timedelta(minutes=m)).astimezone(location.zone) for m in values)
    return Daily(rows,tuple(sorted(estimated)),note)

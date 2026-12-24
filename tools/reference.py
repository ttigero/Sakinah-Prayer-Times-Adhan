# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Build-only comparison against adhanpy 1.0.5. Never uses device coordinates."""
import csv
from datetime import date,datetime,timezone
from pathlib import Path
import sys

from adhanpy.PrayerTimes import PrayerTimes
from astral import Observer
from astral.sun import elevation, noon
from adhanpy.calculation.CalculationParameters import CalculationParameters
from adhanpy.calculation.PrayerAdjustments import PrayerAdjustments
from adhanpy.calculation.HighLatitudeRule import HighLatitudeRule

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/"tests")]
import places
import prayers
from world_cases import CITIES
import sakinah as core


def reference(loc,day,profile):
    # Public reference conventions, expressed explicitly to avoid library defaults.
    offsets = list(profile.offsets)
    if loc.code=="JO":
        offsets[4] = 6 if loc.city=="إربد" else 7
    interval = profile.interval
    if loc.code=="SA" and day.month==2:  # The Feb 24 case is during Ramadan 1447
        interval = 120
    params = CalculationParameters(fajr_angle=profile.fajr,isha_angle=profile.isha,
        isha_interval=interval,method_adjustments=PrayerAdjustments(*offsets))
    if abs(loc.latitude)>48:
        params.high_latitude_rule = HighLatitudeRule.SEVENTH_OF_THE_NIGHT
    # Apply the same Aqrab al-balad rule independently with adhanpy solar events.
    lat = loc.latitude
    while True:
        try:
            observer = Observer(lat,loc.longitude)
            if elevation(observer,noon(observer,day),False)<=0:
                raise ValueError("No positive noon shadow")
            result = PrayerTimes((lat,loc.longitude),
                datetime.combine(day,datetime.min.time(),tzinfo=timezone.utc),
                calculation_parameters=params,time_zone=loc.zone)
            return [getattr(result,k) for k in ("fajr","sunrise","dhuhr","asr","maghrib","isha")],lat
        except (ValueError,RuntimeError,AttributeError):
            if lat<65:
                raise
            lat -= .5


def main():
    with open(ROOT/"docs/reference.csv","w",encoding="utf8") as output:
        out=csv.writer(output)
        out.writerow(["city","date","zone","profile","latitude used by reference","Sakinah HH:MM",
                      "adhanpy HH:MM","delta minutes in row order","maximum absolute minutes"])
        for cc,name,tz in CITIES:
            loc=places.search(cc,name,1)[0][0]
            cfg=places.assign(core.DEFAULT,loc)
            for month,day in [(2,24),(3,20),(6,21),(9,22),(12,21)]:
                d=date(2026,month,day)
                times=core.rows(d,cfg)
                ref,lat=reference(loc,d,prayers.profile_for(loc,cfg))
                delta=[int((a.timestamp()-b.timestamp())/60) for a,b in zip(times,ref)]
                fmt=lambda row:" ".join(core.clock(t,24) for t in row)
                out.writerow([name,d,tz,prayers.method_for(loc,"auto"),lat,fmt(times),fmt(ref),
                              " ".join(map(str,delta)),max(map(abs,delta))])


if __name__=="__main__":
    main()

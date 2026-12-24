# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Offline maintainer tool. See docs/WORLD.md for input files and licenses."""
import json
import re
import sqlite3
import sys
import zipfile
import zlib
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from babel import Locale
import numpy as np
from shapely.geometry import shape
from shapely.ops import clip_by_rect

SRC = Path(sys.argv[1])
OUT = Path(__file__).resolve().parents[1]/'assets/geo'
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(OUT.parents[1]))
from places import normalize

# Conventional localized spellings for the legacy list and common searches.
AR = {"JO": {"Amman":"عمّان","Irbid":"إربد","Zarqa":"الزرقاء","Aqaba":"العقبة"},
      "SA": {"Mecca":"مكة المكرمة","Riyadh":"الرياض"}, "US":{"New York City":"نيويورك",
      "New York":"نيويورك","Los Angeles":"لوس أنجلوس"}, "AE":{"Dubai":"دبي"},
      "EG":{"Cairo":"القاهرة"}, "GB":{"London":"لندن"}, "KW":{"Kuwait City":"مدينة الكويت"},
      "DE":{"Berlin":"برلين"}, "NO":{"Tromsø":"ترومسو","Tromso":"ترومسو"}}


def db(name):
    target = OUT/(name+".sqlite3")
    target.unlink(missing_ok=True)
    conn = sqlite3.connect(target)
    conn.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA temp_store=MEMORY;")
    return conn


def cities():
    c = db("places")
    c.executescript("""
        CREATE TABLE country(code TEXT PRIMARY KEY,ar TEXT,en TEXT) WITHOUT ROWID;
        CREATE TABLE city(id INTEGER PRIMARY KEY, country TEXT,ar TEXT,en TEXT,region TEXT,
                          lat INTEGER,lon INTEGER,tz TEXT,population INTEGER);
        CREATE TABLE alias(country TEXT,key TEXT,city INTEGER,PRIMARY KEY(country,key,city)) WITHOUT ROWID;
        CREATE TABLE country_name(key TEXT, country TEXT, PRIMARY KEY(key,country)) WITHOUT ROWID;
    """)
    regions = {line.split('\t')[0]:line.split('\t')[1] for line in
               (SRC/'admin1CodesASCII.txt').read_text().splitlines()}
    countries = {line.split('\t')[0]:line.split('\t')[4] for line in
                 (SRC/'countryInfo.txt').read_text().splitlines() if line and line[0]!='#'}
    arabic = Locale('ar').territories
    english = Locale('en').territories
    for code, name in countries.items():
        ar, en = arabic.get(code,name), english.get(code,name)
        c.execute('INSERT INTO country VALUES (?,?,?)',(code,ar,en))
        for alias in (ar,en,name,code,*{'US':['USA','أمريكا'],'GB':['UK','بريطانيا'],
                                      'AE':['UAE','الإمارات'],'SA':['السعودية']}.get(code,[])):
            c.execute("INSERT OR IGNORE INTO country_name VALUES (?,?)",(normalize(alias),code))
    with zipfile.ZipFile(SRC/'cities5000.zip') as archive:
        rows = {r[0]:r for r in (line.decode().rstrip('\n').split('\t') for line in archive.open('cities5000.txt'))}
    names = {}
    with zipfile.ZipFile(SRC/'alternateNamesV2.zip') as archive:
        for line in archive.open("alternateNamesV2.txt"):
            if b'\tar\t' not in line and b'\ten\t' not in line:
                continue
            _, key, lang, name, preferred, short, informal, historic, *_ = line.decode().split('\t')
            if key not in rows or lang not in ('ar','en') or historic or informal:
                continue
            if lang=='ar' and not re.search('[ء-ي]', name):
                continue
            names.setdefault((key,lang),[]).append((bool(preferred),not short,name))
    for key, row in rows.items():
        code, tz = row[8], row[17]
        if code not in countries or not tz:
            continue
        try:
            ZoneInfo(tz)
        except ZoneInfoNotFoundError:
            print('Unavailable zone',tz)
            continue
        def variants(lang):
            return [v[2] for v in sorted(names.get((key,lang), []), reverse=True)]
        english_names, arabic_names = variants("en"),variants("ar")
        en = (english_names or [row[2]])[0]
        ar = AR.get(code,{}).get(en) or AR.get(code,{}).get(row[2]) or (arabic_names or [''])[0]
        region = regions.get(code+'.'+row[10],'')
        c.execute('INSERT INTO city VALUES (?,?,?,?,?,?,?,?,?)',
                  (int(key),code,ar,en,region,round(float(row[4])*1e5),round(float(row[5])*1e5),tz,int(row[14])))
        for alias in set(map(normalize,[ar,en,row[1],row[2],*arabic_names,*english_names])):
            if alias:
                c.execute('INSERT INTO alias VALUES (?,?,?)',(code,alias,int(key)))
    c.executescript("""
        CREATE INDEX global_alias ON alias(key,city);
        CREATE INDEX by_country ON city(country,population DESC);
        CREATE INDEX by_pop ON city(population DESC);
        CREATE INDEX nearby ON city(lat,lon);
        VACUUM;
    """)
    print(c.execute("SELECT count(*),count(distinct country),sum(ar!='') FROM city").fetchone())
    c.close()


def polygons(geom):
    if geom.is_empty:
        return
    if geom.geom_type=='Polygon':
        yield geom
    elif hasattr(geom,'geoms'):
        for g in geom.geoms:
            yield from polygons(g)


def zones():
    c = db('zones')
    c.executescript("""
        CREATE TABLE polygon(id INTEGER PRIMARY KEY,tz TEXT,rings BLOB);
        CREATE VIRTUAL TABLE bounds USING rtree(id,xmin,xmax,ymin,ymax);
    """)
    with zipfile.ZipFile(SRC/'zones.zip') as z:
        raw = z.read(z.namelist()[0]).decode()
    decoder = json.JSONDecoder()
    pos = raw.index('[')+1
    while raw[pos] != ']':
        obj, pos = decoder.raw_decode(raw,pos)
        if raw[pos]==',':
            pos+=1
        zone = obj['properties']['tzid']
        for poly in polygons(shape(obj['geometry']).simplify(.00035, preserve_topology=True)):
            l,b,r,t=poly.bounds
            # Keep decoding bounded even for continents with complex coastlines.
            for x in range(int(l//5)*5,int(r//5)*5+1,5):
                for y in range(int(b//5)*5,int(t//5)*5+1,5):
                    for part in polygons(clip_by_rect(poly,x,y,x+5,y+5)):
                        data = bytearray()
                        for ring in (part.exterior,*part.interiors):
                            points = np.rint(np.asarray(ring.coords)*1e6).astype('<i4')
                            data.extend(len(points).to_bytes(4,'little'))
                            points[1:] -= points[:-1]
                            data.extend(points.tobytes())
                        pid=c.execute("INSERT INTO polygon(tz,rings) VALUES (?,?)",
                                      (zone,zlib.compress(data,9))).lastrowid
                        x1,y1,x2,y2=part.bounds
                        c.execute("INSERT INTO bounds VALUES (?,?,?,?,?)",(pid,x1,x2,y1,y2))
    c.commit()
    print(c.execute("SELECT count(*),count(distinct tz) FROM polygon").fetchone())
    c.execute('VACUUM')
    c.close()


if __name__=='__main__':
    cities()
    zones()

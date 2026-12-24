# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
import csv
from dataclasses import replace
from datetime import date,datetime,timedelta,timezone
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch, MagicMock

from gi.repository import Gio
import places
import prayers
import providers
import sakinah as app
import travel
from world_cases import CITIES


def cfg_for(cc,name,**opts):
    return places.assign(dict(app.DEFAULT,**opts),places.search(cc,name,1)[0][0])


class World(unittest.TestCase):
    def test_all_locations_seasons(self):
        for cc,name,zone in CITIES:
            cfg=cfg_for(cc,name)
            loc=places.active(cfg)
            self.assertEqual(loc.timezone,zone)
            self.assertEqual(places.timezone_at(loc.latitude,loc.longitude),zone)
            for month in (2,3,6,9,12):
                d=date(2026,month,21)
                data=app.daily(d,cfg)
                self.assertTrue(all(data.rows),(name,d))
                self.assertTrue(all(t.tzinfo==loc.zone for t in data.rows))
                self.assertEqual(data.rows[2].date(),d)
                self.assertTrue(all(a.timestamp()<b.timestamp() for a,b in zip(data.rows,data.rows[1:])))
                self.assertNotEqual(app.upcoming(data.rows[0],cfg)[0],"الشروق")

    def test_independent_reference(self):
        path=Path(__file__).resolve().parents[1]/"docs/reference.csv"
        with path.open() as f:
            rows=list(csv.reader(f))[1:]
        self.assertEqual(len(rows),120)
        codes={name:cc for cc,name,_ in CITIES}
        for name,d,zone,method,lat,values,ref,delta,maxdiff in rows:
            actual=app.rows(date.fromisoformat(d),cfg_for(codes[name],name))
            self.assertEqual(values," ".join(app.clock(t,24) for t in actual))
            self.assertLessEqual(int(maxdiff),4 if name=="Tromso" else 2)

    def test_profiles_and_custom(self):
        self.assertEqual(len(prayers.PROFILES),12)
        d=date(2026,4,1)
        for key in prayers.PROFILES:
            cfg=cfg_for("FR","Paris",method=key)
            std=app.rows(d,cfg)
            hanafi=app.rows(d,dict(cfg,asr=2))
            self.assertGreater(hanafi[3],std[3])
            self.assertEqual(std[:3]+std[4:],hanafi[:3]+hanafi[4:])
        # With the automatic seventh-night limit in Paris both angles can be capped.
        cfg.update(method="custom",high="middle",fixed_isha=True,isha_minutes=100)
        ts=app.rows(d,cfg)
        self.assertEqual(ts[-1].timestamp()-ts[-2].timestamp(),6000)
        self.assertLess(app.rows(d,dict(cfg,fajr_angle=19.5))[0],ts[0])
        self.assertEqual(prayers.method_for(places.active(cfg),"auto"),"mwl")
        self.assertEqual(prayers.method_for(places.active(cfg),"egypt"),"egypt")

    def test_isha_ramadan(self):
        cfg=cfg_for("SA","Riyadh")
        for d,minutes in [(date(2026,2,16),90),(date(2026,2,17),120),
                          (date(2026,3,1),120),(date(2026,6,1),90)]:
            ts=app.rows(d,cfg)
            self.assertEqual((ts[-1]-ts[-2]).total_seconds()/60,minutes)

    def test_dst_elapsed(self):
        cfg=cfg_for("US","New York")
        z=places.active(cfg).zone
        for d,amount in [(date(2026,3,8),"01:00:00"),(date(2026,11,1),"03:00:00")]:
            start=datetime(d.year,d.month,d.day,1,30,tzinfo=z)
            end=start.replace(hour=3)
            self.assertEqual(app.countdown(start,end),amount)
        first=datetime(2026,11,1,1,30,tzinfo=z,fold=0)
        self.assertEqual(app.countdown(first,first.replace(fold=1)),"01:00:00")
        local=app.local_now(cfg,datetime(2026,1,1,2,tzinfo=timezone.utc))
        self.assertEqual(local.date(),date(2025,12,31))
        self.assertNotEqual(datetime(2006,3,15,tzinfo=z).utcoffset(),datetime(2026,3,15,tzinfo=z).utcoffset())

    def test_date_line_and_partial_hours(self):
        d=date(2026,2,21)
        for lat,lon,zone,hours in [(1.87,-157.42,"Pacific/Kiritimati",14),(-13.83,-171.75,"Pacific/Apia",13),
                                 (27.7,85.32,"Asia/Kathmandu",5.75),(28.61,77.2,"Asia/Kolkata",5.5),
                                 (-43.95,-176.55,"Pacific/Chatham",13.75)]:
            self.assertEqual(places.timezone_at(lat,lon),zone)
            loc=places.Location("test","ZZ","test","",lat,lon,zone)
            cfg=places.assign(app.DEFAULT,loc)
            ts=app.rows(d,cfg)
            self.assertTrue(all(t.date()==d for t in ts))
            self.assertEqual(ts[2].utcoffset().total_seconds()/3600,hours)
            self.assertEqual(app.upcoming(ts[-1],cfg)[1],app.rows(d+timedelta(days=1),cfg)[0])

    def test_polar_and_cross_midnight(self):
        cfg=cfg_for("NO","Tromso")
        d=date(2026,6,21)
        for day in (d,date(2026,12,21)):
            for high in prayers.HIGH:
                data=app.daily(day,dict(cfg,high=high))
                self.assertTrue(data.note)
                self.assertEqual(data.estimated,tuple(range(6)))
                self.assertTrue(all(data.rows))
        ts=app.rows(d,cfg)
        self.assertEqual(ts[-1].date(),d+timedelta(days=1))
        name,event=app.upcoming(ts[-1]-timedelta(seconds=3),cfg)
        self.assertEqual((name,event),("العشاء",ts[-1]))
        got=[]
        state=app.Reminders()
        state.tick(ts[-1],0,cfg,lambda *args:got.append(args))
        state.tick(ts[-1],1,cfg,lambda *args:got.append(args))
        self.assertEqual(len(got),1)
        self.assertIn("≈",got[0][1])
        for lat in (69.6489,67.1,65.88,78.22,89.9999,-85):
            test=places.assign(cfg,replace(places.active(cfg),latitude=lat))
            for i in range(365):
                events=app.rows(date(2026,1,1)+timedelta(days=i),test)
                self.assertTrue(all(events),(lat,i))
                self.assertTrue(all(a.timestamp()<b.timestamp() for a,b in zip(events,events[1:])))

    def test_invalid_times_and_adjustment(self):
        cfg=cfg_for("NO","Tromso",adjust=[0,30,-30,0,0])
        d=date(2026,12,21)
        data=app.daily(d,cfg)
        self.assertTrue(data.note)
        self.assertFalse(any(data.rows))
        ts=datetime(2026,12,21,10,0,tzinfo=timezone.utc)
        self.assertIsNone(app.upcoming(ts,cfg)[1])
        app.Reminders().tick(ts,1,cfg,lambda *_:self.fail("Invalid prayer fired"))

    def test_shared_midnight_and_invalid_intervals(self):
        cfg=cfg_for("NO","Tromso",high="middle")
        d=date(2026,6,21)
        for lat in (51.5,69.6489,89.9999,-85):
            site=places.assign(cfg,replace(places.active(cfg),latitude=lat))
            for i in range(365):
                day=d+timedelta(days=i)
                before=app.rows(day,site)[-1]
                following=app.rows(day+timedelta(days=1),site)[0]
                self.assertLess(before.timestamp(),following.timestamp())
        invalid=dict(cfg,method="custom",fixed_isha=True,isha_minutes=300)
        self.assertEqual(app.daily(d,invalid).note,prayers.INVALID)

    def test_bilingual_and_pagination(self):
        self.assertEqual(places.countries("الأردن"),places.countries("Jordan"))
        self.assertEqual(places.search("JO","عمان"),places.search("JO","Amman"))
        self.assertEqual(places.search("US","نيويورك")[0][0].city,"نيويورك")
        self.assertNotEqual(places.search("CA","London")[0],places.search("GB","London")[0])
        first=places.search("US","sa",30)
        second=places.search("US","sa",30,1)
        self.assertEqual((len(first),len(second)),(30,30))
        self.assertFalse(set(first)&set(second))
        self.assertEqual(places.search("XX","' OR 1=1 --"),[])

    def test_reverse_and_borders(self):
        loc,review=places.reverse(31.9539,35.9106,"portal",8)
        self.assertEqual((loc.city,loc.code,loc.timezone),("عمّان","JO","Asia/Amman"))
        self.assertEqual((loc.latitude,loc.longitude),(31.9539,35.9106))
        self.assertFalse(review)
        self.assertTrue(places.reverse(42.323,-83.04,"geoclue",3000)[1])
        self.assertTrue(places.reverse(31.9539,35.9106,"portal",10000)[1])
        with self.assertRaises(ValueError):
            places.reverse(31,35,"portal",500000)
        with self.assertRaises(ValueError):
            places.timezone_at(float("nan"),1)

    def test_no_silent_default_and_migration(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(app,"CONFIG",Path(tmp)/"settings.json"):
            cfg=app.read_config()
            self.assertIsNone(places.active(cfg))
            self.assertFalse(cfg["auto_location"] or cfg["allow_ip"])
            self.assertFalse(any(app.rows(date.today(),cfg)))
            old=dict(city="إربد",adjust=[3,-5,1,7,-4],time_format=24,minutes=47)
            app.store_config(old)
            migrated=app.read_config()
            self.assertTrue(all(migrated[k]==v for k,v in old.items()))
            self.assertEqual(migrated["location"]["source"],"legacy")
            cfg=cfg_for("US","New York",method="isna")
            app.store_config(cfg)
            self.assertEqual(app.CONFIG.stat().st_mode&0o777,0o600)
            self.assertEqual(cfg,app.read_config())
            cfg["location"]["latitude"]=float("inf")
            app.store_config(cfg)
            self.assertIsNone(places.active(app.read_config()))
            self.assertIsNotNone(app.read_config()["categories"])

    def test_movement_priority_and_no_replay(self):
        cfg=cfg_for("US","New York")
        events=app.times(date(2026,12,24),cfg)
        got=[]
        state=app.Reminders()
        state.moved(events[0]+timedelta(seconds=20))
        for stamp in [events[0]+timedelta(seconds=30),events[1],events[1]+timedelta(seconds=1)]:
            state.tick(stamp,0,cfg,lambda *args:got.append(args))
        self.assertEqual(len(got),1)
        self.assertIn("الظهر",got[0][0])


class Providers(unittest.TestCase):
    def test_weak_wifi_and_stale_gps(self):
        for fix in [{},{"Accuracy":-1},{"Timestamp":(int(time.time())-3600,0)}]:
            with self.assertRaises(providers.Failure):
                providers.validated_fix(dict({"Latitude":31.9,"Longitude":35.9},**fix) if fix else fix,"portal")
        fix=providers.validated_fix(dict(Latitude=31.9539,Longitude=35.9106,Accuracy=5),"geoclue")
        self.assertFalse(fix[1])

    @patch("http.client.HTTPSConnection")
    def test_ip_consent_cache_rate_limits(self,connection):
        response=connection.return_value.getresponse.return_value
        response.status=200
        response.read.return_value=json.dumps(dict(success=True,latitude=40.7,longitude=-74)).encode()
        provider=providers.IPProvider()
        tok=Gio.Cancellable()
        a=provider.locate(tok)
        self.assertTrue(a[1])
        self.assertEqual(a,provider.locate(tok))
        self.assertEqual(connection.call_count,1)
        provider.clear()
        response.status=429
        for _ in range(2):
            with self.assertRaisesRegex(providers.Failure,"limit"):
                provider.locate(tok)
        self.assertEqual(connection.call_count,2)
        response.status=500
        with self.assertRaisesRegex(providers.Failure,"network"):
            providers.IPProvider().locate(tok)

    def test_background_and_vpn_confirmation(self):
        app_mock=MagicMock()
        app_mock.window.get_window.return_value=None
        app_mock.cfg=dict(cfg_for("JO","Amman"),auto_location=True)
        pane=app_mock.window.geo
        pane.allow_ip.get_active.return_value=False
        service=travel.Travel(app_mock)
        with patch.object(providers,"Request") as start:
            service.start(True,True)
            start.assert_not_called()
            pane.allow_ip.get_active.return_value=True
            service.start(True,True)
            self.assertIs(start.call_args.args[0].__self__,service.ip)
        # Simulated WireGuard egress abroad. Background IP cannot replace Jordan.
        vpn_location=replace(places.search("US","New York",1)[0][0],source="ip")
        service.interactive=False
        service.finished((vpn_location,False),None,True)
        app_mock.update_location.assert_not_called()
        service.interactive=True
        service.finished((vpn_location,True),None,True)
        pane.confirm.assert_called_once_with(vpn_location)
        app_mock.update_location.assert_not_called()
        service.stop()

    def test_network_debounce_and_resume(self):
        owner=MagicMock()
        owner.cfg=dict(cfg_for("GB","London"),auto_location=True,refresh_hours=0)
        tracker=travel.Travel(owner)
        with patch.object(tracker,"start") as start:
            tracker.network_changed(None,True)
            first=tracker.debounce
            tracker.network_changed(None,True)
            self.assertNotEqual(first,tracker.debounce)
            tracker.network_changed(None,False)
            self.assertIsNone(tracker.debounce)
            tracker.refresh("resume")
            start.assert_called_once()
            tracker.last_attempt=time.monotonic()
            tracker.refresh("resume")
            self.assertEqual(start.call_count,1)
        tracker.stop()

    def test_saved_offline_and_permission_policy(self):
        owner=MagicMock()
        owner.window=None
        owner.cfg=dict(cfg_for("US","New York"),auto_location=True,refresh_hours=0)
        tracker=travel.Travel(owner)
        tracker.finished(None,"missing",False)
        self.assertFalse(tracker.suspended)
        owner.cfg["use_saved"]=False
        tracker.finished(None,"timeout",False)
        self.assertTrue(tracker.suspended)
        owner.schedule.assert_called_once()
        with tempfile.TemporaryDirectory() as tmp,patch.object(app,"CONFIG",Path(tmp)/"cfg"):
            app.store_config(owner.cfg)
            tracker.finished(None,"denied",False)
            self.assertTrue(app.read_config()["location_denied"])
            with patch.object(providers,"Request") as start:
                tracker.refresh("startup")
                start.assert_not_called()
        tracker.stop()

    def test_offline_first_use_and_saved_cli(self):
        import os,sys,subprocess
        with tempfile.TemporaryDirectory() as tmp:
            cfg=Path(tmp)/"sakinah/settings.json"
            args=[sys.executable,str(app.SCRIPT),"--times"]
            env=dict(os.environ,XDG_CONFIG_HOME=tmp)
            self.assertIn(prayers.NO_LOCATION,subprocess.check_output(args,env=env,text=True))
            self.assertFalse(cfg.exists())
            cfg.parent.mkdir()
            cfg.write_text(json.dumps(cfg_for("AU","Sydney")))
            self.assertIn("Australia/Sydney",subprocess.check_output(args,env=env,text=True))

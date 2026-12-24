# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
import unittest
import os,sys,tempfile
from pathlib import Path
from datetime import date,datetime,timedelta
from unittest.mock import patch
import subprocess,fcntl
import sakinah as app

class Test(unittest.TestCase):
    def setUp(self):
        self.cfg=app.places.assign(app.DEFAULT,app.places.legacy("عمّان"))
        self.day=date(2026,12,24)
        self.events=app.times(self.day,self.cfg)
        self.state=app.Reminders()
        self.out=[]
        self.add=lambda *args:self.out.append(args)
    def test_years(self):
        for city in app.CITIES:
            for i in range(731):
                day=date(2027,1,1)+timedelta(days=i)
                events=app.times(day,app.places.assign(self.cfg,app.places.legacy(city)))
                self.assertEqual(len(events),5)
                self.assertTrue(all(e.date()==day and e.second==0 for e in events))
                self.assertTrue(all((b-a).total_seconds()>3600 for a,b in zip(events,events[1:])))
    def test_samples(self):
        for d,target in (("2026-06-21",[230,758,979,1193,1286]),
                         ("2026-12-09",[358,749,914,1059,1139]),
                         ("2026-12-17",[363,753,917,1061,1142])):
            events=app.times(date.fromisoformat(d),self.cfg)
            self.assertLessEqual(max(abs(e.hour*60+e.minute-v) for e,v in zip(events,target)),1)
    def test_5(self):
        self.cfg['dhikr']=False
        for e in self.events:
            for k in [-1,0,1,15,50,59,60,120]:
                self.state.tick(e+timedelta(seconds=k),e.timestamp()+k,self.cfg,self.add)
        self.assertEqual(len(self.out),5)
        for k in range(5):
            self.assertIn(app.PRAYERS[k],self.out[k][0])
    def test_reminders(self):
        self.cfg['prayers']=False
        for k in [0,1799,1800,1801,3599,3600,100000]:
            self.state.tick(self.events[0],k,self.cfg,self.add)
        self.assertEqual(len(self.out),3)
        received = {body for title,body in self.out}
        self.assertEqual(len(received),3)
        self.assertTrue(received.issubset(app.phrases(self.cfg)))
    def test_never_replay(self):
        self.cfg['dhikr']=False
        self.state.tick(self.events[0]+timedelta(minutes=10),0,self.cfg,self.add)
        self.assertFalse(self.out)
    def test_priority(self):
        e=self.events[0]
        self.state.tick(e-timedelta(minutes=30),0,self.cfg,self.add)
        self.state.tick(e,1800,self.cfg,self.add)
        self.assertEqual(len(self.out),1)
        self.assertIn('الفجر',self.out[0][0])
    def test_disabled(self):
        self.cfg.update(prayers=False,dhikr=False)
        for e in self.events:
            self.state.tick(e,e.timestamp(),self.cfg,self.add)
        self.assertFalse(self.out)
    def test_offset(self):
        delays=[-2,3,9,10,-30]
        actual=app.times(self.day,dict(self.cfg,adjust=delays))
        self.assertEqual([int((b-a).total_seconds()/60) for a,b in zip(self.events,actual)],delays)
    def test_message(self):
        v=app.notice_args("سكينة","أستغفر الله")
        self.assertEqual(v.get_type_string(),"(susssasa{sv}i)")
        self.assertEqual(v.unpack()[4],"أستغفر الله")
    def test_config_worker(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'sakinah'
            with patch.multiple(app,DIR=folder,CONFIG=folder/'settings.json',START=Path(tmp)/'sakinah.desktop'):
                app.save(self.cfg,True)
                subprocess.run(['desktop-file-validate',app.START],check=True)
                self.assertEqual(self.cfg,app.read_config())
                with patch.object(app,'now',return_value=self.events[0]),patch.object(app.time,'sleep',side_effect=lambda _:app.save(dict(self.cfg,dhikr=False,prayers=False),False)):
                    app.worker(self.add)
                self.assertFalse(app.START.exists())
                self.assertEqual(len(self.out),1)
                app.save(self.cfg,False)
                with (app.DIR/'running.lock').open('a') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX)
                    app.worker(lambda *args:self.fail("duplicate"))
                app.atomic(app.CONFIG,'{"minutes": -1}')
                self.assertEqual(app.DEFAULT,app.read_config())
if __name__=="__main__":
    unittest.main(verbosity=2)

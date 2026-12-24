# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
import contextlib
import io
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import sakinah as app


class Core(unittest.TestCase):
    def test_damaged_profile_and_category_recovery(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(app,"CONFIG",Path(tmp)/"settings.json"):
            cfg = dict(self.cfg, categories=[app.CATEGORIES[2],app.CATEGORIES[0],app.CATEGORIES[2]])
            cfg["location"]["city"] = "\ud800"
            app.atomic(app.CONFIG, json.dumps(cfg))
            cleaned = app.read_config()
            self.assertIsNone(cleaned["location"])
            self.assertEqual(cleaned["categories"],[app.CATEGORIES[2],app.CATEGORIES[0]])
            app.atomic(app.CONFIG, "[" * 2000)
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(app.read_config(),app.DEFAULT)
            self.assertNotIn(tmp,err.getvalue())

    def setUp(self):
        self.cfg = app.places.assign(app.DEFAULT,app.places.legacy("عمّان"))
        self.day = date(2026, 12, 24)
        self.t = datetime(2026, 12, 24, 13, 55, 24, tzinfo=app.ZONE)
        self.prayers = app.times(self.day, self.cfg)
        self.output = []
        self.send = lambda *args: self.output.append(args)

    def test_display(self):
        for (hour, minute), label in [((0, 0), "12:00 ص"), ((12, 0), "12:00 م"),
                                      ((13, 0), "01:00 م"), ((23, 59), "11:59 م")]:
            t = self.t.replace(hour=hour, minute=minute)
            self.assertEqual(app.clock(t), label)
            self.assertEqual(app.clock(t, 24), f"{hour:02d}:{minute:02d}")
        self.assertEqual(app.arabic_date(self.t), "الخميس، 24 ديسمبر 2026")
        self.assertEqual(app.hijri_date(self.day), "15 رجب 1448 هـ")
        self.assertEqual(app.hijri_date(date(2100, 1, 1)), "")

    def test_listing_notice_and_cache(self):
        for fmt in (12, 24):
            cfg = dict(self.cfg, time_format=fmt)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                app.listing(self.day, cfg)
            self.assertIn("الشروق", out.getvalue())
            self.assertEqual(len(out.getvalue().splitlines()), 7)
            name, event = app.upcoming(self.t, cfg)
            title, body = app.prayer_notice(name, event, cfg)
            self.assertIn(app.clock(event, fmt), body)
            self.assertIn(app.clock(event, fmt), out.getvalue())
            notice = app.notice_args(title, body).unpack()
            self.assertTrue(notice[6]["suppress-sound"])
            self.assertTrue(Path(notice[2]).exists())
        misses = app.schedule.cache_info().misses
        for n in range(120):
            app.upcoming(self.t + timedelta(seconds=n), self.cfg)
        self.assertEqual(app.schedule.cache_info().misses, misses)

    def test_rollover(self):
        self.assertEqual(app.countdown(self.t, self.prayers[2]), "01:24:36")
        for i, event in enumerate(self.prayers):
            self.assertEqual(app.upcoming(event-timedelta(microseconds=1), self.cfg)[0], app.PRAYERS[i])
            name, nxt = app.upcoming(event, self.cfg)
            self.assertGreater(nxt, event)
            self.assertEqual(name, (app.PRAYERS + ("فجر الغد",))[i+1])
        midnight = self.t.replace(hour=0, minute=0, second=0) + timedelta(days=1)
        self.assertEqual(app.upcoming(midnight, self.cfg)[1], app.upcoming(self.prayers[-1], self.cfg)[1])
        self.assertEqual(app.upcoming(midnight, self.cfg)[0], "الفجر")
        self.assertEqual(app.countdown(midnight, midnight-timedelta(hours=3)), "00:00:00")

    def test_sunrise_is_not_prayer(self):
        for city in app.CITIES:
            cfg = app.places.assign(self.cfg,app.places.legacy(city))
            for i in range(0, 366, 7):
                day = self.day + timedelta(days=i)
                rows = app.rows(day, cfg)
                self.assertLess(rows[0], rows[1])
                self.assertLess(rows[1], rows[2])
                self.assertEqual(app.upcoming(rows[1], cfg)[0], "الظهر")
                app.Reminders().tick(rows[1], 0, cfg, self.send)
                self.assertEqual(app.rows(day, dict(cfg, adjust=[15]*5))[1], rows[1])
        self.assertEqual(self.output, [])

    def test_bag_and_restart(self):
        pool = app.phrases(self.cfg)
        self.assertEqual(len(set(pool)), len(pool))
        self.assertGreaterEqual(len(pool), 50)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"state.json"
            prior = None
            for cycle in range(3):
                seen = set()
                for i in range(len(pool)):
                    state = app.Reminders(path)
                    state.tick(self.t, 0, self.cfg, self.send)
                    state.tick(self.t, 1800, self.cfg, self.send)
                    body = self.output[-1][1]
                    self.assertNotEqual(body, prior)
                    self.assertNotIn(body, seen)
                    prior = body
                    seen.add(body)
                self.assertEqual(set(pool), seen)

    def test_categories_order_and_failures(self):
        state = app.Reminders()
        cfg = dict(self.cfg, categories=list(app.CATEGORIES[1:3]), order="ordered")
        state.tick(self.t, 0, cfg, self.send)
        state.tick(self.t, 1800, cfg, self.send)
        self.assertEqual(self.output[0][1], app.phrases(cfg)[0])
        cfg["categories"] = [app.CATEGORIES[5]]
        with self.assertRaises(OSError):
            state.tick(self.t, 3600, cfg, lambda *_: (_ for _ in ()).throw(OSError()))
        state.tick(self.t, 5400, cfg, self.send)
        self.assertEqual(self.output[-1][1], app.phrases(cfg)[0])
        state.tick(self.t, 7200, dict(cfg, city="جرش"), self.send)
        self.assertEqual(self.output[-1][1], app.phrases(cfg)[1])

    def test_pause_resume_quiet(self):
        cfg = dict(self.cfg, quiet=True)
        for h, m in [(23, 0), (23, 59), (0, 0), (6, 59)]:
            self.assertTrue(app.quiet(self.t.replace(hour=h, minute=m), cfg))
        for h in (7, 18, 22):
            self.assertFalse(app.quiet(self.t.replace(hour=h), cfg))
        self.assertTrue(app.quiet(self.t, dict(cfg, quiet_from="13:00", quiet_to="14:00")))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"state.json"
            state = app.Reminders(path)
            for n in [15, 30, 60]:
                state.set_pause(self.t, n)
                self.assertTrue(app.Reminders(path).paused(self.t))
                self.assertFalse(state.paused(self.t+timedelta(minutes=n)))
            state.tick(self.t, 0, cfg, self.send)
            state.tick(self.t, 1800, cfg, self.send)
            self.assertEqual(self.output, [])
            state.set_pause(self.t, 0)
            state.tick(self.t, 3600, cfg, self.send)
            self.assertEqual(len(self.output), 1)
            state.set_pause(self.prayers[0], 60)
            state.tick(self.prayers[0], 5400, cfg, self.send)
            self.assertIn("الفجر", self.output[-1][0])
            app.Reminders(path).tick(self.prayers[0], 0, cfg, self.send)
            self.assertEqual(len(self.output), 2)

    def test_suspend_priority_and_clock_change(self):
        state = app.Reminders()
        state.tick(self.t, 0, self.cfg, self.send)
        state.tick(self.prayers[2]-timedelta(seconds=10), 30000, self.cfg, self.send)
        state.tick(self.prayers[2], 30010, self.cfg, self.send)
        self.assertEqual(len(self.output), 1)
        self.assertIn("العصر", self.output[-1][0])
        state.tick(self.prayers[2]+timedelta(hours=7), 90000, self.cfg, self.send)
        state.tick(self.prayers[2], 90001, self.cfg, self.send)
        self.assertEqual(len(self.output), 2)
        self.assertEqual(self.output[-1][0], app.DHIKR_TITLE)

    def test_upgrade(self):
        old = dict(city="العقبة", prayers=False, dhikr=True, minutes=117, adjust=[-1, 2, 5, -30, 30],
                   future_setting=43)
        with tempfile.TemporaryDirectory() as tmp, patch.multiple(
                app, CONFIG=Path(tmp)/"settings.json", START=Path(tmp)/"sakinah.desktop"):
            app.atomic(app.CONFIG, json.dumps(old))
            app.atomic(app.START, "old")
            new = app.read_config()
            self.assertEqual(new, app.places.assign({**app.DEFAULT, **old},app.places.legacy(old["city"])))
            self.assertEqual(app.START.read_text(), "old")
            self.assertEqual(new["time_format"], 12)
            app.save(new, True)
            self.assertIn("--background", app.START.read_text())
            self.assertEqual(new, app.read_config())
            app.save(dict(new, start_in_tray=False, time_format=24), True)
            self.assertNotIn("--background", app.START.read_text())
            self.assertEqual(app.read_config()["time_format"], 24)
            for broken in ("[1]", "null", '{"prayers":"no","city":{},"adjust":[0]}'):
                app.atomic(app.CONFIG, broken)
                self.assertEqual(app.read_config(), app.DEFAULT)

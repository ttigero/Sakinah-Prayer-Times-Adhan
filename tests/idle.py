# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Measure an isolated background launch on Linux. Run with no existing Sakinah."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import json

APP = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]/"sakinah.py"


def sample(proc):
    if proc.poll() is not None:
        raise SystemExit("Background process exited. Check whether another instance owns the session.")
    folder = Path("/proc") / str(proc.pid)
    ticks = (folder/"stat").read_text().split()
    rss = next(s for s in (folder/"status").read_text().splitlines() if s.startswith("VmRSS:"))
    return time.monotonic(), int(ticks[13])+int(ticks[14]), int(rss.split()[1])


with tempfile.TemporaryDirectory() as tmp:
    cfg = Path(tmp)/"sakinah/settings.json"
    cfg.parent.mkdir()
    cfg.write_text(json.dumps(dict(city="عمّان", prayers=False, dhikr=True, minutes=30, adjust=[0]*5)))
    proc = subprocess.Popen([sys.executable, str(APP), "--background"], env=dict(os.environ, XDG_CONFIG_HOME=tmp))
    try:
        time.sleep(3)
        start, ticks, initial = sample(proc)
        time.sleep(60)
        end, ticks_done, final = sample(proc)
        cpu = 100*(ticks_done-ticks)/os.sysconf("SC_CLK_TCK")/(end-start)
        print(f"{end-start:.2f} s, {ticks_done-ticks} ticks, {cpu:.4f}% of one CPU, {initial} to {final} KiB RSS")
        if cpu > 1 or final-initial > 8192:
            raise SystemExit("Investigate unexpected idle activity or memory growth")
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)

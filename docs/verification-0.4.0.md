# Sakinah 0.4.0 verification

Tested on 2026-12-24 on Deepin 25 x86-64, Python 3.12.13 and GTK 3.24.41. The tested package is `sakinah_0.4.0_all.deb`, 14,441,720 bytes, installed size 24,172 KiB. SHA-256 `565e28afd42ee0bf77693d01e238f0b43eaaa34922214ba0304cd96b45834c87`.

## Regression tests

| Suite | 0.3.0 baseline | 0.4.0 | Coverage |
| --- | ---: | ---: | --- |
| verify.py | 10 | 10 | Prayer and Athkar delivery, offsets, preference handling, priority, duplicate prevention |
| unittest discovery | 28 | 29 | Category recovery, malformed preferences, rotation, DST, date changes, travel, polar estimates, reference schedules, provider policies |
| native_bus.py | 5 | 5 | Portal, GeoClue, denial, cancellation, timeout and missing service on a private bus |
| gui.py | 8 | 9 | Arabic layout, Cairo faces, tray popup, countdown, settings, saved login entry, both themes and offline About text |
| session.py | 1 | 2 | First use, single instance, tray registration and recovery, menu, suppressed notification sound and exit |
| **Passed** | **52** | **55** | **0 failures, 0 skips** |

Nine GUI tests and two session tests also passed against the installed files. These are repeat runs of the same tests. A dedicated Xvfb server displayed GTK windows. The private D-Bus session used test hosts for tray registration and notification delivery. The Deepin X11 session separately reported a registered StatusNotifier host and DeepinNotifications 3.0. No notifications were sent to a personal session by these tests.

The fixed-date tray PNGs matched the baseline byte for byte in light, dark, 125%, 150% and 200% renders. Five 1500 × 1000 PNGs came from installed GTK windows in an isolated session using Riyadh. All five pages fitted without vertical scrolling. No personal profile or desktop was captured.

100 popup open/close cycles showed 0 KiB change in resident memory in the final source and installed runs. A separate 60-second background sample with a tray host and both reminder types enabled measured 36,012 KiB RSS at both ends and zero process CPU ticks. Longer sessions may differ.

## Packaging and rights

- **PASS** — `dpkg-deb` fields, ownership, file modes, payload checksums, launcher, fonts, SVGs, mosque image, both SQLite files and offline notices. No maintainer scripts, services, user settings, recordings or debug packages. APT simulation proposed one upgrade and no additions or removals.
- **PASS** — Fresh dpkg install, launch, purge, 0.3.0 install, upgrade to 0.4.0, launch and removal. A disposable, network-isolated package root used a copy of the host package inventory and the Deepin runtime. The legacy Amman configuration and CLI timetable matched after upgrade. Removal preserved the test profile. The installed host application was left unchanged.
- **PASS** — `desktop-file-validate`, AppStream 1.0.5 strict file and tree checks, and Lintian 2.122.0 with failure threshold set to warning. AppStream reports one pedantic note about uppercase in the stable component ID `io.github.ttigero.Sakinah`.
- **PASS** — GNU GPLv3 text matched the system copy. The project owner confirmed rights to the graphics. The five external notices cover Cairo, HijriDate, GeoNames, Unicode CLDR and the derived time-zone database. The HijriDate module and notice matched the upstream 2.5.0 wheel.
- **WARNING** — The public [community guide](https://www.deepin.org/en/deliver-applications/) lists older target releases. The [submission assistant](https://www.deepin.org/zh/deepin-appstore-utpublisher/) obtains current targets from the service. Confirm a Deepin 25 DEB target in the account before submitting.
- **NOT TESTED** — Authenticated store form, publication or acceptance, end-to-end use of the running personal panel, a real login cycle, physical location hardware, external IP lookup, Wayland, non-x86 hardware and other distributions. Audio playback is inapplicable.

Reproduction steps are in the source tree under `docs/development.md` and `docs/packaging.md`.

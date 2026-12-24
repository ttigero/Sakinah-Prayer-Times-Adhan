# Sakinah 0.2.0 for Deepin 25

The [Debian package](../dist/sakinah_0.2.0_all.deb) retains the name `sakinah` and architecture `all`. The Python 3, PyGObject and GTK 3 stack is unchanged. No system install, package removal, commit or push was performed by this project work.

## What changed

A single desktop process manages reminders, settings and a native StatusNotifierItem. The icon exposes eight actions through DBusMenu. The GTK fallback menu uses the same callbacks. Launching the program again opens settings in that process. Closing settings hides the window. The tray Exit action stops the process. The login preference stays independent of the two notification switches so the tray can run on its own.

The fixed header and six rows use Cairo and local SVGs. Only the visible countdown updates each second. The clock uses Amman time and recalculates the remaining interval from the current instant. Sunrise is a separate morning horizon calculation. It has no notification, adjustment, or next-prayer slot. After Isha, the hero shows tomorrow's calculated Fajr and no past row is highlighted. The Gregorian header follows the design. The Hijri date is available in the header tooltip and on the main page, calculated from the bundled Umm al-Qura table. The calendar may differ from local announcements.

Prayer offsets, all 15 cities, notification switches and custom intervals remain available. Settings are divided into home, prayer, Athkar, appearance and general sections. The default display is 12-hour Arabic with Western digits. The saved 24-hour format also applies to prayer notification previews and CLI output. The source and package support `--times`, `--test`, `--background`, `--popup` and `--version`.

### Repeated Istighfar

The 0.1.0 worker cycled through three Istighfar phrases under the same title. Each worker started at index zero. Restarting before the next interval could therefore produce the same first phrase on successive runs. No personal profile was present for diagnosis. The source shows this mechanism, but the exact restart history is unknown.

The offline collection now contains 59 different phrases in nine categories. The default shuffle bag persists the remaining entries, last delivered phrase and active collection. A new cycle avoids starting with the last phrase of the previous cycle. Settings saves preserve progress. A sequential option, category selection, quiet hours spanning midnight, timed pause, resume and independent previews are available. Prayer notifications take priority. A separate state file also stores prayer delivery history and the pause deadline. See [text and asset sources](SOURCES.md).

## Visual check

| Light mode | Dark mode |
| --- | --- |
| ![Reference fixture in the GTK popup](screenshots/popup-light.png) | ![Dark variant](screenshots/popup-dark.png) |

The body measures 374 × 456 logical pixels with an 18-pixel radius, a 350 × 106 hero and six 32-pixel rows. The full transparent window is 404 × 486 including the pointer and shadow area. The supplied 2172 × 724 PNG is byte-for-byte unchanged. Its aspect ratio and bottom-center anchor are preserved. The comparison used the requested Thursday, 24 December 2026 Amman fixture at 13:55:24. The card shows Asr at 03:20 م and 01:24:36 remaining. The fixture alone sets sunrise to 07:27. The real schedule calculates 07:34.

Visual inspection led to corrections to RTL alignment, countdown spacing, initial footer focus styling and main window height. Cairo glyph shapes, skyline placement and the desktop shadow can differ from the raster reference. The comparison is visual and does not establish pixel identity.

- [Live packaged popup on DDE](screenshots/deepin-popup.png) and [native DDE context menu](screenshots/deepin-menu.png)
- [Home](screenshots/home.png), [dark home with 24-hour display](screenshots/home-dark.png) and [Athkar settings](screenshots/athkar.png)
- [125%](screenshots/popup-125.png), [150%](screenshots/popup-150.png) and [200%](screenshots/popup-200.png) test renders

## Verification on 24 December 2026

All 25 test cases passed. The [test and build log](verification.log) includes the final runs and both APT simulations.

| Suite | Result | Coverage |
| --- | --- | --- |
| Original suite | 10/10 | Passed on the original source. Rerun after updating two expectations for shuffle order and invalid-field recovery. |
| Core regressions | 9/9 | Display formats, rollover, cached schedules, priority, simulated clock jumps, restart persistence, quiet hours, migration and input validation |
| GTK | 5/5 | Live countdown, highlight transitions, dismissal, controls, theme changes, font lookup, work areas and repeated use |
| Session integration | 1/1 | Extracted package, duplicate launch, D-Bus activation and menu events, test notification, watcher restart, startup with a legacy configuration, and exit |

An independent comparison against the original 0.1.0 code matched all 109,650 prayer timestamps across 731 days beginning January 2026, 15 cities and two sets of adjustments. In a temporary configuration, the autostart file passed desktop-file-validate. Tests also exercised failure and retry of Athkar delivery.

On the actual Deepin 25 X11 session, the icon appeared in the dock's overflow panel. A primary click opened the popup, Escape dismissed it, and a right-click displayed all eight actions. The desktop notification service accepted a silent test call. The extracted final executable registered with the live watcher, opened at the supplied anchor inside the work area, closed on a second activation and exited via the menu event. The host controls overflow grouping, system fonts and notification visibility. No dock preferences were changed.

Virtual X tests used 1920 × 1200, 1280 × 720, 1366 × 768 and 2560 × 1440. Tests covered 1× and 2× GTK scale, DPI overrides and fractional Cairo renders. A clean home with no installed Cairo font resolved all five bundled weights. Tests exercised synthetic monitors with negative origins, different panel edges and reduced work areas. Physical multi-monitor and fractional compositor configurations, Wayland placement, a full logout/login, actual hardware suspend and system-wide installation remain unverified. Focus-out and resume handler tests were simulated. The Deepin GDK binding emitted a nonfatal g_value_set_boxed warning during initialization, including in a minimal GTK probe.

## Performance

Both baseline and release used a temporary settings directory and the same 30-minute interval on the same host. Each sample read Linux process CPU ticks and resident memory after 3 seconds of warmup and again after 60 seconds, with no window open.

| Process | Idle RSS | CPU time | Average CPU, one core |
| --- | ---: | ---: | ---: |
| 0.1.0 background worker | 15,488 KiB | 0.01 s | 0.0167% |
| 0.2.0 background with native tray | 34,472 KiB | 0.00 s recorded | 0.0000% recorded |

The tray adds about 18.5 MiB of resident memory in this comparison. Zero observed CPU ticks means the activity was below the sampling resolution. A separate 60-second repeat using tests/idle.py recorded 34,252 KiB and zero ticks. After ten warmup cycles the final virtual desktop test opened and closed the popup 100 times with 0 KiB net RSS change and 0.659 seconds of process CPU time. This short sample cannot exclude all long-term leaks.

## Build, install or upgrade

From the project directory, rebuild and verify with

```sh
./build.sh
sha256sum -c dist/sakinah_0.2.0_all.deb.sha256
```

The package is 961,676 bytes. Two clean builds had the same SHA-256 digest.

```
08064a15038baf766baad89c485be3c90c0c0256d3af6754cee8da30a91200a5
```

Install or upgrade with the same command

```sh
sudo apt install ./dist/sakinah_0.2.0_all.deb
sakinah
```

APT simulations resolved all dependencies on this Deepin machine. The original 0.1.0 installation was absent by the final check. An isolated copy of the package status database with the original package metadata confirmed one upgrade, zero additions and zero removals. No maintainer scripts touch home directories. Scripts, assets, executable modes, launcher and internal checksums were checked after extraction. The old autostart command still resolves through /usr/bin/sakinah. If the old worker holds the lock, sign out and back in once. See [build and test instructions](../README.txt) and the [Arabic guide](../README.ar).

## Files

| Area | Files |
| --- | --- |
| Updated | sakinah.py, verify.py, README.ar, README.txt |
| New desktop and UI code | desktop.py, tray.py, settings.py, popup.py, artwork.py, visuals.py |
| Offline data and styles | assets/athkar.json, assets/style.css, ummalqura.py, assets/HijriDate-LICENSE |
| Artwork | assets/images/prayer_card_background.png and assets/icons/{sakinah,tray,location,fajr,sunrise,dhuhr,asr,maghrib,isha,settings,pause,resume,power}.svg |
| Font | assets/fonts/Cairo-{Regular,Medium,SemiBold,Bold,ExtraBold}.ttf and assets/fonts/OFL.txt |
| Tests | tests/test_core.py, tests/gui.py, tests/session.py, tests/idle.py |
| Packaging | build.sh, packaging/control, packaging/sakinah.desktop, dist/sakinah_0.2.0_all.deb and its SHA-256 file |
| Documentation | docs/SOURCES.md, docs/RELEASE-0.2.0.md, docs/verification.log and docs/screenshots/ |

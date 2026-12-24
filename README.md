<p align="center"><img src="assets/icons/sakinah.svg" width="84" alt="Sakinah crescent"></p>
<h1 align="center">Sakinah — سكينة</h1>
<p align="center">Worldwide prayer times and quiet Athkar reminders in your Linux system tray.</p>
<p align="center"><strong><a href="README.ar.md" dir="rtl" lang="ar">اقرأ الدليل الكامل بالعربية</a></strong> · <a href="#installation">Install</a> · <a href="CHANGELOG.md">Changelog</a> · <a href="PRIVACY.md">Privacy</a></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--only-006849" alt="GNU GPL version 3 only"></a>
  <img src="https://img.shields.io/badge/platform-Linux-263d37" alt="Linux">
  <img src="https://img.shields.io/badge/Python-3.9%2B-31618c" alt="Python 3.9 or later">
  <img src="https://img.shields.io/badge/GTK-3-28775d" alt="GTK 3">
  <img src="https://img.shields.io/badge/tested%20on-Deepin%2025-1669ae" alt="Tested on Deepin 25">
</p>

**[Download Sakinah 0.4.0 for Debian and Deepin](dist/sakinah_0.4.0_all.deb?raw=true)** · [SHA-256](dist/SHA256SUMS.txt) · [What's new](docs/releases/v0.4.0.md)

Click the crescent to check today's prayers, sunrise and the time left until the next prayer. After Isha the countdown switches to tomorrow's Fajr. Click the city to change locations. Sakinah has an **Arabic, right-to-left interface** and works offline with a manually selected city.

## Screenshots

| Today's prayers in Riyadh | System tray |
| --- | --- |
| ![Light theme with the upcoming prayer and local timetable](docs/screenshots/01-prayer-times.png) | <img src="docs/screenshots/world-popup.png" width="225" alt="Tray popup with Riyadh prayer times and the next prayer highlighted"> |
| **Dark theme** | **Location and travel** |
| ![Dark appearance with the gold countdown](docs/screenshots/05-dark-mode.png) | ![Location source, time zone and refresh options](docs/screenshots/02-location-settings.png) |
| **Calculation settings** | **Athkar and quiet hours** |
| ![Calculation profile, Asr and adjustment preview](docs/screenshots/03-prayer-calculations.png) | ![Reminder categories and quiet hours](docs/screenshots/04-athkar-settings.png) |

## Features

- **Prayer times and reminders.** See five prayers and sunrise, Gregorian and Hijri dates, and a live countdown. Silent desktop alerts cover the five prayers. Sunrise is for display.
- **Worldwide location.** Search 70,272 places across 245 country codes in English, or in Arabic where available. Enter coordinates for smaller places. Offline time-zone boundaries and system tzdata handle daylight saving, fractional offsets and travel without changing the computer's clock.
- **Calculation methods.** Choose a country recommendation or a fixed profile. The 12 choices include a custom method, with settings for Fajr, Isha, Asr and high latitudes. Preview changes before saving.
- **Athkar and Istighfar.** Choose from 59 texts in nine categories. Set intervals from 1 to 720 minutes. Rotate in order or shuffle without repeating a text within a cycle. Quiet hours and 15-, 30- or 60-minute pauses apply to Athkar.
- **Tray and appearance.** Use the crescent, right-click menu, optional login startup, Cairo typeface, light, dark or system appearance and 12- or 24-hour time.
- **Performance.** Sakinah caches calculations, queries indexed databases on demand and updates the visible countdown once a second. Background mode uses timers for the next reminder or minute boundary. See [testing and measurements](docs/verification-0.4.0.md).

### Adhan and audio

Prayer reminders are **silent text notifications**. This build has no audible Adhan player, recordings, muezzin manager, audio import or imported-audio directory. See the [audio inventory](AUDIO-LICENSES.md).

## Installation

Tested on **Deepin 25 x86-64** with an isolated package root and GTK display. Debian, Ubuntu and Linux Mint are expected to work on releases with the [required packages](packaging/control). Those distributions have not been tested separately. This page provides a direct DEB download. Store publication is pending.

1. Download the [DEB](dist/sakinah_0.4.0_all.deb?raw=true) and [SHA256SUMS.txt](dist/SHA256SUMS.txt?raw=true) into the same directory.
2. If upgrading, first select **خروج** in the running tray menu. Existing settings carry over.
3. Open a terminal in the download directory. Check for an `OK` result before installing.

```bash
sha256sum -c SHA256SUMS.txt
sudo apt install ./sakinah_0.4.0_all.deb
sakinah
```

At first launch choose **الموقع الجغرافي** → **تغيير الموقع يدويًا**, search for a city and select **معاينة الموقع**. Review **إعدادات الصلاة** and press **حفظ وتطبيق**. Close the window to keep the tray running. Enable **التشغيل عند تسجيل الدخول** in **عام** for login startup. In the same tab, **حول سكينة** opens the offline license and privacy information.

**Removal.** Disable login startup, save and exit. Run `sudo apt remove sakinah`. To remove personal preferences too, use your file manager to delete only the Sakinah files listed below. [Installation and updates](docs/installation.md) and [troubleshooting](docs/troubleshooting.md) cover missing dependencies, launch problems and tray support.

## Configuration and command line

The configuration root is `$XDG_CONFIG_HOME` or `~/.config`. All persistent application data stays under this root.

| Relative path | Contents |
| --- | --- |
| `sakinah/settings.json` | Preferences and the last approved location |
| `sakinah/state.json` | Reminder progress, alerts and pauses |
| `sakinah/running.lock` | Single-instance lock |
| `autostart/sakinah.desktop` | Optional login entry |

| Command | Action |
| --- | --- |
| `sakinah` | Open settings |
| `sakinah --times` | Print today's times for the selected city |
| `sakinah --popup` | Toggle the tray popup |
| `sakinah --background` | Start background reminders |
| `sakinah --test` | Send a sample Athkar notification |
| `sakinah --version` / `sakinah --help` | Show version or usage |

## Privacy and offline use

Manual selection, time-zone lookup, prayer calculations and reminders work without an account or network. Sakinah stores the last approved location locally and keeps no movement log. Both automatic location and IP lookup start off.

- The desktop portal or GeoClue manages native location requests. System providers may use network services. Optional updates can follow startup, resume, network changes or a configured interval.
- The optional foreground IP lookup connects to `ipwho.is`, exposing the public IP address and the app version. The app sends no device coordinates. A VPN or proxy can move the estimate to a different country. Review and save the suggestion before it affects alerts.
- Disable both switches under **الموقع الجغرافي** and save. Under **الإعدادات المتقدمة للموقع**, choose **مسح الموقع المحفوظ** to forget the location. Athkar continue. External links open only when clicked.

Read the [privacy policy](PRIVACY.md) and [location guide](docs/location-services.md).

## Prayer calculation accuracy

Astronomical estimates can differ from local timetables due to methods, terrain, regional margins and Ramadan announcements. Choose majority or Hanafi Asr, and adjust each prayer by up to 30 minutes in either direction. Review these offsets after travelling. A **≈** marker identifies special estimates, including high-latitude twilight limits and a substitute latitude for polar conditions. Check your local authority's timetable. See [methods and independent comparisons](docs/prayer-calculations.md).

## Build from source

Use system Python 3.9 or later. On Debian-based systems, install the development and runtime tools, then run as your regular desktop user.

```bash
sudo apt install git python3 python3-gi python3-cairo python3-gi-cairo \
  gir1.2-gtk-3.0 gir1.2-gdkpixbuf-2.0 gir1.2-pango-1.0 \
  librsvg2-common libfontconfig1 libsqlite3-0 tzdata ca-certificates \
  dpkg desktop-file-utils appstream lintian
git clone https://github.com/ttigero/Sakinah-Prayer-Times-Adhan.git
cd Sakinah-Prayer-Times-Adhan
/usr/bin/python3 sakinah.py
```

After exiting the app, run the tests, build and validate the package.

```bash
/usr/bin/python3 verify.py
/usr/bin/python3 -m unittest discover -s tests -v
./build.sh
sha256sum -c dist/sakinah_0.4.0_all.deb.sha256
lintian dist/sakinah_0.4.0_all.deb
```

The repository includes the geographic data and fonts. See [development](docs/development.md), [packaging](docs/packaging.md) and [Deepin submission](docs/deepin-publication.md).

## Known limitations

Native location requires a working OS provider. Border matches and nearby city names are approximate. The panel controls tray visibility, notification history and placement, particularly under Wayland. If the icon is hidden, launch Sakinah again or use `sakinah --popup`. The app cannot wake a sleeping computer to deliver an alert.

## Contributing and reporting bugs

See [CONTRIBUTING.md](CONTRIBUTING.md). [Report a bug](https://github.com/ttigero/Sakinah-Prayer-Times-Adhan/issues) with the app version, desktop and reproduction steps. For timing issues include a public city, date, method and comparison source. Keep precise coordinates and configuration files private.

**Security reporting.** Send sensitive findings privately following [SECURITY.md](SECURITY.md).

**Changelog.** See [version history](CHANGELOG.md) and the [0.4.0 verification report](docs/verification-0.4.0.md).

## Maintainer, credits and acknowledgments

Maintained by **Hamza Obiedat** · [hamza.obiedat@gmail.com](mailto:hamza.obiedat@gmail.com). Thanks to the Cairo Project, HijriDate, GeoNames, Unicode CLDR, OpenStreetMap contributors, timezone-boundary-builder, GNOME and the Deepin community. See the [text and artwork credits](docs/SOURCES.md).

## License

Copyright (C) 2026 Hamza Obiedat.

Sakinah's original application source code is licensed under the GNU General Public License version 3 only (GPL-3.0-only). See [LICENSE](LICENSE). Third-party code, fonts and databases retain their respective licenses. Read [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [AUDIO-LICENSES.md](AUDIO-LICENSES.md).

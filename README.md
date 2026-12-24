<p align="center">
  <img src="assets/icons/sakinah.svg" width="80" alt="">
</p>

<h1 align="center">Sakinah · سكينة</h1>

<p align="center">
  Offline prayer times and Athkar reminders for the Linux desktop.
  <br>
  <span dir="rtl" lang="ar">مواقيت الصلاة والتذكير بالأذكار على سطح مكتب لينكس، حتى دون إنترنت.</span>
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="README.ar" lang="ar" dir="rtl">دليل الاستخدام بالعربية</a> ·
  <a href="#privacy">Privacy</a> ·
  <a href="#contributing">Contributing</a>
</p>

<p align="center">
  <img src="docs/screenshots/world-popup.png" width="300" alt="Light tray popup showing prayer times in Riyadh and a countdown to Asr">
  <img src="docs/screenshots/popup-dark.png" width="300" alt="Dark tray popup showing prayer times in Amman and a countdown to Asr">
</p>

Click the crescent in your system tray to see today's prayers, sunrise, and the time left until the next prayer. After Isha, the countdown switches to tomorrow's Fajr. Sakinah uses silent desktop notifications for prayers and Athkar.

The interface is in Arabic, with a right-to-left layout, the Cairo typeface, light and dark themes, and a choice of 12- or 24-hour time. Sakinah is built with Python and GTK 3 and tested on Deepin 25.

## Install

**[Download Sakinah 0.3.0 for Debian and Deepin](https://github.com/ttigero/Sakinah-Prayer-Times-Adhan/raw/refs/tags/v0.3.0/dist/sakinah_0.3.0_all.deb)** · [Release notes / ملاحظات الإصدار](releases/v0.3.0.md) · [SHA-256 checksums](dist/SHA256SUMS)

If you're upgrading, choose **خروج** in the tray menu first. Your saved preferences carry over.

Open a terminal in the folder containing the downloaded file and run

```bash
sudo apt install ./sakinah_0.3.0_all.deb
sakinah
```

You can also [run from source](#run-from-source). See the [verification report](docs/RELEASE-0.3.0.md) for test results and known limitations.

## First launch

1. Open **الموقع الجغرافي** and choose **تغيير الموقع يدويًا**. Search for a city in Arabic or English, or enter your coordinates. Check the time zone and select **معاينة الموقع**.
2. Open **إعدادات الصلاة** to preview today's times. Keep the suggested calculation method or choose one used by your local community.
3. Select **حفظ وتطبيق**. Close the window to keep reminders running in the tray. To start at login, enable **التشغيل عند تسجيل الدخول** under **عام** and save.

Click the city in the popup to change locations. If your desktop hides the tray icon, run `sakinah --popup` or launch Sakinah again to open settings.

## Features

- **Worldwide prayer times.** Search more than 70,000 places offline. Times follow the selected city's time zone and daylight saving rules. Your computer's time zone stays unchanged.
- **Prayer calculations.** Choose from 12 profiles including a custom method, select the majority or Hanafi Asr calculation, and adjust each prayer by up to 30 minutes.
- **Athkar and Istighfar.** Choose from 59 reminders across nine categories. Set an interval, rotate them in order or at random, schedule quiet hours, or pause Athkar while prayer alerts continue.
- **Travel.** Optionally refresh your location at startup, after waking from sleep, on network changes, or at a chosen interval. You can keep a preferred calculation method across countries.

Prayer times are astronomical estimates and may differ from local timetables. **≈** marks times calculated with a special estimation rule, such as a high-latitude adjustment. See the [calculation methods and assumptions](docs/WORLD.md#prayer-calculations).

<details>
<summary>View location, prayer, and Athkar settings</summary>

| Location | Prayer calculations |
| --- | --- |
| ![Location settings in Arabic](docs/screenshots/location.png) | ![Prayer calculation method and live preview](docs/screenshots/calculation.png) |
| **Custom method in dark mode** | **Athkar reminders** |
| ![Custom Fajr angle and Isha interval](docs/screenshots/custom-dark.png) | ![Athkar categories and reminder options](docs/screenshots/athkar.png) |

</details>

## Privacy

**Automatic location and IP lookup are both off by default.** Manual setup, prayer calculations, and reminders work offline without an account.

- **System location** uses the XDG Desktop Portal or GeoClue2. Your desktop controls permission and the availability of GPS or Wi-Fi positioning.
- **Approximate IP location** requires separate opt-in and a foreground request. The service `ipwho.is` sees your public IP address. A VPN or proxy can place you in the wrong country. Review and save the suggestion before it affects reminders.
- **Local storage** keeps the last approved location in `~/.config/sakinah/settings.json`, or under `$XDG_CONFIG_HOME/sakinah/` if configured. To erase it, open **الإعدادات المتقدمة للموقع** and select **مسح الموقع المحفوظ**.

## Command line

| Command | Action |
| --- | --- |
| `sakinah` | Open settings |
| `sakinah --times` | Print today's times for the saved location |
| `sakinah --popup` | Show or hide the tray popup |
| `sakinah --background` | Start reminders in the background |
| `sakinah --test` | Send a test Athkar notification |
| `sakinah --version` | Print the installed version |

## Run from source

Use the system Python 3.9 or later with GTK 3 and PyGObject. On Debian-based systems, install the dependencies and clone the repository.

```bash
sudo apt install git python3 python3-gi python3-cairo python3-gi-cairo \
  gir1.2-gtk-3.0 gir1.2-gdkpixbuf-2.0 gir1.2-pango-1.0 \
  librsvg2-common libfontconfig1 libsqlite3-0 tzdata ca-certificates

git clone https://github.com/ttigero/Sakinah-Prayer-Times-Adhan.git
cd Sakinah-Prayer-Times-Adhan
/usr/bin/python3 sakinah.py
```

The repository includes the fonts and geographic databases. Run the app as your regular desktop user. The tray and notifications use your desktop's D-Bus session.

### Test and build

Run the regression and unit tests from the repository root.

```bash
/usr/bin/python3 verify.py
/usr/bin/python3 -m unittest discover -s tests -v
```

To build the Debian package and its SHA-256 checksum in `dist/`, run

```bash
sudo apt install dpkg desktop-file-utils
./build.sh
```

The [developer guide](README.txt) covers isolated GTK and D-Bus tests. The [geographic data guide](docs/WORLD.md#geographic-data-attribution-and-rebuilding) explains how to rebuild the offline databases.

### Publishing a release

Run `./release.sh` to verify the package and source archive against the existing version tag and `dist/SHA256SUMS` offline. Pushing versioned notes under `releases/` to `main` starts the [release workflow](.github/workflows/release.yml). It publishes the current version with both files and the checksums, leaving existing releases untouched.

If Actions is unavailable, a maintainer can run `./release.sh --publish` with an authenticated GitHub CLI. To [publish v0.3.0 in the browser](https://github.com/ttigero/Sakinah-Prayer-Times-Adhan/releases/new?tag=v0.3.0&title=Sakinah%200.3.0), paste the [release notes](releases/v0.3.0.md) and attach `sakinah_0.3.0_all.deb`, `sakinah-0.3.0-source.tar.gz`, and `SHA256SUMS` from `dist/`.

## Contributing

Bug reports, Arabic wording improvements, and pull requests are welcome. Please include your Sakinah version, Linux distribution, desktop environment, and steps to reproduce the issue.

For a prayer-time discrepancy, include a public city name, date, time zone, calculation method, Asr setting, and any adjustments. Share the expected time and its source. **Keep precise coordinates and personal configuration files out of public reports.**

For code changes, add a regression test where practical. For interface changes, include a screenshot with sample data and check both themes in Arabic.

## License and credits

The repository currently has no project-wide license for Sakinah's own code. The bundled resources have separate terms.

- [Cairo](assets/fonts/OFL.txt) and [HijriDate](assets/HijriDate-LICENSE) provide the typeface and Umm al-Qura calendar data.
- [GeoNames](assets/geo/CC-BY-4.0.txt), [Unicode CLDR](assets/geo/Unicode.txt), and [timezone-boundary-builder with OpenStreetMap data](assets/geo/ODbL.txt) support offline location search and time zones.

See [sources and artwork credits](docs/SOURCES.md) and [geographic data attribution](docs/WORLD.md#geographic-data-attribution-and-rebuilding) for details.

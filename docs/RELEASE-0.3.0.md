# Sakinah 0.3.0 · Worldwide prayer times

Built and checked on Deepin 25 on 24 December 2026. The installed application remained at 0.2.0. No system installation, change of device time zone or real location request was performed. All application tests used temporary profiles.

## Install or upgrade

Use **خروج** in the running Sakinah tray before upgrading so the 0.2.0 process releases the tray and its instance lock. From a terminal in the project run

```sh
cd '/media/HamzaObiedat/Drive D/projects/flutter_app/Sakinah'
sha256sum -c dist/sakinah_0.3.0_all.deb.sha256
sudo apt install ./dist/sakinah_0.3.0_all.deb
sakinah
```

The generated file is `/media/HamzaObiedat/Drive D/projects/flutter_app/Sakinah/dist/sakinah_0.3.0_all.deb`. SHA-256 is `2c2baeb49b2d3c75e4e830ed57bc536e9ac029880636f32bfe0be5f6fae10112`.

APT simulated one upgrade from 0.2.0 with zero installations and zero removals on this host. The package ships the Python modules, Cairo fonts, icons, original mosque background, Athkar, calendar, geographic databases and license texts. SQLite and trusted TLS certificates are declared dependencies. The portal and GeoClue are suggested. The package has no maintainer script touching home directories. The old city, prayer adjustments, reminder options, appearance, autostart and notification progress survive migration. The first save writes the structured location. Configuration and notification state use separate atomic writes.

## Getting started

Click the city in the tray or open **الموقع الجغرافي**. First-time users choose their location with no preset country. Search offline in Arabic or English, filter by country or enter coordinates and a time zone. Another option is **تحديد موقعي الآن** to request the desktop's position. Check **إعدادات الصلاة** for a live six-time preview before pressing **حفظ وتطبيق**. A manually chosen calculation method stays selected when the city changes.

- **Native location** uses the XDG Location portal first and GeoClue2 over D-Bus when the portal interface is absent. The OS can provide GPS and Wi-Fi positioning. Background detection is off by default. It supports startup, resume, debounced network changes and a configurable periodic refresh. It respects denied requests and supports cancellation.
- **Travel** uses a validated native fix with locally resolved city and time zone. It retains measured coordinates, updates the calculation, countdown and tray, and sends a city-change notification. Weak or ambiguous estimates need user review. The scheduler discards obsolete events and preserves Athkar timing and rotation.
- **Approximate IP fallback** requires a separate opt-in and foreground action. The optional provider is [IPWhois](https://ipwhois.io/documentation). The service sees the public IP. VPN, proxy and corporate exits may return a different city or country. Results need review and saving. Automatic travel triggers never start an IP lookup.
- **Offline operation** uses the last approved location by default, system tzdata and local calculations. Users can disable reuse on automatic failure or erase the location through the advanced section. Athkar continue without a city. No account is needed.
- **Calculation** supports Muslim World League, Umm al-Qura, Egyptian, Karachi, ISNA, Dubai, Kuwait, Qatar, Singapore, Turkey Diyanet approximation, legacy Jordan and custom. It supports both Asr shadow lengths, five independent minute offsets, custom angles or Isha interval, Ramadan in the Umm al-Qura profile, and automatic, middle, seventh or angle twilight limits. Polar days and nights use a nearest usable latitude estimate. The ≈ marker flags special estimates. Invalid schedules show an explanation and suppress prayer delivery.

[Technical notes, provider terms, calculation tables, data sources and licenses](WORLD.md) cover the choices in detail. The runtime changes are in `places.py`, `providers.py`, `travel.py`, `prayers.py`, `sakinah.py`, `desktop.py`, `location_ui.py`, `settings.py`, `popup.py` and `assets/style.css`. Maintainer scripts and test fixtures live in `tools/` and `tests/`. See [the Arabic guide](../README.ar) and [build and test instructions](../README.txt).

## Size and performance

| Measurement | 0.2.0 | 0.3.0 |
| --- | ---: | ---: |
| Debian file | 961,676 bytes | 14,433,212 bytes |
| Installed size from package metadata | 1,896 KiB | 24,104 KiB |
| Tray with prayers and Athkar, resident memory | 34,276 KiB | 35,532 KiB |
| Tray with Athkar only, resident memory | 34,008 KiB | 35,568 KiB |
| X11 fallback without a tray watcher, Athkar only | 102,716 KiB | 103,968 KiB |
| Idle CPU ticks in each 60-second run | 0 | 0 |

The indexed GeoNames database is 11,587,584 bytes and the zone polygons are 10,997,760 bytes, together 21.54 MiB. They are opened read-only on demand. Search pages contain 30 entries. Geographic lookups and astronomical calculations are independent of visible countdown ticks.

These measurements used isolated Xvfb sessions, an Amman migration fixture and a private StatusNotifier watcher except for the fallback row. Each sample followed three seconds of warmup and ran for 60 seconds with automatic location disabled and a 30-minute Athkar interval. The prayers-enabled row repeated the same harness with prayer reminders enabled. RSS was stable in each sample. Linux process CPU accounting had 10 ms granularity. Zero recorded ticks does not guarantee zero work or predict active GPS or GTK costs. The final 100-cycle popup reuse test showed 0 KiB RSS growth and 0.727 seconds of process CPU time.

## Verification

The [verification log](verification-0.3.0.log) records 52 distinct automated tests and an additional run of the tray integration test from the extracted package.

| Suite | Passed | Coverage |
| --- | ---: | --- |
| Original verification | 10 | Jordan seasons, sample dates, adjustment, worker and reminders |
| Core and worldwide unit tests | 28 | Migration, defaults, offline CLI, prayer methods, Ramadan, DST folds, date line, half and quarter hours, midnight, notification deduplication, bilingual search, borders, travel and error paths |
| Simulated native services on a private D-Bus | 5 | Portal success, denial, cancellation, timeout, GeoClue fallback, cleanup and absent services |
| GTK on Xvfb | 8 | Real widgets, Cairo drawing, scales, settings, preview, approval and rejection, time-zone override, clearing, long names, automatic toggle and travel |
| Tray session | 1 | Single instance, SNI, menu, popup, notification capture, restart of the watcher and settings preservation |

The package checksum, internal file hashes, desktop-file validation, extracted module and resource comparisons, offline Tokyo lookup and SQLite integrity checks passed. All bundled time-zone IDs were present in Deepin tzdata 2026b. Complete-year sweeps checked 52,560 ordered events for the 24 required cities in 2026. Extra northern and southern polar sweeps checked consecutive dates and the shared midpoint between Isha and Fajr. Across 15 original Jordan cities and 731 days, 120,615 event comparisons with 0.2.0 matched exactly, including sunrise, unadjusted prayers and a mixed positive and negative offset profile.

### Independent comparison

[Full comparison CSV](reference.csv) contains five 2026 dates per city, 24 February, 20 March, 21 June, 22 September and 21 December. The fixtures cover Amman, Irbid, Riyadh, Makkah, Dubai, Kuwait City, Doha, Cairo, Istanbul, Karachi, Kuala Lumpur, Jakarta, London, Berlin, Paris, New York, Los Angeles, Toronto, Tokyo, Sydney, Cape Town, Tromsø, Kathmandu and Auckland.

We reran [the reference harness](../tools/reference.py) with adhanpy 1.0.5 and Astral 3.2 using the same GeoNames centers, zones, angles, standard Asr, method offsets and corresponding high-latitude policy. The regenerated CSV matched the checked-in results. This compares astronomical implementations. For validation against local official timetables, consult the appropriate authority.

| Absolute difference | Events |
| --- | ---: |
| Exact minute | 630 |
| 1 minute | 86 |
| 2 minutes | 3 |
| 4 minutes | 1 |

716 of 720 events agreed to within a minute. Minute rounding, Singapore upward rounding and which night bounds dawn account for small differences. All four larger deviations involved Asr. Sakinah was two minutes earlier in London on 24 February and in Tromsø on 20 March, four minutes earlier in Tromsø on 24 February and two minutes later there on 22 September.

The Asr shadow equation is sensitive to changing declination when the sun is low. Adhanpy uses a day-based declination for the target altitude. Sakinah iterates at the event. For the largest difference, Astral gave a noon-shadow target near 9.232°, about 9.250° at Sakinah's unrounded estimate and 9.114° at the rounded reference time. A separate winter discrepancy exposed a parallel where refraction allowed apparent sunrise while the solar center remained below the horizon at noon. Both the engine and reference harness now require a usable shadow. The independent winter check uses Astral's geometric noon elevation. The December Tromsø comparison uses 66.1489° north for both estimates.

### Screenshots

These are GTK renders from a private Xvfb display. Riyadh, Amman and the advanced permission example use test fixtures. The advanced view illustrates a simulated portal fix. Under identical rendering conditions the original and updated Amman popup captures were byte-identical for light, dark, 125%, 150% and 200% fixtures.

| Location | Manual selection |
| --- | --- |
| ![Location settings](screenshots/location.png) | ![Bilingual search and coordinates](screenshots/manual.png) |
| ![Advanced location settings](screenshots/advanced-dark.png) | ![Riyadh tray popup](screenshots/world-popup.png) |
| ![Calculation and six-event preview](screenshots/calculation.png) | ![Dark custom calculation](screenshots/custom-dark.png) |

## Limits of verification

A read-only probe on this Deepin 25 desktop found the XDG Location interface and GeoClue2, with xdg-desktop-portal 1.22.1 and GeoClue 2.7.2 installed. Their presence cannot establish a working GPS or Wi-Fi fix. The physical permission dialog, real GPS, Wi-Fi service, live IP endpoint, actual travel, suspend and active WireGuard routing remain unverified. No active WireGuard interface was present. Tests simulated a VPN exit in another country, unavailable services, weak GPS, stale fixes, denied access, network errors, HTTP 429 and review of an incorrect IP suggestion. The published provider offering and terms were checked. Xvfb used a simulated tray host and notification service. Live panel placement and compositor behavior can vary.

Local lookup can label a nearby town or suburb. Small places or disputed borders can require manual coordinates and zone override. Keep system tzdata updated. Published religious schedules can differ from astronomical estimates, especially near the poles. Large user offsets or a fixed interval that overlaps another prayer can make an ordered schedule impossible. Review the Arabic warning and adjust the method or offsets.

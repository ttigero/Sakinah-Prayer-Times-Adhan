# Worldwide prayer times in Sakinah 0.3.0

## Locations and privacy

A new profile starts without a location. The Arabic location page supports offline prefix search, country filters, 30 results per page, custom coordinates and an editable IANA zone. The application reads the old Jordan city key on migration. It keeps that key in sync for compatibility, preserves unknown preferences and writes a single approved location to the user's settings file by atomic replacement with mode 0600. The reminder state contains delivery progress, with no list of visited locations. The advanced clear action removes the saved location, disables detection, cancels pending work and clears cached results. No analytics, accounts, Wi-Fi identifiers or coordinate logging are used.

The [XDG Location portal](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.Location.html) handles a one-shot session on the session bus. Where the interface is absent, Sakinah can use the [GeoClue manager](https://www.freedesktop.org/software/geoclue/docs/gdbus-org.freedesktop.GeoClue2.Manager.html) and [GeoClue client](https://www.freedesktop.org/software/geoclue/docs/gdbus-org.freedesktop.GeoClue2.Client.html) on the system bus with desktop ID `sakinah`. Denial stops fallback and automatic retries until a successful, explicitly requested fix is saved. System policy may grant or reject access without showing a dialog. GPS and Wi-Fi availability, external traffic by OS providers and their policies depend on the system. The capabilities display reflects interface availability. The permission field describes the last observed request.

Native requests use a worker, private GLib context, cancellation and a 28-second deadline. Automatic updates are opt-in. Triggers include enabling the setting, optional startup, resume, optional network changes after 45 seconds of quiet, and a configurable interval of 6, 12, 24, 48 or 72 hours or off. Default interval is 24 hours. Background attempts are throttled for five minutes. The app stops the location session after each request. Headless mode uses the saved location.

The local resolver retains the fix coordinates. It looks for nearby GeoNames places and favors a principal city within 5 km of the nearest match when its zone agrees. This is approximate, especially for suburbs and borders. It checks nearby countries and samples the accuracy radius against zone polygons. A missing accuracy, accuracy worse than 5 km, a city over 25 km away, or a suspicious border match requires review. Fixes over 15 minutes old, over a minute in the future, or reporting more than 100 km of uncertainty are rejected. A service without a usable timestamp is dated on receipt. Missing or ambiguous zone polygons require manual selection.

The optional [IPWhois HTTPS endpoint](https://ipwhois.io/documentation) is off by default. Only an explicit foreground request with the separate switch enabled can use it, directly or after native unavailability, timeout or unusable results. The connection exposes its public exit IP, including a possible VPN, proxy or corporate exit. No device coordinates are submitted. Only success and two coordinates are requested. Review, preview and Save are required. A successful suggestion can be reused in process for 30 minutes. Disabling the option, declining a proposal or clearing the location drops that cache. The connection timeout is six seconds and the UI deadline is 12 seconds. HTTP 429 suppresses requests for 24 hours. The provider can be replaced via the locate/cancellation interface in `providers.py`.

The provider's [pricing](https://ipwhois.io/pricing), [terms](https://ipwhois.io/terms) and documentation were checked on 2026-12-24. They list a no-key free endpoint with 1,000 requests per day per client IP, personal or internal business use under the terms, fair-use restrictions and no free uptime guarantee. No resale or shared proxy service is supplied. Provider terms and availability can change. The live endpoint was not queried from the test machine. The app's calculation engine, reverse lookup and manual search work offline.

## Prayer calculations

These are estimates. Check the local authority's timetable. Terrain, elevation, local conventions, sighting decisions and adjustments can change actual times. Automatic choices are configurable software defaults. The method stays fixed across travel if selected manually.

Sakinah retains its compact Python solar calculation to preserve 0.2 schedules. We reviewed [PrayTimes](https://praytimes.org/calculation), [Adhan](https://github.com/batoulapps/adhan-js/blob/develop/METHODS.md), [adhanpy](https://pypi.org/project/adhanpy/1.0.5/) and [Astral](https://astral.readthedocs.io/). Adhan's published methods are a parameter reference. The last two libraries provide independent checks with no runtime dependencies. Algorithms follow the [US Naval Observatory's approximate solar coordinates](https://aa.usno.navy.mil/faq/sun_approx) and the PrayTimes hour-angle equations.

1. Find the solar transit whose zoneinfo date matches the requested civil date. Re-evaluate solar declination and the equation of time three times at each event estimate. UTC noon in minutes is 720 minus four times east longitude in degrees minus the equation of time in minutes.
2. At latitude φ, declination δ and solar altitude h, solve cos H = (sin h − sin φ sin δ) / (cos φ cos δ). Add or subtract four minutes for each degree of hour angle H. Sunrise and sunset use −0.833°. Asr uses arctan(1 / (factor + tan |φ − δ|)), with factor 1 for the majority or 2 for Hanafi.
3. Apply twilight limits or the fixed interval. Round in absolute minutes, then apply the profile and user offsets. Five independent prayer adjustments are limited to ±30 minutes. Convert each UTC instant through the selected IANA zone with system tzdata. Elapsed time uses absolute timestamps through DST gaps and folds. The scheduler checks neighboring solar dates for cross-midnight events and rejects overlapping schedules.
4. The next prayer, tray, CLI, settings and reminders use the same cached results. Prayer delivery is keyed by prayer and nominal day, with a one-hour guard for nearby repeated events and a cutoff at the location change. Sunrise is display-only.

### Calculation profiles

Angles are degrees below the horizon. Minute adjustments follow the [versioned Adhan parameters](https://cdn.jsdelivr.net/npm/adhan@4.4.6/lib/esm/CalculationMethod.js) except for the legacy Jordan profile. The [Adhan methods guide](https://github.com/batoulapps/adhan-js/blob/develop/METHODS.md) describes geographical use, Diyanet limitations and the Ramadan extension. ISNA is one North American convention. Adhan also recommends Moonsighting Committee there. Sakinah offers ISNA as the requested default for the US and Canada.

| Profile | Fajr | Isha | Built-in minute changes | Automatic choice |
| --- | ---: | --- | --- | --- |
| Muslim World League | 18° | 17° | Dhuhr +1 | Remaining countries |
| Umm al-Qura, Makkah | 18.5° | 90 min after sunset, 120 in Ramadan | None | SA |
| Egyptian General Authority of Survey | 19.5° | 17.5° | Dhuhr +1 | EG |
| University of Islamic Sciences, Karachi | 18° | 18° | Dhuhr +1 | PK |
| Islamic Society of North America | 15° | 15° | Dhuhr +1 | US, CA |
| Dubai | 18.2° | 18.2° | Sunrise −3, Dhuhr, Asr and Maghrib +3 | AE |
| Kuwait | 18° | 17.5° | None | KW |
| Qatar | 18° | 90 min after sunset | None | QA |
| Singapore | 20° | 18° | Dhuhr +1, round upward | SG, MY, ID |
| Turkey, Diyanet approximation | 18° | 17° | Sunrise −7, Dhuhr +5, Asr +4, Maghrib +7 | TR |
| Jordan, Sakinah 0.2 | 18° | 18° | Local Maghrib margin only within JO | JO |
| Custom | 1°–30° | 1°–30° or 1–300 min after sunset | None | Manual |

The Umm al-Qura interval uses the Hijri day beginning at sunset, including the first Ramadan evening. The bundled calendar covers 1924-08-01 through 2077-11-16. Outside coverage the standard interval is flagged. User adjustments apply independently after the method calculation.

The original Jordan profile uses a 3-minute Maghrib margin for Aqaba, 6 for Irbid, Ma'an, Ramtha and Mafraq, and 7 elsewhere in Jordan. Only legacy Amman, Zarqa and Russeifa entries keep the original east and west calculation points. Detected locations always use their actual coordinates. GeoNames city centers can differ from the 0.2 list. See the [Jordanian ministry timetable](https://awqaf.gov.jo/ar/Pages/PrayerTime) for comparison.

### Long days and polar estimates

The [Adhan high-latitude recommendation](https://cdn.jsdelivr.net/npm/adhan@4.4.6/lib/esm/HighLatitudeRule.js) uses one seventh above 48° north. Here that threshold is mirrored in the southern hemisphere. Automatic mode uses half the night elsewhere. Explicit options use half, one seventh or angle divided by 60. Dawn is limited using the preceding night and Isha using the following night. At a shared midpoint the earlier prayer uses the minute containing the midpoint and the later prayer the following minute. Fixed intervals keep their specified duration before user adjustments.

For polar days and nights Sakinah uses an [Aqrab al-Balad approach](https://cdn.jsdelivr.net/npm/adhan@4.4.6/lib/esm/PolarCircleResolution.js). It steps 0.5° toward the equator at the same longitude until the adjacent horizon events and a valid afternoon shadow are available with Asr after Dhuhr. All six events on the substitute parallel are marked ≈. For partial twilight estimates only the affected times are marked. A skipped civil date, invalid ordering or conflicting manual offsets suppresses the affected schedule and displays an Arabic explanation. No placeholder midnight alerts are generated.

## Geographic data, attribution and rebuilding

The two derived databases are separate files. They ship in editable SQLite format in the source and the Debian package under `/usr/share/sakinah/assets/geo/`. License texts accompany the files. No network or data preparation is needed to build the Debian package from this source.

* **places.sqlite3** includes modified [GeoNames](https://www.geonames.org/export/) city, alternate name, administrative and country data. © GeoNames contributors, [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/), see `CC-BY-4.0.txt`. The 2026-12-24 snapshot was filtered, localized, rounded to 0.00001°, normalized and indexed. It includes 70,272 cities or administrative seats in 245 country codes, with 14,093 Arabic city labels. Smaller places may require manual coordinates. Country labels use [Unicode CLDR](https://cldr.unicode.org/) via Babel, © 1991–2026 Unicode, Inc., Unicode License v3 in `Unicode.txt`.
* **zones.sqlite3** is a derivative database from [timezone-boundary-builder 2026f](https://github.com/evansiroky/timezone-boundary-builder/releases/tag/2026f), by Evan Siroky and contributors, using data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). This derivative database is distributed under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) in `ODbL.txt`. The complete derivative database is supplied in machine-readable form without additional restrictions. The source includes the transformation script. Includes ocean zones and full zone identifiers, 444 identifiers and 6,867 indexed pieces. Polygons were simplified at 0.00035° tolerance, clipped to 5° tiles, encoded as delta coordinates in millionths of degrees, compressed with zlib and indexed with SQLite R-tree. Boundaries are estimates, especially at coastlines and borders. Time-zone rules come from the operating system's [IANA tzdata](https://www.iana.org/time-zones).

For a data refresh, place `cities5000.zip`, `alternateNamesV2.zip`, `countryInfo.txt` and `admin1CodesASCII.txt` from the [GeoNames dump](https://download.geonames.org/export/dump/) in an input directory. Save [the time zones with oceans GeoJSON](https://github.com/evansiroky/timezone-boundary-builder/releases/download/2026f/timezones-with-oceans.geojson.zip) there as `zones.zip`. In a separate build environment with Babel 2.19.0, NumPy 2.5.5, Shapely 2.2.0 and current tzdata, run the following from the source root. The first command replaces both databases. For the optional independent comparison install adhanpy 1.0.5 and Astral 3.2 in the build environment.

```sh
python3 tools/build_geo.py /path/to/input
python3 tools/reference.py
python3 -m unittest discover -s tests -v
```

SHA-256 values for the input snapshot follow. GeoNames daily downloads may change.

```
b0f4e718ef23d9c3716aaa56480a0be903edadcdfd72074c1780f1c0cb4073cc  cities5000.zip
9bee2d7a2fc8021e0283e167feb71a2f7cfab4da237e5f428d9786a07f93bc90  alternateNamesV2.zip
79f8f59ea01cbb40438bf1856dd6c2ff201f03f8fc72d0530b2646aaf603ef04  countryInfo.txt
f8f097f17c62ce2d751a235be3cae5ca5d099c5794d8eab3afb0385f08f05813  admin1CodesASCII.txt
838b3c9161e09ee944edb64cc4d9e4d2eb3ad0a3ec3d8d6a1520a5f8f6e21ac9  zones.zip
```

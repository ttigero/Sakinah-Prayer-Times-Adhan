# Sakinah · Sources and licenses

تحتفظ الخطوط والتقويم وقواعد البيانات بتراخيصها المستقلة. تتوفر النصوص كاملة في مجلد licenses مع التطبيق. بيانات المدن من GeoNames، وبيانات الحدود من مساهمي OpenStreetMap ومشروع timezone-boundary-builder.

Copyright (C) 2026 Hamza Obiedat. The original Sakinah application code, original documentation and project graphics use [GPL-3.0-only](LICENSE). See the [official license](https://www.gnu.org/licenses/gpl-3.0.txt). Preserve notices, mark modifications and provide the complete corresponding source, build scripts and license with distribution as required by GPLv3. The source for the store build is available from [the project repository](https://github.com/ttigero/Sakinah-Prayer-Times-Adhan). Distributors should keep the matching source archive available alongside the binary at no extra charge.

This inventory covers the application package. Paths to notices are relative to this file. The packaged texts are also available offline in `/usr/share/doc/sakinah/licenses/`. The data files are under `/usr/share/sakinah/assets/geo/`. Each component below keeps its own terms.

## Cairo typeface

Copyright 2009 The Cairo Project Authors. [Cairo](https://github.com/Gue3bara/Cairo) 3.130, generated with gftools 0.9.24. The five unmodified TTF faces are Regular, Medium, SemiBold, Bold and ExtraBold. They render Arabic and Latin text in the GTK interface. These font files are separate from the system Cairo graphics library.

[SIL Open Font License 1.1](https://openfontlicense.org/open-font-license-official-text/) · [full notice](licenses/Cairo/OFL.txt). Retain copyright and license when redistributing. Bundling with software is permitted. Keep derivatives under the OFL, respect any reserved font names and avoid selling the fonts alone.

## HijriDate and Umm al-Qura

Copyright (c) Mohammed Alshehri. [HijriDate 2.5.0](https://pypi.org/project/hijridate/2.5.0/) · [upstream](https://github.com/dralshehri/hijridate) · [MIT](https://spdx.org/licenses/MIT.html) · [complete notice](licenses/HijriDate/MIT.txt). The file `ummalqura.py` includes the table for Hijri dates and Ramadan Isha intervals. Both the module and license match the upstream wheel byte for byte. Its SHA-256 is `f6871bacbb0d3c8eff3cab155fa822877b73517354f9d834ebe6a722a9caf35c`. Keep the MIT copyright and permission notice in copies and substantial portions. The code can accompany the GPL application with its MIT notice preserved. No separate calendar service or downloaded monthly table is used.

## GeoNames city data

© GeoNames contributors · [GeoNames](https://www.geonames.org/export/) · [input files](https://download.geonames.org/export/dump/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [legal text](licenses/GeoNames/CC-BY-4.0.txt).

The 2026-12-24 snapshot of cities5000, alternateNamesV2, admin1CodesASCII and countryInfo provides offline search, city labels and approximate reverse geocoding. Sakinah filters entries, normalizes names, supplies selected spellings, rounds coordinates and indexes the results in `places.sqlite3`. Retain the attribution, source and license links, describe changes and avoid additional restrictions. This notice records the changes for this snapshot.

## Unicode CLDR

© 1991–2026 Unicode, Inc. [CLDR](https://cldr.unicode.org/) territory names were extracted through [Babel 2.19.0](https://pypi.org/project/babel/2.19.0/) for Arabic and English display and normalized indexes in `places.sqlite3`. [Unicode License v3](https://www.unicode.org/license.txt) · [complete notice](licenses/Unicode-CLDR/Unicode.txt). Preserve the notice and permission statement with copies or associated documentation. Babel code is a maintainer tool dependency.

## Geographic time zones

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). [Timezone Boundary Builder](https://github.com/evansiroky/timezone-boundary-builder), Evan Siroky and contributors, [release 2026f](https://github.com/evansiroky/timezone-boundary-builder/releases/tag/2026f), full historical identifiers with oceans. The modified polygons provide offline time-zone selection. Sakinah simplifies and clips polygons, delta-encodes and compresses rings, then adds an R-tree index in `zones.sqlite3`.

The derivative database is available under [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) · [full terms](licenses/OpenStreetMap/ODbL.txt). Retain attribution, the license and notices. Make publicly used derivative databases available under the applicable share-alike terms, in machine-readable form without additional restrictions. Include attribution on public produced works. The [complete database](https://github.com/ttigero/Sakinah-Prayer-Times-Adhan/blob/main/assets/geo/zones.sqlite3) is included in the repository and package. The [transformation script](https://github.com/ttigero/Sakinah-Prayer-Times-Adhan/blob/main/tools/build_geo.py) and [input hashes](docs/WORLD.md#geographic-data-attribution-and-rebuilding) document the transformations. This data license is distinct from the upstream builder's code license.

The two SQLite databases remain distinct data collections. The GPL application queries them through the system SQLite library. Its code license does not change their data licenses. Updated UTC offsets and clock transitions come from the operating system's tzdata.

## Artwork, text and metadata

- Hamza Obiedat confirmed ownership and GPL-3.0-only distribution of the supplied mosque background and all 13 project SVGs, including the Sakinah logo and tray icon. The original [assets](https://github.com/ttigero/Sakinah-Prayer-Times-Adhan/tree/main/assets) are supplied. PNG sizes for the store are direct raster exports of the SVG. The mosque PNG is unchanged. Retain copyright and license and supply corresponding sources.
- The Arabic reminder collection contains traditional prayers and short Quran and Hadith excerpts. [Text references](docs/SOURCES.md) give the sources used for review. Sakinah uses its own selection, arrangement, spelling and punctuation. No ownership is claimed over the underlying traditional texts. No full third-party edition, translation or recording is bundled. See [audio inventory](AUDIO-LICENSES.md).
- The new descriptive AppStream catalog fields are dedicated under [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/). That permission covers the metadata. Linked screenshots depict the application and retain the applicable resource notices.

## Dependencies outside the package

| System component | Purpose |
| --- | --- |
| CPython 3.9+ and its standard library | Runtime, JSON, zoneinfo, HTTPS, SQLite access and calendar arithmetic |
| PyGObject, GTK 3, GObject introspection, GLib and Gio | UI, D-Bus, timers, notifications and network changes |
| Pycairo, GI Cairo bridge, Pango, Fontconfig, GdkPixbuf and librsvg | Text layout, drawing and SVG loading |
| SQLite with R-tree, zlib and tzdata | Indexed place lookup, compressed rings and time-zone rules |
| System CA certificates and TLS | Certificate verification for optional HTTPS lookup |
| Session D-Bus, desktop tray host and Freedesktop notification service | Desktop integration |
| XDG Desktop Portal, GeoClue2 and logind | Optional positioning and resume events |

These system components are provided by the host distribution under their respective licenses. They are not copied into the package. Consult the installed distribution's copyright files and [dependency list](packaging/control). No external audio runtime is required. The optional IP service is described in [PRIVACY.md](PRIVACY.md).

The independent reference harness uses adhanpy and Astral. Database generation uses Babel, NumPy and Shapely. These libraries, the reference Adhan JavaScript implementation, and external recordings are absent from the runtime payload. [Calculation references](docs/WORLD.md) describe the mathematical conventions. The tracked history reviewed before this release contained one author, Hamza Obiedat. The only bundled third-party Python module identified is the unmodified HijriDate table.

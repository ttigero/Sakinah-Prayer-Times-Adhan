# Sakinah resource credits

See [WORLD.md](WORLD.md) and [the third-party notices](../THIRD_PARTY_NOTICES.md) for location data, licenses, calculation parameters and provider documentation.

## Text review

The 59 reminders in `assets/athkar.json` are grouped by topic. They use common Arabic spelling and light punctuation. Some are short excerpts. General prayers and blessings are left unattributed. The app makes no claims about rewards, repetition counts, or hadith grades.

Quranic excerpts were compared with the Arabic text in [Quran JSON 3.1.2](https://cdn.jsdelivr.net/npm/quran-json@3.1.2/dist/quran.json) during development. The passages below are identified by surah and verse, including [Al-Baqarah 2:201](https://quran.com/2/201).

| Group | Passages |
| --- | --- |
| الاستغفار | 28:16, 23:118, 14:41, 23:109, 3:16, 7:23 |
| التسبيح والتحميد | 37:180, 2:32, 1:2, 35:1 |
| التهليل | 21:87 |
| أدعية قصيرة | 2:201, 20:114, 20:25–26, 17:24, 2:127, 2:286, 7:126, 3:8, 18:10, 26:83, 28:24, 25:74, 14:40, 23:97, 21:89, 66:8 |
| أذكار متنوعة | 3:173, 9:129, 18:39, 1:5, 60:4 |

Arabic wording was also checked in [Riyad as-Salihin, Book 15](https://sunnah.com/riyadussalihin/15), including 1415, 1417, 1422, 1425 and 1463. Additional references include [Abu Dawud 1516](https://sunnah.com/abudawud:1516) for the repentance prayer, [Muslim 601](https://sunnah.com/muslim:601) for the extended takbir, [Bukhari 799](https://sunnah.com/bukhari:799) for praise, and [Bukhari 6357](https://sunnah.com/bukhari:6357) for blessings on Muhammad and his family.

## Calendar and art

- `ummalqura.py` is the unchanged calendar data module from [HijriDate 2.5.0](https://pypi.org/project/hijridate/2.5.0/). See `assets/HijriDate-LICENSE` for its MIT license. The Hijri display and Umm al-Qura Ramadan interval use this calendar. Local announcements may differ.
- The five unmodified Cairo faces are from the local Cairo distribution, copyright 2009 The Cairo Project Authors. See `assets/fonts/OFL.txt` for the SIL Open Font License 1.1.
- `assets/images/prayer_card_background.png` is the supplied 2172 × 724 image. The SVG files implement the Sakinah crescent, tray, six prayer symbols, location pin and footer controls.
- The tray implements the [StatusNotifierItem interaction model](https://specifications.freedesktop.org/status-notifier-item/latest-single/) using the interfaces exposed by the Deepin session. Neither bundled references nor fonts need network access.

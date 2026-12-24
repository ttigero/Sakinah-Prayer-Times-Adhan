# Checking prayer times

Open **إعدادات الصلاة**. Start with the country recommendation, choose the Asr rule used locally and compare the preview with a published local timetable. The automatic choice follows the saved country. A manual profile stays fixed during travel.

1. Check the city, IANA time zone and date first. A one-hour error often indicates a zone or clock issue.
2. Compare Fajr and Isha. The selected twilight angles or fixed Isha interval vary by region. Umm al-Qura uses 90 minutes after sunset, extended to 120 on Ramadan evenings according to the bundled calendar.
3. Compare Asr using the majority or Hanafi shadow rule. If a consistent small difference remains, change the relevant prayer by up to 30 minutes in either direction. Offsets persist across trips.
4. Review **≈** estimates explicitly. Long twilight can limit Fajr or Isha. When horizon events are missing the app can calculate at a lower absolute latitude. A conflicting schedule is suppressed.

The [method table](WORLD.md#calculation-profiles), [equations](WORLD.md#prayer-calculations) and [polar rules](WORLD.md#long-days-and-polar-estimates) explain the parameters. The [120 comparison rows](reference.csv) record software comparisons with adhanpy. The largest absolute difference in that sample is four minutes. These checks establish regression references only. Local religious authorities may use other conventions, observation, terrain or margin adjustments.

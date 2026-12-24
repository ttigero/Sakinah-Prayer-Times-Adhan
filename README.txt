Sakinah 0.4.0  |  سكينة
Copyright (C) 2026 Hamza Obiedat
GNU General Public License version 3 only (GPL-3.0-only)
https://github.com/ttigero/Sakinah-Prayer-Times-Adhan

Open the location page الموقع الجغرافي and choose a city offline or request
a system location. Review the time zone and calculation preview in
إعدادات الصلاة and save with حفظ وتطبيق. The interface is Arabic.
Closing settings keeps reminders running. Click the crescent for today's
times. Click the city to edit it. Choose خروج to exit before an upgrade.

Calculations are estimates. Check local timetables. A ≈ marks a special
high-latitude or other estimated time. Prayer alerts and Athkar are silent
desktop notifications. The app does not play or import audio.

Manual selection and reminders work offline. Both location switches start
off. A desktop service manages native permission. An optional, user-requested
lookup reveals the public IP to ipwho.is. Proxies and VPNs can mislead it.
Review and save any suggested IP location. Clear the saved place in the
advanced location section. See PRIVACY.md for settings and retention.
Settings and state are in $XDG_CONFIG_HOME/sakinah or ~/.config/sakinah.
Login startup is optional. Disable it in عام before removing the package.

Desktop commands
    sakinah
    sakinah --times
    sakinah --test
    sakinah --background
    sakinah --popup
    sakinah --version

Install or update from the directory containing the package
    sudo apt install ./sakinah_0.4.0_all.deb
    sakinah

Remove with the system package manager
    sudo apt remove sakinah

From the source tree, with dependencies from packaging/control and
desktop-file-utils installed
    /usr/bin/python3 sakinah.py
    /usr/bin/python3 verify.py
    /usr/bin/python3 -m unittest discover -s tests -v
    ./build.sh
    sha256sum -c dist/sakinah_0.4.0_all.deb.sha256

Read README.ar for Arabic instructions. In the source tree README.md,
README.ar.md and docs/development.md explain building and isolated tests.
LICENSE and THIRD_PARTY_NOTICES.md document the source and the separately
licensed resources. See AUDIO-LICENSES.md for the recording inventory.
The installed documentation is in /usr/share/doc/sakinah. Choose حول سكينة
on the general page for offline license and privacy information.

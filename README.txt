Sakinah 0.3.0  |  سكينة

See README.ar for the Arabic user guide and calculation limitations.
See docs/SOURCES.md for the calendar, text review, artwork and font credits.

See docs/WORLD.md for profiles, privacy, data credits and regeneration.
See docs/RELEASE-0.3.0.md in the source tree for validation and screenshots.

On first launch open الموقع الجغرافي. Choose a city offline in Arabic or
English, enter coordinates or request a one-time OS location. Check the
zone and the six-time preview in إعدادات الصلاة. Save with حفظ وتطبيق.
Existing Jordanian cities migrate automatically with their original schedule.
The location in the popup is clickable. A hover shows city and country.

Both automatic location and IP fallback start off. Native location uses the
desktop portal or GeoClue when the portal interface is unavailable. The OS
controls permission and GPS or Wi-Fi availability. A service can be present
without any working location source. Automatic refresh uses one-shot requests.
The independent approximate Internet option contacts ipwho.is over HTTPS on
a user request and reveals your public IP. VPNs, proxies and corporate networks
can point to a different country. Review and save the result before it takes
effect. The advanced location section lets you erase the saved location.

Prayer times are astronomical estimates in the selected location's time zone.
A ≈ indicates a special estimate. Check your local timetable and review the
five offsets after travelling. Quiet hours also follow the selected city.
Manual selection and reminders work offline with the included geographic data
and system tzdata. Keep tzdata current. No OS time-zone changes are made.

Run from the source directory as a desktop user

    /usr/bin/python3 sakinah.py
    /usr/bin/python3 sakinah.py --times
    /usr/bin/python3 sakinah.py --test
    /usr/bin/python3 sakinah.py --background
    /usr/bin/python3 sakinah.py --popup

Use the system Python with PyGObject, GTK 3, Cairo, Fontconfig, librsvg,
tzdata, the session bus and a Freedesktop notification service. All runtime
package names are listed in packaging/control. No pip installation is needed.
The app registers its bundled Cairo faces within its own process. DDE draws
native menus and notifications with its own theme and fonts.

Build an architecture-independent Debian package with dpkg-deb, the runtime
dependencies and desktop-file-utils

    ./build.sh
    sha256sum -c dist/sakinah_0.3.0_all.deb.sha256
    apt-get --simulate install ./dist/sakinah_0.3.0_all.deb

Exit a running copy using خروج in the tray, then install or upgrade from here

    sudo apt install ./dist/sakinah_0.3.0_all.deb
    sakinah

A 0.1.0 background worker holding the old lock must finish before the tray
can start. Sign out and back in once if it is still running. The package has
no user configuration or maintainer scripts. A prior autostart entry calling
/usr/bin/python3 /usr/bin/sakinah --background continues to work.
For autostart created from a source copy, save the General tab in the installed
app to point it to the installed path.

Configuration and state are stored under $XDG_CONFIG_HOME/sakinah, defaulting
to ~/.config/sakinah. Existing city, five offsets, flags, interval and unknown
keys survive migration. Settings and notification progress are separate.
A missing display still permits --times, --test and the headless --background
worker for saved reminders.

Sakinah exports StatusNotifierItem and DBusMenu on the session bus. On X11
a Gtk.StatusIcon can serve legacy hosts while the watcher is missing. Launch
Sakinah again to reach the existing process, or use sakinah --popup when a
panel has no usable tray. Placement, focus and overflow grouping depend on
the desktop host. Some Wayland compositors ignore explicit positioning.
The optional calendar link opens the browser only on request.

Tests from the source directory

    /usr/bin/python3 verify.py
    /usr/bin/python3 -m unittest discover -s tests -v

For isolated GTK and D-Bus tests also provide xvfb, xauth, xdotool and
dbus-run-session. The graphics suite uses a private temporary profile.
Do not point the session test at a live user's session bus.

    export NO_AT_BRIDGE=1 GIO_USE_VFS=local GSETTINGS_BACKEND=memory GTK_USE_PORTAL=0
    xvfb-run -a -s '-screen 0 1920x1200x24' dbus-run-session -- /usr/bin/python3 tests/gui.py
    SAKINAH_PRIVATE_TEST=1 dbus-run-session -- /usr/bin/python3 tests/native_bus.py
    SAKINAH_PRIVATE_TEST=1 xvfb-run -a dbus-run-session -- /usr/bin/python3 tests/session.py

Set SCREENSHOTS to a directory for PNG captures from tests/gui.py. Set
SAKINAH_BIN to an extracted usr/bin/sakinah for tests/session.py. The
deterministic schedule is confined to the test files.

With no Sakinah instance running on the current bus, the optional Linux
performance check uses a temporary configuration, a 3-second warmup and a
60-second sample. It exits its own tray process afterwards.

    /usr/bin/python3 tests/idle.py

# Development and tests

Use [the clone and system dependency commands](../README.md#build-from-source). Python 3.9+ needs the distribution's GTK 3 introspection bindings. No pip install or data download is required. For isolated desktop checks add `xvfb xauth dbus-daemon xdotool x11-xserver-utils`. For the store icons add `librsvg2-bin`.

Run from the repository root. Use a dedicated display and private D-Bus session for the integration tests. The test services register their own tray, notification and location interfaces.

```bash
(
  set -eu
  profile=$(mktemp -d)
  trap 'rm -rf -- "$profile"' EXIT
  export XDG_CONFIG_HOME="$profile" SAKINAH_PRIVATE_TEST=1
  export GTK_USE_PORTAL=0 NO_AT_BRIDGE=1 GSETTINGS_BACKEND=memory
  export GIO_USE_VFS=local PYTHONDONTWRITEBYTECODE=1
  /usr/bin/python3 verify.py
  /usr/bin/python3 -m unittest discover -s tests -v
  dbus-run-session -- /usr/bin/python3 tests/native_bus.py
  xvfb-run -a -s '-screen 0 1920x1200x24' dbus-run-session -- /usr/bin/python3 tests/gui.py
  xvfb-run -a dbus-run-session -- /usr/bin/python3 tests/session.py
)
```

The GUI suite accepts `SCREENSHOTS` as an optional output directory. For a manual check use `XDG_CONFIG_HOME="$(mktemp -d)" dbus-run-session -- /usr/bin/python3 sakinah.py` on your development desktop. Close the app using **خروج**. The separate configuration directory avoids edits to your live preferences.

## Where to start

- `sakinah.py` handles preferences, scheduling and the CLI. `desktop.py` owns application lifecycle. `tray.py`, `popup.py`, `settings.py`, `location_ui.py`, `visuals.py` and `artwork.py` implement the GTK experience.
- `prayers.py` handles solar calculations. `places.py` queries the local databases. `providers.py` and `travel.py` manage positioning and updates. `ummalqura.py` belongs to HijriDate. Keep its upstream notice.
- [WORLD.md](WORLD.md) documents the data refresh procedure and independent reference tools. Changes to resources require a [license review](../THIRD_PARTY_NOTICES.md).
- Follow [packaging](packaging.md) for the binary, reproducibility check and submission materials.

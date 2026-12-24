# Troubleshooting

| Symptom | What to check |
| --- | --- |
| Package cannot install | Use APT with the local `./` path. Run `dpkg-deb -f ./sakinah_0.4.0_all.deb Depends` and check missing packages with `apt-cache policy`. Refresh package lists if stale. Stop if the distribution cannot satisfy the dependencies. |
| Python cannot import GI or Cairo | Run `/usr/bin/python3` with the distribution packages in the [build guide](../README.md#build-from-source). Check `python3-gi-cairo` as well as `python3-cairo`. |
| Crescent is missing | Check the hidden tray area and StatusNotifierItem support. Run `sakinah` to reopen settings or `sakinah --popup` to toggle today's times. Panel placement depends on the compositor. |
| No prayer times | Use `sakinah --times`. Save a location, check the time zone and reset conflicting manual offsets. See [prayer settings](prayer-calculations.md). |
| Location fails | Check the [system permission](location-services.md), try a manual city and review the saved-place fallback. An IP result may identify a proxy. |
| Reminders missing | Run `sakinah --test` in your desktop session. Check notification permissions, Do Not Disturb, prayer alerts, Athkar pause and quiet hours. Sunrise has no prayer notification. The app sends silent text. |
| Login startup fails | Enable login startup in **عام**, save and check the per-user [autostart entry](../PRIVACY.md#local-files). A new profile opens setup. |
| Fonts or graphics are missing | Check `dpkg -V sakinah` on an installed system, the five Cairo fonts under `/usr/share/sakinah/assets/fonts` and the `librsvg2-common` package. |

If a problem persists, share the version and reproduction steps using [the reporting guide](../CONTRIBUTING.md). Redact private data.

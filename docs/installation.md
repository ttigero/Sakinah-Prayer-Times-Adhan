# Installing Sakinah

The [0.4.0 DEB](../dist/sakinah_0.4.0_all.deb?raw=true) targets Deepin 25. Debian, Ubuntu and Linux Mint users can try the same APT procedure on versions that supply the [runtime packages](../packaging/control). Only Deepin 25 x86-64 was exercised. See the [test scope](verification-0.4.0.md).

1. Save the DEB and [SHA256SUMS.txt](../dist/SHA256SUMS.txt?raw=true) in the same directory. Compare the downloaded file with the checksum in the reviewed Git revision. Stop on any mismatch.
2. When upgrading, exit the old instance via **خروج**. You can back up the configuration directory first. APT upgrades the same package in place.
3. In the download directory run the following commands, checking the result of each step. Review APT's proposed changes before accepting.

```bash
sha256sum -c SHA256SUMS.txt
apt-get --simulate install ./sakinah_0.4.0_all.deb
sudo apt install ./sakinah_0.4.0_all.deb
sakinah --version
sakinah
```

Run the application as your desktop user. Open **الموقع الجغرافي**, select a [location](location-services.md), check the [calculation method](prayer-calculations.md) and select **حفظ وتطبيق**. Confirm the times with `sakinah --times`. Existing city preferences migrate automatically. Startup at login is opt-in under **عام**.

## Removing Sakinah

Disable login startup, save, select **خروج**, then use `sudo apt remove sakinah`. User settings survive removal and purge. To forget just the location, use the in-app clear action before removal. For a complete reset after exit, move the `sakinah/` profile and any remaining `autostart/sakinah.desktop` under `$XDG_CONFIG_HOME` (default `~/.config`) to the trash. Check the [file list](../PRIVACY.md#local-files) first.

For dependency or desktop problems see [troubleshooting](troubleshooting.md).

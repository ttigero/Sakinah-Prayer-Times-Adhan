#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export PYTHONDONTWRITEBYTECODE=1
version=$(/usr/bin/python3 sakinah.py --version)
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
root="$stage/pkg"
app="$root/usr/share/sakinah"
doc="$root/usr/share/doc/sakinah"
out="dist/sakinah_${version}_all.deb"
mkdir -p dist "$root"/{DEBIAN,usr/bin} "$doc" "$app"
desktop-file-validate packaging/sakinah.desktop
install -m755 sakinah.py "$app/"
install -m644 artwork.py desktop.py popup.py settings.py tray.py ummalqura.py visuals.py \
    places.py prayers.py location_ui.py providers.py travel.py "$app/"
cp -R assets "$app/"
find "$app/assets" -type f -exec chmod 644 {} +
find "$root" -type d -exec chmod 755 {} +
ln -s ../share/sakinah/sakinah.py "$root/usr/bin/sakinah"
install -Dm644 packaging/sakinah.desktop "$root/usr/share/applications/sakinah.desktop"
install -Dm644 assets/icons/sakinah.svg "$root/usr/share/icons/hicolor/scalable/apps/sakinah.svg"
install -Dm644 assets/icons/tray.svg "$root/usr/share/icons/hicolor/scalable/status/sakinah-tray.svg"
install -m644 README.ar README.txt docs/SOURCES.md docs/WORLD.md "$doc/"
install -m644 assets/fonts/OFL.txt "$doc/Cairo-OFL.txt"
install -m644 assets/HijriDate-LICENSE "$doc/"
size=$(du -sk "$root/usr" | cut -f1)
sed -e "s/@VERSION@/$version/" -e "s/@SIZE@/$size/" packaging/control > "$root/DEBIAN/control"
(cd "$root"; find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums)
# SOURCE_DATE_EPOCH can be overridden for new releases.
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-1798070400}
find "$root" -exec touch -h --date="@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group --build "$root" "$out"
dpkg-deb -R "$out" "$stage/verify"
(cd "$stage/verify"; md5sum -c --quiet DEBIAN/md5sums)
test "$(dpkg-deb -f "$out" Package)" = sakinah
test "$(dpkg-deb -f "$out" Architecture)" = all
test "$("$stage/verify/usr/bin/sakinah" --version)" = "$version"
mkdir -p "$stage/profile/sakinah"
echo '{"city":"عمّان"}' > "$stage/profile/sakinah/settings.json"
XDG_CONFIG_HOME="$stage/profile" "$stage/verify/usr/bin/sakinah" --times
(cd "$stage/verify/usr/share/sakinah"
 /usr/bin/python3 -c 'import places; assert places.search("JP","Tokyo")[0][0].timezone == places.timezone_at(35.68,139.69) == "Asia/Tokyo"')
sha256sum "$out" > "$out.sha256"
cat "$out.sha256"

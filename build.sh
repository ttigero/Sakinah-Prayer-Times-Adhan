#!/bin/bash
# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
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
metainfo=io.github.ttigero.Sakinah.metainfo.xml
export LC_ALL=C.UTF-8
mkdir -p dist "$root"/{DEBIAN,usr/bin} "$doc" "$app"
desktop-file-validate packaging/sakinah.desktop
install -m755 sakinah.py "$app/"
install -m644 artwork.py desktop.py popup.py settings.py tray.py ummalqura.py visuals.py \
    places.py prayers.py location_ui.py providers.py travel.py "$app/"
# Package an allowlist. Never copy a development directory or a local profile.
install -d "$app/assets"/{fonts,geo,icons,images}
install -m644 assets/{style.css,athkar.json} "$app/assets/"
install -m644 assets/fonts/Cairo-{Regular,Medium,SemiBold,Bold,ExtraBold}.ttf "$app/assets/fonts/"
install -m644 assets/geo/{places,zones}.sqlite3 "$app/assets/geo/"
install -m644 assets/icons/{asr,dhuhr,fajr,isha,location,maghrib,pause,power,resume,sakinah,settings,sunrise,tray}.svg "$app/assets/icons/"
install -m644 assets/images/prayer_card_background.png "$app/assets/images/"
ln -s ../share/sakinah/sakinah.py "$root/usr/bin/sakinah"
install -Dm644 packaging/sakinah.desktop "$root/usr/share/applications/sakinah.desktop"
install -Dm644 assets/icons/sakinah.svg "$root/usr/share/icons/hicolor/scalable/apps/sakinah.svg"
install -Dm644 assets/icons/tray.svg "$root/usr/share/icons/hicolor/scalable/status/sakinah-tray.svg"
install -d "$root/usr/share/metainfo" "$root/usr/share/man/man1"
sed "s/@VERSION@/$version/g" "packaging/$metainfo.in" > "$root/usr/share/metainfo/$metainfo"
gzip -9n -c packaging/sakinah.1 > "$root/usr/share/man/man1/sakinah.1.gz"
sed "s/@VERSION@/$version/g" packaging/changelog.in | gzip -9n > "$doc/changelog.gz"
install -m644 README.ar README.txt docs/{SOURCES,WORLD}.md LICENSE packaging/copyright \
    THIRD_PARTY_NOTICES.md PRIVACY.md AUDIO-LICENSES.md "$doc/"
sed -i -e 's|(docs/|(|g' -e 's|(packaging/control)|(https://github.com/ttigero/Sakinah-Prayer-Times-Adhan/blob/main/packaging/control)|' "$doc/THIRD_PARTY_NOTICES.md"
sed -i 's|(../THIRD_PARTY_NOTICES.md)|(THIRD_PARTY_NOTICES.md)|' "$doc/SOURCES.md"
for file in licenses/{Cairo/OFL,HijriDate/MIT,GeoNames/CC-BY-4.0,OpenStreetMap/ODbL,Unicode-CLDR/Unicode}.txt; do
    install -Dm644 "$file" "$doc/$file"
done
ln -s licenses/Cairo/OFL.txt "$doc/Cairo-OFL.txt"
ln -s licenses/HijriDate/MIT.txt "$doc/HijriDate-LICENSE"
find "$root" -type d -exec chmod 755 {} +
find "$root/usr" -type f ! -name sakinah.py -exec chmod 644 {} +
if command -v appstreamcli >/dev/null; then
    appstreamcli validate --no-net "$root/usr/share/metainfo/$metainfo"
    appstreamcli validate-tree --no-net "$root"
fi
size=$(du -sk "$root/usr" | cut -f1)
sed -e "s/@VERSION@/$version/" -e "s/@SIZE@/$size/" packaging/control > "$root/DEBIAN/control"
(cd "$root"; find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums)
# SOURCE_DATE_EPOCH can be overridden for new releases.
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-1798113600}
find "$root" -exec touch -h --date="@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group --build "$root" "$out"
dpkg-deb -R "$out" "$stage/verify"
(cd "$stage/verify"; md5sum -c --quiet DEBIAN/md5sums)
test "$(dpkg-deb -f "$out" Package)" = sakinah
test "$(dpkg-deb -f "$out" Architecture)" = all
test "$("$stage/verify/usr/bin/sakinah" --version)" = "$version"
cmp LICENSE "$stage/verify/usr/share/doc/sakinah/LICENSE"
mkdir -p "$stage/profile/sakinah"
echo '{"city":"عمّان"}' > "$stage/profile/sakinah/settings.json"
XDG_CONFIG_HOME="$stage/profile" "$stage/verify/usr/bin/sakinah" --times
(cd "$stage/verify/usr/share/sakinah"
 /usr/bin/python3 -c 'import places; assert places.search("JP","Tokyo")[0][0].timezone == places.timezone_at(35.68,139.69) == "Asia/Tokyo"')
sha256sum "$out" > "$out.sha256"
(cd dist; sha256sum "sakinah_${version}_all.deb" > SHA256SUMS.txt)
cat "$out.sha256"

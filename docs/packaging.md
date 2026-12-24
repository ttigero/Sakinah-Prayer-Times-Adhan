# Packaging Sakinah

## Production build

Start from the [source dependencies](../README.md#build-from-source). `build.sh` reads `VERSION` via the CLI, validates the desktop file, installs an explicit list of runtime files into a temporary root and builds a root-owned DEB. The file set is architecture independent. Debian supplies Python, GTK and the other native libraries. No system installation, elevated privileges or network requests are required to build. AppStream checks inside the build use local validation. The strict checks below also validate URLs.

```bash
set -e
./build.sh
pkg=dist/sakinah_0.4.0_all.deb
sha256sum -c "$pkg.sha256"
dpkg-deb --info "$pkg"
dpkg-deb --contents "$pkg"
dpkg-deb --field "$pkg" Package Version Architecture Depends
root=$(mktemp -d)
dpkg-deb -R "$pkg" "$root"
(cd "$root" && md5sum --quiet -c DEBIAN/md5sums)
desktop-file-validate "$root/usr/share/applications/sakinah.desktop"
appstreamcli validate --strict "$root/usr/share/metainfo/"*.xml
appstreamcli validate-tree --strict "$root"
lintian --fail-on warning "$pkg"
apt-get --simulate install "./$pkg"
```

Check install, launch, upgrade from 0.3.0 with sample preferences and removal in a disposable Deepin environment. Run the [test suites](development.md) there. Set `SAKINAH_APP_DIR` to the installed application directory for the GUI suite and `SAKINAH_BIN` to its launcher for the session suite. Keep the public name `sakinah`, the launcher `sakinah.desktop` and the D-Bus identity `org.sakinah.Desktop` stable. The catalog identifier is `io.github.ttigero.Sakinah`.

## Store kit and release checks

The reviewed screenshots live in `docs/screenshots`. For a new version, run `/usr/bin/python3 -B tools/store_capture.py` with [the test tools](development.md) to regenerate the five isolated PNGs under `dist/deepin-store/screenshots`. Inspect them, then copy the five approved images to `docs/screenshots`. Update the [store fields](../packaging/deepin-store.json), [submission guide](deepin-publication.md), versioned report, release notes, changelog, dates and checksums together. Avoid automatic publication when preparing notes. The workflow watches `releases/v*.md` on main. Drafts live under `docs/releases/`.

Generate the two-file manifest from the reviewed index before committing the build. Use Git with `git archive --mtime` support. The archive excludes `dist/`, so staging the manifest itself leaves the source bytes unchanged.

```bash
set -eo pipefail
version=$(/usr/bin/python3 -B sakinah.py --version)
git -c tar.umask=0022 archive --format=tar --mtime=@1798113600 \
  --prefix="sakinah-$version/" "$(git write-tree)" -- . ':(exclude)dist' |
  gzip -9n > "dist/sakinah-$version-source.tar.gz"
(cd dist && sha256sum "sakinah_${version}_all.deb" "sakinah-$version-source.tar.gz" > SHA256SUMS)
```

From the clean, reviewed commit, use these offline commands to check or regenerate the matching source tarball, then create the owner ZIP with a full manifest. The package-only checksum is `dist/SHA256SUMS.txt`. The two-file release manifest is `dist/SHA256SUMS`.

```bash
./release.sh
/usr/bin/python3 -B tools/prepare_store.py
(cd dist && sha256sum -c SHA256SUMS && sha256sum -c Sakinah-Deepin-Store-Submission-v0.4.0.zip.sha256)
(cd dist/deepin-store && sha256sum -c SHA256SUMS.txt)
```

Keep the corresponding source available with the DEB. The owner kit, source tarball and ZIP are generated locally. See the [Arabic submission instructions](deepin-publication.md).

## Future GitHub publication

**Requires separate authorization.** Use only from the exact approved 0.4.0 commit with a clean working tree and an authenticated GitHub CLI. Verify that no tag or release already exists before creating either. Keep the upload separate from Deepin review.

```bash
set -e
./release.sh
git tag -a v0.4.0 HEAD -m "Sakinah 0.4.0"
git push origin refs/tags/v0.4.0
gh release create v0.4.0 --repo ttigero/Sakinah-Prayer-Times-Adhan \
  --verify-tag --latest --title "Sakinah 0.4.0 · سكينة" \
  --notes-file docs/releases/v0.4.0.md \
  dist/sakinah_0.4.0_all.deb dist/sakinah-0.4.0-source.tar.gz dist/SHA256SUMS
```

After the approved tag has been pushed, `./release.sh --publish` can perform the GitHub CLI step with additional remote checks. Run only one publication method.

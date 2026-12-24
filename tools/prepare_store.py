#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
"""Assemble the owner's offline Deepin submission kit from a reviewed release."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unicodedata
from zipfile import ZipFile, ZIP_DEFLATED

import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
SHOTS = ("01-prayer-times", "02-location-settings", "03-prayer-calculations",
         "04-athkar-settings", "05-dark-mode")
LICENSES = ("Cairo/OFL", "HijriDate/MIT", "GeoNames/CC-BY-4.0",
            "Unicode-CLDR/Unicode", "OpenStreetMap/ODbL")


def output(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(folder):
    files = sorted(p for p in folder.rglob("*") if p.is_file())
    (folder / "SHA256SUMS.txt").write_text(
        "".join(f"{digest(p)}  {p.relative_to(folder)}\n" for p in files), encoding="utf-8")


def write_metadata(kit, version, deb, commit, report):
    metadata = kit / "metadata"
    fields = json.loads((ROOT / "packaging/deepin-store.json").read_text(encoding="utf-8"))
    limits = {"application-name": 60, "keywords": None}
    for lang in ("ar", "en", "zh"):
        limits[f"short-description-{lang}"] = 100
        limits[f"full-description-{lang}"] = 1000
        limits[f"release-notes-{lang}"] = 1000
    require(fields.keys() == limits.keys(), "Unexpected or missing store fields")
    report.extend(["## عدد الأحرف", "", "| الملف | الأحرف | الحد |", "| --- | ---: | ---: |"])
    for name, value in fields.items():
        value = value.replace("@VERSION@", version)
        require(value and value.strip() == value and len(value.splitlines()) == 1
                and all(unicodedata.category(c) not in {"Cc", "Cf"} for c in value), name)
        require(not limits[name] or len(value) <= limits[name], name)
        (metadata / f"{name}.txt").write_text(value, encoding="utf-8")
        report.append(f"| `{name}.txt` | {len(value)} | {limits[name] or '—'} |")
    website = output("dpkg-deb", "-f", deb, "Homepage")
    author, email = output("dpkg-deb", "-f", deb, "Maintainer").rsplit(" <", 1)
    info = {
        "name": fields["application-name"], "arabic_name": "سكينة",
        "package": "sakinah", "version": version, "architecture": "all",
        "tested_target": "Deepin 25 x86-64", "interface_languages": ["ar"],
        "description_languages": ["en", "zh-Hans", "ar"],
        "suggested_category": "Utilities / Tools", "suggested_region": "Other regions",
        "developer": author, "email": email.rstrip(">"), "homepage": website,
        "project_license": "GPL-3.0-only", "distribution": "Free and Open Source",
        "appstream_id": "io.github.ttigero.Sakinah", "desktop_id": "sakinah.desktop",
        "source_commit": commit, "source_url": f"{website}/tree/{commit}",
        "source_archive": f"verification/sakinah-{version}-source.tar.gz",
        "privacy_url": f"{website}/blob/{commit}/PRIVACY.md",
        "package_file": f"package/{deb.name}", "bytes": deb.stat().st_size,
        "sha256": digest(deb), "icon": "icons/sakinah-512.png",
        "screenshots": [f"screenshots/{name}.png" for name in SHOTS],
        "portal": "https://appdelivery.deepin.org.cn/",
        "review_note": "Confirm Deepin 25 DEB availability in the portal. Owner submission pending.",
    }
    (metadata / "submission-information.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def images(kit, report):
    report.extend(["", "## الصور والأيقونات", "",
                   "| الملف | الأبعاد | البايتات |", "| --- | --- | ---: |"])
    for name in SHOTS:
        target = kit / "screenshots" / f"{name}.png"
        shutil.copyfile(ROOT / "docs/screenshots" / target.name, target)
        image = GdkPixbuf.Pixbuf.new_from_file(str(target))
        require((image.get_width(), image.get_height()) == (1500, 1000)
                and target.stat().st_size < 2_000_000, name)
        report.append(f"| `{target.name}` | 1500 × 1000 | {target.stat().st_size} |")
    for size in (512, 256, 128, 96):
        target = kit / "icons" / f"sakinah-{size}.png"
        subprocess.run(["rsvg-convert", f"--width={size}", f"--height={size}",
                        "--keep-aspect-ratio", "--output", target, ROOT / "assets/icons/sakinah.svg"],
                       check=True)
        image = GdkPixbuf.Pixbuf.new_from_file(str(target))
        require((image.get_width(), image.get_height()) == (size, size)
                and image.get_has_alpha() and image.get_pixels()[3] == 0
                and 255 in image.get_pixels()[3::4], target.name)
        report.append(f"| `{target.name}` | {size} × {size} | {target.stat().st_size} |")


def assemble(kit, version, commit):
    for name in ("package", "licenses", "icons", "screenshots", "metadata", "verification"):
        (kit / name).mkdir(parents=True)
    deb = DIST / f"sakinah_{version}_all.deb"
    verification = kit / "verification"
    source = DIST / f"sakinah-{version}-source.tar.gz"
    shutil.copyfile(deb, kit / "package" / deb.name)
    manifest(kit / "package")
    shutil.copyfile(source, verification / source.name)
    checks = (ROOT / f"docs/verification-{version}.md").read_text(encoding="utf-8")
    require(digest(deb) in checks, "The report does not match the package")
    (verification / "report.md").write_text(checks, encoding="utf-8")
    guide = (ROOT / "docs/deepin-publication.md").read_text(encoding="utf-8")
    require(deb.name in guide and source.name in guide, "Update the guide for this version")
    (kit / "SUBMISSION-GUIDE.md").write_text(guide, encoding="utf-8")
    for name in LICENSES:
        path = Path("licenses") / f"{name}.txt"
        (kit / path.parent).mkdir()
        shutil.copyfile(ROOT / path, kit / path)
    for name in ("LICENSE", "AUDIO-LICENSES.md", "PRIVACY.md", "packaging/copyright"):
        shutil.copyfile(ROOT / name, kit / "licenses" / Path(name).name)
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    public = output("dpkg-deb", "-f", deb, "Homepage") + f"/blob/{commit}/"
    notices = notices.replace("](licenses/", "](").replace("](docs/", "](" + public + "docs/")
    notices = notices.replace("](packaging/", "](" + public + "packaging/")
    (kit / "licenses/THIRD_PARTY_NOTICES.md").write_text(notices, encoding="utf-8")
    report = [f"# سكينة {version} · فحص مواد التقديم", "",
              f"المصدر `{commit}`", "", f"بصمة الحزمة SHA-256 `{digest(deb)}`", ""]
    write_metadata(kit, version, deb, commit, report)
    images(kit, report)
    (verification / "materials.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    manifest(kit)


def export(kit, version):
    archive = kit.parent / f"Sakinah-Deepin-Store-Submission-v{version}.zip"
    files = sorted(p for p in kit.rglob("*") if p.is_file())
    names = [str(p.relative_to(kit.parent)) for p in files]
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as bundle:
        for path, name in zip(files, names):
            bundle.write(path, name)
    with ZipFile(archive) as bundle:
        require(bundle.testzip() is None and bundle.namelist() == names, "Invalid ZIP")
        for path, name in zip(files, names):
            require(bundle.read(name) == path.read_bytes(), name)
    # Preserve any unrelated local files. Only generated paths may be replaced.
    target = DIST / kit.name
    for path in [target, *target.rglob("*")]:
        rel = path.relative_to(target)
        require(not path.is_symlink() and (not path.exists() or (kit / rel).exists()),
                f"Move unrelated output aside first: {rel}")
    shutil.copytree(kit, target, dirs_exist_ok=True)
    archive = archive.replace(DIST / archive.name)
    archive.with_suffix(".zip.sha256").write_text(f"{digest(archive)}  {archive.name}\n")
    print(f"Verified {len(files)} files in {archive.name}")


if __name__ == "__main__":
    version = output("/usr/bin/python3", "-B", "sakinah.py", "--version")
    commit = output("git", "rev-parse", "HEAD")
    subprocess.run(["git", "diff", "--exit-code", "--stat", "HEAD"], cwd=ROOT, check=True)
    subprocess.run(["./release.sh"], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(dir=DIST) as work:
        kit = Path(work) / "deepin-store"
        assemble(kit, version, commit)
        export(kit, version)

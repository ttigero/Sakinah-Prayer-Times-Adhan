#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Hamza Obiedat
# SPDX-License-Identifier: GPL-3.0-only
# Run without arguments for an offline check. Publishing requires an existing tag.
set -euo pipefail
cd -- "$(dirname -- "$0")"

if [[ $# -gt 1 || ( $# -eq 1 && $1 != --publish ) ]]; then
    echo 'Usage: ./release.sh [--publish]' >&2
    exit 2
fi

repo=ttigero/Sakinah-Prayer-Times-Adhan
version=$(/usr/bin/python3 -B sakinah.py --version)
tag="v$version"
notes="releases/$tag.md"
if [[ ! -f "$notes" ]]; then
    notes="docs/releases/$tag.md"
fi
package="sakinah_${version}_all.deb"
source="sakinah-$version-source.tar.gz"
if ! commit=$(git rev-parse --quiet --verify "refs/tags/$tag^{commit}"); then
    if [[ $# -gt 0 ]]; then
        echo "Publication requires an existing tag $tag." >&2
        exit 1
    fi
    commit=$(git rev-parse HEAD)
    echo "Checking untagged build at $commit locally."
fi

test -s "$notes"
git diff --exit-code --no-ext-diff --stat "$commit" -- "$notes" "dist/$package" dist/SHA256SUMS
# Keep legacy tracked archives intact. New builds ship a matching source
# snapshot generated from the release tree, excluding all binary distributions.
if git cat-file -e "$commit:dist/$source" 2>/dev/null; then
    git diff --exit-code --no-ext-diff --stat "$commit" -- "dist/$source"
else
    tmp=$(mktemp -d)
    trap 'rm -rf -- "$tmp"' EXIT
    git -c tar.umask=0022 archive --format=tar --mtime=@1798113600 \
        --prefix="sakinah-$version/" "$commit^{tree}" -- . ':(exclude)dist' |
        gzip -9n > "$tmp/$source"
    (cd "$tmp"; sha256sum "$source") | diff -u <(tail -1 dist/SHA256SUMS) -
    cp "$tmp/$source" "dist/$source"
fi
(
    cd dist
    # Check exactly these two files, including their names and order.
    sha256sum "$package" "$source" | diff -u SHA256SUMS -
    test "$(dpkg-deb -f "$package" Package)" = sakinah
    test "$(dpkg-deb -f "$package" Version)" = "$version"
    test "$(dpkg-deb -f "$package" Architecture)" = all
)
echo "Verified $tag at $commit"
if [[ $# -eq 0 ]]; then
    exit 0
fi

if ! command -v gh >/dev/null; then
    echo 'Install GitHub CLI (gh) and run gh auth login before publishing.' >&2
    exit 1
fi
remote=$(gh api "repos/$repo/commits/$tag" --jq .sha)
if [[ $remote != "$commit" ]]; then
    echo "GitHub's $tag does not match the local tag. Aborting." >&2
    exit 1
fi
if existing=$(gh release view "$tag" --repo "$repo" --json url --jq .url 2>/dev/null); then
    echo "Release already exists. Left unchanged at $existing"
    exit 0
fi
gh release create "$tag" --repo "$repo" --verify-tag --latest \
    --title "Sakinah $version · سكينة" --notes-file "$notes" \
    "dist/$package" "dist/$source" dist/SHA256SUMS

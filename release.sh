#!/usr/bin/env bash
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
package="sakinah_${version}_all.deb"
source="sakinah-$version-source.tar.gz"
commit=$(git rev-parse --verify "refs/tags/$tag^{commit}")

test -s "$notes"
git diff --exit-code --no-ext-diff --stat "$commit" -- "dist/$package" "dist/$source"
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

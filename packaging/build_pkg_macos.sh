#!/usr/bin/env bash
# Build claimcheck-<version>-macos-<arch>.pkg that installs the binary to /usr/local/bin (already on PATH).
# Run on macOS after packaging/build.py. The package is UNSIGNED unless you set SIGN_ID (a "Developer ID Installer" identity).
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION=$(python3 -c "import re;print(re.search(r'version = \"(.+?)\"', open('pyproject.toml').read()).group(1))")
ARCH=$(uname -m)
ROOT=build/pkgroot
rm -rf "$ROOT"; mkdir -p "$ROOT/usr/local/bin"
install -m 0755 dist/claimcheck "$ROOT/usr/local/bin/claimcheck"
DOC="$ROOT/usr/local/share/doc/claimcheck"; mkdir -p "$DOC"
for f in LICENSE NOTICE README.md; do install -m 0644 "$f" "$DOC/$f"; done
install -m 0644 dist/THIRD_PARTY_NOTICES.txt "$DOC/THIRD_PARTY_NOTICES.txt"
OUT="dist/claimcheck-${VERSION}-macos-${ARCH}.pkg"
SIGN=()
[ -n "${SIGN_ID:-}" ] && SIGN=(--sign "$SIGN_ID")
pkgbuild --root "$ROOT" --identifier io.github.claimcheck --version "$VERSION" --install-location / ${SIGN[@]+"${SIGN[@]}"} "$OUT"
echo "built $OUT"

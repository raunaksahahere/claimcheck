#!/usr/bin/env bash
# Build claimcheck_<version>_<arch>.deb from the PyInstaller binary (run packaging/build.py first, on Linux).
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION=$(python3 -c "import re;print(re.search(r'version = \"(.+?)\"', open('pyproject.toml').read()).group(1))")
ARCH=$(dpkg --print-architecture)
PKG="build/deb/claimcheck_${VERSION}_${ARCH}"
rm -rf "$PKG"; mkdir -p "$PKG/DEBIAN" "$PKG/usr/bin" "$PKG/usr/share/doc/claimcheck"
install -m 0755 dist/claimcheck "$PKG/usr/bin/claimcheck"
install -m 0644 README.md "$PKG/usr/share/doc/claimcheck/README.md"
find "$PKG" -type d -exec chmod 755 {} +
SIZE=$(du -sk "$PKG/usr" | cut -f1)
cat > "$PKG/DEBIAN/control" <<EOF
Package: claimcheck
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: ${ARCH}
Installed-Size: ${SIZE}
Maintainer: raunaksahahere <raunaksaha22@gmail.com>
Description: Check an LLM clinical summary against its source note
 Type "claimcheck" in a terminal for a numbered menu. Research prototype:
 not a medical device and not clinically validated.
 The optional semantic check downloads a small NLI model on first use.
EOF
mkdir -p dist
dpkg-deb --root-owner-group --build "$PKG" "dist/claimcheck_${VERSION}_${ARCH}.deb"
dpkg-deb -I "dist/claimcheck_${VERSION}_${ARCH}.deb" | head -12

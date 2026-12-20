#!/usr/bin/env bash
# Build claimcheck_<version>_<arch>.deb from the PyInstaller binary (run packaging/build.py first, on Linux).
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION=$(python3 -c "import re;print(re.search(r'version = \"(.+?)\"', open('pyproject.toml').read()).group(1))")
ARCH=$(dpkg --print-architecture)
PKG="build/deb/claimcheck_${VERSION}_${ARCH}"
rm -rf "$PKG"; mkdir -p "$PKG/DEBIAN" "$PKG/usr/bin" "$PKG/usr/share/doc/claimcheck"
install -m 0755 dist/claimcheck "$PKG/usr/bin/claimcheck"
DOC="$PKG/usr/share/doc/claimcheck"
install -m 0644 README.md "$DOC/README.md"
install -m 0644 NOTICE "$DOC/NOTICE"
install -m 0644 dist/THIRD_PARTY_NOTICES.txt "$DOC/THIRD_PARTY_NOTICES.txt"
cat > "$DOC/copyright" <<EOF
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: claimcheck
Source: https://github.com/raunaksahahere/claimcheck

Files: *
Copyright: 2026 raunaksahahere
License: Apache-2.0

License: Apache-2.0
 Licensed under the Apache License, Version 2.0. On Debian systems the full text is in
 /usr/share/common-licenses/Apache-2.0.

Files: usr/bin/claimcheck
Comment: The executable bundles third-party software (Python runtime, PyInstaller, onnxruntime, numpy and others)
 under their own licenses. The full texts are in /usr/share/doc/claimcheck/THIRD_PARTY_NOTICES.txt.
License: Apache-2.0
EOF
chmod 0644 "$DOC/copyright"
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

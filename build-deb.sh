#!/usr/bin/env bash
# Makes dist/meshdesk_<version>_all.deb from the files in this folder.
set -e
cd "$(dirname "$(readlink -f "$0")")"
VERSION=$(grep -m1 '^VERSION = ' meshdesk.py | cut -d'"' -f2)
ROOT=$(mktemp -d)
trap 'rm -rf "$ROOT"' EXIT
chmod 755 "$ROOT"
mkdir -p "$ROOT/DEBIAN" "$ROOT/usr/share/meshdesk" "$ROOT/usr/bin" "$ROOT/usr/share/applications" dist
cp ./*.py run.sh requirements.txt MANUAL.md README.md CHANGELOG.md LICENSE "$ROOT/usr/share/meshdesk/"
chmod 644 "$ROOT"/usr/share/meshdesk/*
chmod 755 "$ROOT/usr/share/meshdesk/run.sh"
ln -s /usr/share/meshdesk/run.sh "$ROOT/usr/bin/meshdesk"
cat > "$ROOT/usr/share/applications/meshdesk.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=MeshDesk
Comment=Meshtastic monitor and messenger
Exec=meshdesk
Icon=network-wireless
Terminal=false
Categories=Network;HamRadio;
DESKTOP
cat > "$ROOT/DEBIAN/control" <<CONTROL
Package: meshdesk
Version: $VERSION
Architecture: all
Maintainer: SydSoft
Depends: python3, python3-venv, libxcb-cursor0
Section: hamradio
Priority: optional
Description: Desktop monitor and messenger for Meshtastic radios
 By SydSoft. The first start needs internet to fetch its Python libraries.
CONTROL
dpkg-deb --root-owner-group --build "$ROOT" "dist/meshdesk_${VERSION}_all.deb"

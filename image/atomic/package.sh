#!/bin/sh
# Architecture-independent session files for a host that provides Sway and Qt.
set -eu
cd "$(dirname "$0")/../.."
base=$(mktemp -d)
trap 'rm -rf "$base"' EXIT
dest="$base/usr/share/mapleos"
sh image/atomic/install.sh "$dest"
python3 image/atomic/thunderbird/package.py "$base"
install -m644 image/atomic/sway.conf "$dest/sway.conf"
install -Dm644 image/atomic/org.mapl.Fonts.desktop "$base/usr/share/applications/org.mapl.Fonts.desktop"
chmod 755 "$base/usr/share/applications"
install -Dm644 image/atomic/maple.desktop "$base/usr/share/wayland-sessions/maple.desktop"
chmod 755 "$base/usr" "$base/usr/share" "$base/usr/share/wayland-sessions"
python3 -m compileall -q "$dest" -b
find "$dest" -name '*.pyc' -delete
mkdir -p out
version=$(sed -n 's/^ *readonly property string version: "\([0-9a-z.-]*\)"$/\1/p' "$dest/MapleUI/Style.qml")
[ -n "$version" ] || { echo 'Missing shell version' >&2; exit 1; }
file="maplOS-session-$version.tar.gz"
tar --sort=name --owner=0 --group=0 --mtime=@0 -C "$base" -czf "out/$file" usr
(cd out && sha256sum "$file" > "$file.sha256" && sha256sum -c "$file.sha256")

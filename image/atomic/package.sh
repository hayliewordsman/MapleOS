#!/bin/sh
# Architecture-independent session files for a host that provides Sway and Qt.
set -eu
cd "$(dirname "$0")/../.."
base=$(mktemp -d)
trap 'rm -rf "$base"' EXIT
dest="$base/usr/share/mapleos"
sh image/atomic/install.sh "$dest"
install -m644 image/atomic/sway.conf "$dest/sway.conf"
install -Dm644 image/atomic/maple.desktop "$base/usr/share/wayland-sessions/maple.desktop"
chmod 755 "$base/usr" "$base/usr/share" "$base/usr/share/wayland-sessions"
python3 -m compileall -q "$dest" -b
find "$dest" -name '*.pyc' -delete
mkdir -p out
file=MapleOS-session-0.5-dev.tar.gz
tar --sort=name --owner=0 --group=0 --mtime=@0 -C "$base" -czf "out/$file" usr
(cd out && sha256sum "$file" > "$file.sha256" && sha256sum -c "$file.sha256")

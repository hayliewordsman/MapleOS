#!/bin/sh
# Run inside the pinned Alpine builder. Use the target's official signing keys.
set -eu
arch=$1
root=$2
case "$arch" in x86_64|aarch64) ;; *) exit 2 ;; esac
mkdir -p "$root/etc/apk/keys"
cp -L /usr/share/apk/keys/"$arch"/*.pub "$root/etc/apk/keys/"
cp /etc/apk/repositories "$root/etc/apk/"
apk --arch "$arch" --root "$root" --initdb --no-scripts --no-cache add \
    alpine-baselayout busybox musl linux-virt kmod eudev seatd cage \
    qt6-qtdeclarative qt6-qtsvg qt6-qtwayland fontconfig xkeyboard-config dbus

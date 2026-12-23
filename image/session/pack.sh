#!/bin/sh
# $2 is a disposable root created by install.sh. Never point it at a host root.
set -eu
set -o pipefail
arch=$1
root=$2
out=$3
version=$4
src=$(cd "$(dirname "$0")" && pwd)
case "$arch" in x86_64|aarch64) ;; *) exit 2 ;; esac
[ -n "$root" ] && [ "$root" != / ] && [ -e "$root/boot/vmlinuz-virt" ]
mkdir -p "$out"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/bin" "$stage/lib" "$stage/drivers" "$stage/proc" "$stage/sys" "$stage/dev" "$stage/system"
cp "$root/bin/busybox" "$stage/bin/"
cp -P "$root"/lib/ld-musl-*.so.1 "$root"/lib/libc.musl-*.so.1 "$stage/lib/"
cp "$src/early-init" "$stage/init"
chmod 755 "$stage/init"
kver=$(basename "$root"/lib/modules/*)
for mod in virtio_pci virtio_blk squashfs ext4 evdev virtio_input virtio_gpu; do
    modprobe -d "$root" -S "$kver" --show-depends "$mod"
done | awk '$1=="insmod" && !seen[$2]++ {print $2}' > "$stage/list"
n=0
while read -r path; do
    n=$((n+1))
    gzip -dc "$path" > "$stage/drivers/$(printf '%03d' "$n").ko"
done < "$stage/list"
(cd "$stage" && find . ! -name list | cpio -o -H newc --owner=0:0) > "$out/initrd"
if [ "$arch" = aarch64 ]; then
    python3 "$src/kernel.py" "$root/boot/vmlinuz-virt" "$out/kernel"
else
    cp "$root/boot/vmlinuz-virt" "$out/kernel"
fi
# Package scripts are disabled for cross-builds. Create just the applet links
# required by the immutable root, without running target executables.
for app in mount umount hostname mkdir ln cat seq sleep chmod chown su id grep sync poweroff; do
    ln -sf busybox "$root/bin/$app"
done
if ! grep -q '^maple:' "$root/etc/passwd"; then
    echo 'maple:x:1000:1000:Maple:/home/maple:/bin/sh' >> "$root/etc/passwd"
    echo 'maple:!:0:0:99999:7:::' >> "$root/etc/shadow"
    echo 'maple:x:1000:' >> "$root/etc/group"
    sed -i '/^video:/s/$/,maple/' "$root/etc/group"
fi
mkdir -p "$root/maple"
cp -R "$src/../../shell/." "$root/maple/"
cp "$src/"*.qml "$root/maple/"
chmod -R u=rwX,go=rX "$root/maple"
cp "$src/init" "$root/sbin/maple-init"
cp "$src/session" "$root/usr/bin/maple-session"
chmod 755 "$root/sbin/maple-init" "$root/usr/bin/maple-session"
printf '%s\n' "$version" > "$root/etc/maple-release"
chmod 644 "$root/etc/maple-release"
printf 'ID=mapleos\nNAME=MapleOS\nVERSION_ID=%s\n' "$version" > "$root/etc/os-release"
printf '<fontconfig><dir>/maple/MapleUI/fonts</dir><cachedir prefix="xdg">fontconfig</cachedir></fontconfig>\n' > "$root/etc/fonts/fonts.conf"
mksquashfs "$root" "$out/system.sqfs" -noappend -no-progress -no-xattrs -processors 2 -comp zstd -Xcompression-level 4 -e boot lib/modules
printf '%s\n' "$arch" > "$out/architecture"
printf '%s\n' "$version" > "$out/release"
(cd "$out" && sha256sum architecture release kernel initrd system.sqfs > SHA256SUMS)

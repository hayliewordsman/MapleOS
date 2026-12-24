#!/bin/sh
# Run in a disposable Alpine x86-64 builder. $1 is the extracted Fedora filesystem.
set -eu
root=$1
out=$2
src=$(cd "$(dirname "$0")" && pwd)
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$out" "$stage/bin" "$stage/lib" "$stage/drivers" "$stage/proc" "$stage/dev" "$stage/sys" "$stage/run" "$stage/system"
cp /bin/busybox "$stage/bin/"
cp -P /lib/ld-musl-x86_64.so.1 /lib/libc.musl-x86_64.so.1 "$stage/lib/"
cp "$src/init" "$src/session" "$stage/"
chmod 755 "$stage/init"
version=$(basename "$root"/usr/lib/modules/*)
for mod in ext4 squashfs virtio_input virtio_gpu; do
    chroot "$root" /usr/bin/modprobe -S "$version" --show-depends "$mod"
done > "$stage/deps"
n=0
while read -r command module rest; do
    [ "$command" = insmod ] || continue
    n=$((n+1))
    unxz -c "$root$module" > "$stage/drivers/$n.ko"
done < "$stage/deps"
(cd "$stage" && find . ! -name deps | cpio -o -H newc) > "$out/initrd"
cp "$root/usr/lib/modules/$version/vmlinuz" "$out/kernel"

#!/bin/sh
# Run in a disposable Alpine x86-64 container with the staged Fedora root.
set -eu
root=${1:?Specify an extracted Fedora root}
out=${2:?Specify an empty output directory}
[ "$root" != / ] && [ -d "$root/usr/share/mapleos" ]
mkdir -p "$out"
[ ! -e "$out/system.sqfs" ] || exit 1
chroot "$root" /usr/bin/bootc container lint
sh "$(dirname "$0")/pack.sh" "$root" "$out"
mksquashfs "$root" "$out/system.sqfs" -noappend -no-progress -no-xattrs \
    -processors 2 -comp zstd -Xcompression-level 3 -e usr/lib/modules usr/lib/firmware sysroot/ostree/repo
(cd "$out" && sha256sum kernel initrd system.sqfs > SHA256SUMS)

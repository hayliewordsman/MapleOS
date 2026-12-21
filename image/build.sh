#!/usr/bin/env bash
set -euo pipefail
arch=${1:?expected x86_64 or aarch64}
case "$arch" in
    x86_64)
        digest=5e0879304cfbc433bcafd007f5ef88f6c717020bf739a7636b5d5598fd1b4671
        serial=ttyS0
        compiler=x86_64-linux-gnu-g++
        ;;
    aarch64)
        digest=a7a629b626a7bb9e72590b5ff37261aea99cf3fa5ddd395ca4681f15465a6f94
        serial=ttyAMA0
        compiler=aarch64-linux-gnu-g++
        ;;
    *) echo 'Supported targets are x86_64 and aarch64' >&2; exit 2 ;;
esac

mkdir -p build/cache out
tmp=$(mktemp -d "$PWD/build/image.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
base="alpine-virt-3.23.8-$arch.iso"
iso="build/cache/$base"
if [[ ! -f $iso ]]; then
    curl --fail --location --retry 3 --output "$tmp/$base" \
        "https://dl-cdn.alpinelinux.org/alpine/v3.23/releases/$arch/$base"
    echo "$digest  $tmp/$base" | sha256sum -c -
    mv "$tmp/$base" "$iso"
fi
echo "$digest  $iso" | sha256sum -c -

# Boot the upstream kernel with an additional initramfs archive. No mounts,
# loop devices or target-architecture execution on the build host.
mkdir -p "$tmp/root/etc"
install -m 755 image/init "$tmp/root/maple-init"
install -m 644 image/os-release "$tmp/root/etc/os-release"
"${TARGET_CXX:-$compiler}" -std=c++17 -static -Os -s -I. tests/presentation.cpp -o "$tmp/root/maple-test"
xorriso -osirrox on -indev "$iso" -extract /boot/initramfs-virt "$tmp/initrd"
chmod u+w "$tmp/initrd"
(
    cd "$tmp/root"
    find . -mindepth 1 -print0 | LC_ALL=C sort -z |
        cpio --quiet --null -o -H newc --owner=0:0 | gzip -n
) >> "$tmp/initrd"

args="quiet rdinit=/maple-init console=tty0 console=$serial,115200"
cat > "$tmp/grub.cfg" <<GRUB
set timeout=0
menuentry "MapleOS 0.1 dev" {
    linux /boot/vmlinuz-virt $args
    initrd /boot/initramfs-virt
}
GRUB
extra=()
if [[ $arch == x86_64 ]]; then
    cat > "$tmp/syslinux.cfg" <<BIOS
SERIAL 0 115200
DEFAULT maple
LABEL maple
    KERNEL /boot/vmlinuz-virt
    INITRD /boot/initramfs-virt
    APPEND $args
BIOS
    extra=(-map "$tmp/syslinux.cfg" /boot/syslinux/syslinux.cfg)
fi
# Keep the original volume label. The embedded EFI loader looks it up.
name="MapleOS-0.1-dev-$arch.iso"
xorriso -abort_on FAILURE -indev "$iso" -outdev "$tmp/$name" \
    -rm_r /apks /boot/modloop-virt -- \
    -map "$tmp/initrd" /boot/initramfs-virt \
    -map "$tmp/grub.cfg" /boot/grub/grub.cfg "${extra[@]}" \
    -boot_image any replay -commit -end
mv "$tmp/$name" out/
(cd out && sha256sum "$name" > "$name.sha256")

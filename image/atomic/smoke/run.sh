#!/bin/sh
set -eu
dir=${1:?Specify the smoke bundle}
shift
(cd "$dir" && sha256sum -c SHA256SUMS)
args='console=ttyS0 panic=2'
if [ -n "${MAPL_TEST_HOME:-}" ]; then
    [ -f "$MAPL_TEST_HOME" ] && [ ! -L "$MAPL_TEST_HOME" ] || exit 1
    case "$MAPL_TEST_HOME" in *,*) exit 1;; esac
    set -- -drive "file=$MAPL_TEST_HOME,if=virtio,format=raw" "$@"
    args="$args mapl.home=1"
fi
exec qemu-system-x86_64 -machine q35 -cpu max -smp 2 -m 1400 -accel tcg \
    -nic none -no-reboot -vga none -device virtio-gpu-pci,xres=1440,yres=900 \
    -device virtio-keyboard-pci -device virtio-mouse-pci \
    -drive "file=$dir/system.sqfs,if=virtio,readonly=on,format=raw" \
    -kernel "$dir/kernel" -initrd "$dir/initrd" -append "$args" \
    -serial stdio "$@"

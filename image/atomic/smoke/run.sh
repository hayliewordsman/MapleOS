#!/bin/sh
set -eu
dir=${1:?Specify the smoke bundle}
shift
exec qemu-system-x86_64 -machine q35 -cpu max -smp 2 -m 1400 -accel tcg \
    -nic none -no-reboot -vga none -device virtio-gpu-pci,xres=1440,yres=900 \
    -device virtio-keyboard-pci -device virtio-mouse-pci \
    -drive "file=$dir/system.sqfs,if=virtio,readonly=on,format=raw" \
    -kernel "$dir/kernel" -initrd "$dir/initrd" -append 'console=ttyS0 panic=2' \
    -serial stdio "$@"

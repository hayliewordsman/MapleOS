#!/usr/bin/env bash
set -eu
arch=${1:?expected x86_64 or aarch64}
iso="out/MapleOS-0.1-dev-$arch.iso"
case "$arch" in
    x86_64)
        args=(-machine pc -cdrom "$iso" -boot d)
        ;;
    aarch64)
        firmware=${ARM_FIRMWARE:-/usr/share/qemu-efi-aarch64/QEMU_EFI.fd}
        args=(-machine virt -cpu cortex-a72 -bios "$firmware"
              -device virtio-scsi-pci -device scsi-cd,drive=cd
              -drive "if=none,id=cd,media=cdrom,readonly=on,file=$iso,format=raw")
        ;;
    *) echo 'Supported targets are x86_64 and aarch64' >&2; exit 2 ;;
esac
exec "qemu-system-$arch" "${args[@]}" -accel tcg -m 768 -nic none \
    -display none -monitor none -serial stdio -no-reboot

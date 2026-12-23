# MapleOS 0.2 graphical development image

This local x86-64 experiment boots the Qt Quick shell in a disposable Alpine
Linux VM. It uses the Linux framebuffer, software rendering and emulated PS/2
input. The session runs as root in RAM. Leave networking disabled and avoid
mounting host storage. Closing the VM discards the note and sample Hub state.

## Build and boot

Start with the [0.1 x86-64 ISO and checksum](../../docs/images.md) in
`out/`. On an x86-64 Linux host with Docker and QEMU, run the following from
the repository root.

```sh
docker run --rm -v "$PWD:/src:ro" -v "$PWD/out:/job" alpine:3.23.8 sh -ec '
  apk add --no-cache qt6-qtdeclarative qt6-qtsvg linux-virt cpio xorriso
  sh /src/image/graphical/build.sh
'
(cd out && sha256sum -c MapleOS-0.2-dev-x86_64.iso.sha256)
qemu-system-x86_64 -machine pc -cpu max -m 1536 -vga std -nic none \
  -boot d -cdrom out/MapleOS-0.2-dev-x86_64.iso -serial stdio -no-reboot
```

The builder checks the base ISO, reuses its boot loaders, and replaces the
kernel and initramfs with a matching set from Alpine 3.23. The package
repository can change. The tested build used linux-virt 6.18.70 and Qt 6.10.3.
Qt's temporary qmlscene launcher prints a deprecation warning on the serial
console. A dedicated session launcher is planned.

The BIOS boot test should show Hub beside “Field notes” at 1440 × 900.
Press Esc to dismiss Hub, then Ctrl+Shift+H to open it again. Click the
status icons for Control Center. Use the [resizable preview](../../docs/shell.md)
for phone and tablet layouts. The 0.1 ARM64 image remains console-only.

This is a local development build. Fedora Atomic, a compositor, live providers,
storage and Android integration remain separate milestones. Review the runtime
licences and source distribution requirements before publishing any ISO.

## Maple Keys setup in QEMU

Add `-e MAPLE_PROFILE=keys` to the Docker command immediately after
`docker run --rm` and use `MapleOS-0.2-keys-x86_64.iso` for the checksum and
boot commands. This leaves the generic ISO intact. The Keys build passes
`maple.profile=keys` to init, uses 2× scaling and requests 720 × 720 pixels
from the emulated display. The native preview instead targets 716 × 720.

Use Tab and Space to select a button, arrow keys and Enter to choose an action,
then Continue. The VM has no fingerprint hardware or physical navigation strip.
Preferences last for the RAM session. Every cold boot presents first run.
See the [input contract and test procedure](../../docs/keyboard.md).

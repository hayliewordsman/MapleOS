# MapleOS 0.3 development session

Run the same shell in an offline QEMU guest on ARM64 or x86-64. These are
local Linux direct-boot bundles. The Alpine 3.23 base runs Cage, seatd and
Qt Quick with software rendering. The UI runs as UID 1000. Hub, calls and
replies still use example data. The prototype has no live accounts, Android
runtime, phone drivers or network interface.

## First boot

Use a Linux host with GNU Make, Python 3.10+, Docker, e2fsprogs (mkfs.ext4
on PATH) and QEMU system emulation for the target. Include the GUI backend,
virtio GPU and input devices. Allow 2 GiB for temporary builder storage
and about 1.1 GiB of guest RAM. From the repo root, run the following.

```sh
export ARCH=aarch64  # or x86_64
make session-image
make session-activate
make session-run
```

If you already have the trusted local build in `out/releases/$ARCH/0.3-dev`,
skip the first make command. Use a unique VERSION for each new build.
The builder pins Alpine 3.23.8, but package updates can change its output.
Do a source and licence review before distributing images.

Press Esc to focus Notes. Edit the text or checklist. **Ctrl+Shift+Q** flushes
the current draft, exits the shell and powers off the VM. Wait for the guest
to finish. Closing QEMU abruptly can lose changes. A warning about the
deprecated qmlscene launcher is expected. XWayland is absent by design.

Use `make session-run PROFILE=keys` for the small display and first-run shortcut
picker. This profile requests 716 × 720 at 2× scaling. The choice is per home
disk. The Wayland guest has a standard virtual keyboard. Physical shortcut
translation and fingerprint hardware still require a device integration.
See the [input contract](../../docs/keyboard.md) for the separate input tests.

## Try an update and undo it

After shutting down the first session, build and select a second bundle.

```sh
make session-image VERSION=0.3-test
make session-activate VERSION=0.3-test
make session-run
# After checking the note and shutting down with Ctrl+Shift+Q
make session-rollback
make session-run
```

The host checks SHA-256 sums, architecture and release label. It stores the
current and previous manifest digests in one atomically replaced file in
`out/state/$ARCH`. A lock prevents simultaneous use. Each launch rechecks
the selected files. This detects corruption. Only use trusted local builds,
as the manifests are unsigned. Keep both release directories for rollback.
There is no automatic boot health check, network updater or Fedora deployment
manager yet.

## Recovery and storage

`make session-recovery PROFILE=keys` starts the selected system with a
temporary home in RAM. The data disk is disconnected. Quit to discard changes.
If an image fails validation, select a known good release or roll back first.

The first regular launch creates a sparse 128 MiB ext4 image at
`out/state/$ARCH/home.img`. The guest requires the expected disk serial
and volume marker. An unrecognized disk stops the boot without formatting.
Back up the image with the VM stopped. It contains **unencrypted** user data
and is shared by both profiles for that architecture. Rollback changes only
the system. It cannot undo a data migration. The two architectures have
independent home disks.

The note library, active note, cursor positions and original checklist are saved in the guest's
`~/.config/MapleOS/notes.ini` after 400 ms of inactivity or on the quit
shortcut. Undo history and Hub activity are temporary. The standalone preview
does not save notes. Keep real private information out of this experiment.

## Verification

Run `make test` for layout and deployment checks. Use PySide6 Essentials
6.9.3 for `python3 tests/session.py`, which checks draft state across three
processes. For a VM check on each architecture, append a unique line, reboot
on the second build and again after rollback. Verify the line remains, then
boot recovery and check that the private line is absent. The serial log
identifies the release, storage mode, UID and draft restoration without
printing the text. For automation, `python3 image/session/vm.py --arch "$ARCH"
run --headless` exposes the QEMU monitor at `out/state/$ARCH/monitor.sock`.

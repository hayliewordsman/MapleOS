# maplOS 1.0.0-beta.5 development session

This experiment runs Qt Quick on Sway. Each desktop Notes window is a genuine
Wayland top-level in the same process as the shell. The compositor handles
movement, resize, focus and output assignment. Qt reparents the existing editor
when the phone gains or loses a monitor. This keeps the document, cursor,
selection and undo stack alive. On the handset, the shell switches to Overview
while the external window is open. On a fresh desktop, Notes stays closed until opened.

The installed image builds Sway 1.11 with the [work area patch](sway/workarea.patch)
and [geometry rules](sway/workarea.c). The pinned source archive is verified
in a disposable Fedora stage. The Sway licence ships with the binary.
The installed session reserves 48 logical pixels above applications and
110 below for the bars on desktop and tablet. The desktop canvas remains
tiled. Application windows and transient dialogs float. On these displays
maximize and full-screen requests use the work area. Oversized clients
that cannot resize can be clipped. The phone, greeter and secure lock
screen have separate display requirements. An external host with only
stock Sway does not include the compositor changes.

Sway supports virtual output hotplug. See the
[architecture notes](../../docs/architecture.md) for the criteria for modifying
Sway. The session supports
one primary output and one external display. Set MAPLE_HANDSET to the phone
connector name if the primary display is ambiguous. The built-in display uses phone navigation below a 600 logical pixel
short edge. Larger built-in displays select tablet controls with a touchscreen
and desktop controls otherwise. See the [tablet profile](../../docs/shell.md#tablet)
for overrides. A secondary output of at least 800 × 480 gets a desktop.
Physical touchscreen mapping still needs hardware tests. The two shell surfaces
share a live [Hub and Thunderbird bridge](../../docs/mail.md). Set `MAPL_FORM_FACTOR=keys` for
the [Sym-only profile](../../docs/keyboard.md#sym-in-the-sway-session).
The typing device mapping is provisional. Fingerprint enrollment is pending.

[Notes](../../docs/notes.md) keeps a local library and imports document text
as new notes. [mapl office](../../office/README.md) includes a Qt Quick draft
editor and launches the full LibreOffice modules. The bootc recipe installs
the suite. On an existing Linux host install all six modules, GTK 3 integration
and the database drivers separately. Quick draft also works without LibreOffice.

Run `make keyboard-test` to exercise the [touch keyboard](../../docs/shell.md#touch-keyboard)
and edge gestures over an independent Qt Wayland client. Run `make fields-test`
for an independent GTK 3 client, private fields, language switching and
simulated hardware detection. Both need Sway with input-method-v2,
text-input-v3 and virtual-keyboard-v1. The helper runs under
/usr/bin/python3 and needs PyGObject, GTK 3, GTK Layer Shell with introspection,
wtype and a colour emoji font. Fedora image dependencies are in Containerfile.
Run `make sym-test` for the mapl keys panel. Run `make tablet-test` for synthetic touch, page swipes, category selection,
window restoration and landscape and portrait splits. Run `make docking-test`
for the desktop focus, window, app and hotplug checks. These tests run isolated Sway
sessions with virtual displays.

Run `make apps-test` to check Hub, Files, Office, Settings, Music and Terminal
on virtual displays. The test requires dbus-run-session, gdbus, PyGObject,
VTE 2.91 and the keyboard test dependencies. The session uses GTK 3 for
Terminal, GIO for file associations and a private per-user SQLite database
for Hub. The image recipe supplies Thunderbird and ModemManager. See the [review matrix](../../docs/0.7.2.md).

[mapl Fonts](../../docs/beta3/README.md) uses Qt Quick and Fontconfig.
For manual session archive installs, run `update-desktop-database` on the
installed applications directory so other apps can find the font viewer.

## Build and test

Run `make session-build` with GNU tar, coreutils, Python 3.10+, GNU Make
and a C++17 compiler. This checks policy, deployment fixtures and task groups,
then produces `out/maplOS-session-1.0.0-beta.5.tar.gz` and its SHA-256 checksum. The archive
contains a staged /usr tree. It requires an existing Linux environment and
has no kernel, bootloader, runtime libraries, Wine adapter or Android image.

The 0.5.1 tests ran in a headless Sway 1.10.1 session with PySide6 6.9.3.
Install matching PySide6 Essentials and Addons for Qt Quick, Qt Multimedia
and Qt Test, plus Qt Wayland, Qt SVG and a working media backend.

- Run `make music-test` to decode generated WAV tracks and check pause, seek,
  previous and automatic advance even without speakers. Open Music and choose
  a local folder to play tracks in filename order. The player remembers the
  folder, Favourites filter, track and playhead. It shares one queue with Control Centre across display changes.
- Use Super+Tab for Overview. The Dock groups external windows by application
  ID and offers the full list in Overview. A matching desktop entry and
  GLib's gio launcher are needed to relaunch pinned apps.
- See the [Wine frame](../../experiments/wine/README.md) and
  [Android lab](../../docs/android.md) for separate compatibility tests.

See the [0.8 development review](../../docs/0.8.md) for the account, market,
browser and channel tests. Mail requires stock Thunderbird 140 or later with the packaged Hub extension. The optional App
Market installation route requires Flatpak and network access.

## Repeat the docking test

On a Linux desktop with Sway, Python 3, the Qt modules above,
Qt Wayland and coreutils, run the following as a regular user from the repo.
Install grim for optional screen capture.

```sh
make docking-test
# Optional captures
mkdir -p out/docking
MAPLE_CAPTURES="$PWD/out/docking" make docking-test
```

The test starts an isolated headless compositor with its own home, runtime
directory and settings. It appends a sentence in Notes and selects “sunset”.
It attaches and unplugs a virtual monitor twice, checks the Sway window tree,
edits and undoes on the monitor, and verifies the original selection, cursor,
focus and undo history on the handset. It then switches to desktop dimensions
and checks minimize, restore and the exact geometry of snapped Notes and
Files windows. It also checks Music continuity and
the discovery, hiding, restoration and closure of an external Qt window. The test never uses your existing Sway socket.

## Fedora bootc image recipe

```sh
make atomic-image
```

This uses Podman and the official Fedora 44 bootc base for the host architecture.
The image starts greetd with a graphical login and a PAM-authenticated Sway
session. It includes no default user or autologin. On a working seat,
`/usr/share/mapleos/start-session` also launches the session for a signed-in
user. Super+L invokes swaylock. Super+Shift+E exits Sway.

The archive from `make session-build` contains the session only. It requires
swaylock and the host login infrastructure. The image includes greetd,
NetworkManager, BlueZ, WirePlumber and brightnessctl. See the
[Fedora validation guide](../../docs/fedora-validation.md) for installer
builds, deployment tests, account setup and remaining release checks.

## Direct kernel boot test

This separate x86-64 smoke test uses the Fedora kernel and a read-only root
with session data in memory by default. It bypasses the installed bootloader, systemd
startup and OSTree deployment selection. It does not test a bootc upgrade.
Use an extracted trusted Fedora image with its kernel, modules and the files
from the Containerfile. Make sure the extraction directory contains only the
target filesystem, with no host mounts. From the repo on an x86-64 host
with Docker and QEMU, set FEDORA_ROOT to its absolute path.

```sh
mkdir -p out/fedora-test
docker run --rm -v "$PWD:/src:ro" -v "${FEDORA_ROOT:?}:/fedora:ro" \
  -v "$PWD/out/fedora-test:/out" alpine:3.23.8 sh -ec '
    apk add --no-cache squashfs-tools
    sh /src/image/atomic/smoke/build.sh /fedora /out
  '
(cd out/fedora-test && sha256sum -c SHA256SUMS)
sh image/atomic/smoke/run.sh out/fedora-test
```

Allow several GiB of temporary storage. The VM uses software rendering and
has no network card. Quit with Super+Shift+E.

### 0.6 persistence experiment

With e2fsprogs installed on the host, run the interactive check below. It
creates a temporary 128 MiB ext4 disk, boots twice and removes the disk on
exit. Enter a unique line in Notes on the first boot, allow autosave to run
and quit. Verify the same text and insertion point on the second boot.
Each start checks the bundle against its checksum manifest. Use a trusted
bundle as this only checks for corruption.

```sh
sh image/atomic/smoke/persistence.sh out/fedora-test
```

For multiple builds, pass `MAPL_TEST_HOME` to `smoke/run.sh` with the path
to a dedicated disposable ext4 disk image. QEMU writes to that image. The
guest mounts it at /var/home and assigns the test account UID 1000.
Do not point this option at a personal disk or use the image concurrently.

The 0.5.1 shell restored a Notes edit on Fedora 44 x86-64 in QEMU, including
after rebuilding the read-only root. The staged root passed 14 bootc lint
checks with one skipped and warnings for runtime files, logs and missing
tmpfiles entries. Resolve those in the image pipeline before production distribution.
Device commands were tested with simulated responses. Physical device validation is still needed.

## Verification scope

The earlier 0.4 development run used an extracted Fedora 44 x86-64 bootc base, version
44.20261223.0, with Sway 1.11 and PySide6 6.10.2. The staged root passed
17 bootc lint checks with one skipped. The direct kernel test booted
7.3.10-200.fc44.x86_64 and ran the UI as UID 1000. The dual-output tests
ran separately in Fedora userspace with a headless compositor.
See the validation guide for current Fedora results.
The 0.3 VM release switcher is specific to the Alpine prototype.

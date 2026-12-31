<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/maplOS-on-dark.svg">
  <img alt="maplOS" src="docs/brand/maplOS-on-light.svg" width="220">
</picture>

maplOS is a Linux operating system project for phones, tablets and desktops.
The initial 1.0 release targets enthusiasts on their own PCs, compatible ARM64 systems,
VMs and VPSs. Future first-party hardware targets ARM64. See the [hardware roadmap](docs/roadmap.md#hardware-direction).

The v2 continuity goal is to edit a note on a phone, keep editing on
a docked monitor, then unplug and keep the same cursor position and undo history.

**[1.0 Beta 7](docs/release.md)** adds confirmed Restart and Power Off actions to the local desktop logo menu. Settings categories keep their padding on small screens and scroll with keyboard focus.

**[1.0 Beta 6](https://github.com/hayliewordsman/MapleOS/releases/tag/v1.0.0-beta.6)** adds [independent remote desktops](docs/remote-desktop.md), native administrator prompt themes and [Android startup checks](docs/android.md). Calls appears on phone layouts only.

**[1.0 Beta 5](https://github.com/hayliewordsman/MapleOS/releases/tag/v1.0.0-beta.5)** adds a themed browser, mapl office branding and window controls, the original Thunderbird icon, a scrollable Dock and [Ethernet setup for offline VPSs](docs/contabo.md#beta-5-ethernet-setup).

**[1.0 Beta 4](https://github.com/hayliewordsman/MapleOS/releases/tag/v1.0.0-beta.4)** adds graphical sign-in, protected desktop bars and signed updates.

**[1.0 Beta 3](docs/beta3/README.md)** adds a native TTF and OTF installer. See the [Beta 2 upgrade guide](docs/beta3/upgrade.md).

**[1.0 Beta 2](https://github.com/hayliewordsman/MapleOS/releases/tag/v1.0.0-beta.2)** adds interactive disk confirmation, local administrator setup and a branded installer. See the [installer screenshots](docs/beta2/README.md).

**[1.0 Beta 1](docs/beta1.md)** focuses on desktop testing, recovery and
[installing signed updates](docs/updates.md). Beta 1 shipped without public OTA delivery.

**[1.0.0 alpha](docs/roadmap.md#10-alpha--installer-recovery-and-integration)** combines the planned 0.9 qualification work with [local recovery](docs/updates.md)
and [Android stores](docs/android.md). These changes are separate from the 0.8 installer.

**[0.8.0 alpha](docs/0.8.md)** adds [Thunderbird and Hub](docs/mail.md),
a Firefox profile, App Market and [System Update](docs/updates.md).

**0.7.1** adds the [touch keyboard](docs/shell.md#touch-keyboard),
edge gestures and a touch-first tablet workspace. On [mapl keys](docs/keyboard.md#sym-in-the-sway-session),
Sym opens a compact symbols and emoji panel. A future ARM64 desktop
target is the [Orange Pi 5 Max](docs/compute.md).

Open **Office** in the live session for
[mapl office](office/README.md). It launches six LibreOffice modules and
includes Quick draft for simple offline writing across displays. In [Notes](docs/notes.md), create and
search multiple drafts, import plain text from local documents and export
an OpenDocument copy. The [0.6 source tag](https://github.com/hayliewordsman/MapleOS/tree/v0.6)
remains available.

The [**0.6** milestone](docs/fedora-validation.md) includes PAM login,
screen locking, session recovery and installers for both architectures.
Settings → About reports the same version as the session archive.
The default theme is **dark mapl**. Choose **light mapl** in Settings → Appearance.
The desktop includes a context menu, Sway window snapping and a read-only Files preview.
The [native app roadmap](docs/roadmap.md#061--native-apps) starts with **0.6.1**
and continues with the first **mapl office** integration in 0.7.
The [v2 roadmap](docs/roadmap.md#v2--touch-tablets-and-phones) covers
touch devices, mapl keys, mapl leaf and mobile document editing.

The 0.5 series includes a live Dock and Overview, native local Music and an
[experimental rounded Wine frame](experiments/wine/README.md). The
[roadmap to 1.0 beta](docs/roadmap.md) tracks working features, remaining
Android tests and hardware requirements.

## Try maplOS

> [!CAUTION]
> **Older media only — 0.8 Alpha, 1.0 Alpha and 1.0 Beta 1. Do not boot these ISOs on a computer or VPS with disks you need.**
> The installer can automatically erase and partition attached disks without asking, then reboot. Its configuration locks root and does not create a user. You may be unable to sign in. Earlier instructions describing interactive disk selection and account setup were incorrect.
>
> Use only a disposable VM with one new blank virtual disk, no physical disk passthrough and no other disks attached. Detach the ISO before the next boot. If installation has already started, do not run it again. Use your provider’s rescue console and backups for recovery.


For Beta 1 sign-in problems, see the [recovery and reinstall notes](docs/beta2/README.md).
Public OTA delivery is disabled. See the [Contabo testing guide](docs/contabo.md) for local upgrades.

- Open Settings from Apps or the gear in Control Centre. Search for a
  setting, right-click a quick control or hold it on a touch screen.
  Settings → About maplOS → Open source acknowledgements identifies the
  Fedora base. Open Thunderbird to add a mail account.
  The desktop logo opens system actions. Dock → Apps opens the launcher.
- [Build the 1.0 beta development session](image/atomic/README.md).
  Run `make session-build` for the session archive. Use `make docking-test`
  to move Notes between a virtual phone and monitor
  and verify the selection and undo stack after two disconnections.
- [Run the 0.3 Wayland session](image/session/README.md) on ARM64 or x86-64
  in QEMU. Edit a note, switch builds and roll back with a separate home disk.
  The Keys profile starts at shortcut setup.
- [Boot the 0.1 x86-64 or ARM64 ISO](docs/images.md) in QEMU. Each image starts
  a temporary Linux console and tests the shell layout policy on the guest CPU.
- [Try the interactive Hub preview](docs/shell.md) on a Qt desktop. Open Hub
  from the phone toolbar or swipe right from Overview. In Notes, swipe up
  from the handle to return to Overview and restore the tabs. Swipe down
  from the top edge for Control Centre. On larger screens, use Overview to
  switch windows and Hub for notifications. Right-click a closed Hub to
  peek. The Dock grid opens Apps. All notifications use sample data.
- [Build the 0.2 graphical development image](image/graphical/README.md)
  to boot the same Qt shell in a disposable x86-64 QEMU guest.

![maplOS Hub beside Notes](docs/screenshots/hub-desktop.png)

The Qt preview runs separately from the console ISOs. A full Fedora Atomic
desktop, real inbox providers, integrated Android and Windows runtimes and
physical phone support are planned.

## Run the display policy and deployment tests

On Linux with GNU Make, Python 3.10+ and a C++17 compiler, run the following from the repository root.

```sh
make test
```

The tests use simulated displays and small release fixtures. You can run them without Qt, a compositor,
a physical dock or administrator privileges.

## Start here

- [Shell policy](shell/presentation.hpp) chooses a layout for one display.
- [Test cases](tests/presentation.cpp) cover docking, rotation, size boundaries and manual overrides.
- [Architecture and milestones](docs/architecture.md) describe the proposed platform and the first hardware tests.
- [App compatibility](docs/compatibility.md) prioritizes windowed Android apps and tracks Windows program support, including a 7-Zip experiment.
- [Android integration](docs/android.md) covers Waydroid, microG, Aurora Store and F-Droid.

When changing a layout rule, add a test with the logical dimensions, input
capabilities and expected result. Keep platform-specific hardware detection
outside the policy so the same cases can run on both CPU architectures.

## Licensing

The project has yet to select a license. Third-party projects mentioned in
the design documents retain their own licenses.

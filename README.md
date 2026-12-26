<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/maplOS-on-dark.svg">
  <img alt="maplOS" src="docs/brand/maplOS-on-light.svg" width="220">
</picture>

maplOS is a Linux operating system project for phones, tablets and desktops.
All first-party hardware targets ARM64. We also build an x86-64 installer for
people using their own compatible PCs. See the [hardware roadmap](docs/roadmap.md#hardware-direction).

The first continuity goal is to edit a note on a phone, keep editing on
a docked monitor, then unplug and keep the same cursor position and undo history.

**[0.7.2-dev](docs/0.7.2.md)** combines the remaining 0.7 milestones for review.

**0.7.1** adds the [touch keyboard](docs/shell.md#touch-keyboard),
edge gestures and a touch-first tablet workspace. On [mapl keys](docs/keyboard.md#sym-in-the-sway-session),
Sym opens a compact symbols and emoji panel. The first ARM64 desktop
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
The phone beta requires editing and saving documents while undocked.

The 0.5 series includes a live Dock and Overview, native local Music and an
[experimental rounded Wine frame](experiments/wine/README.md). The
[roadmap to 1.0 beta](docs/roadmap.md) tracks working features, remaining
Android tests and hardware requirements.

## Try maplOS

The [maplOS 0.6 installer candidates](docs/fedora-validation.md) are for
disposable test VMs. They use Anaconda with mapl artwork and a text
login through greetd. There is [no public update channel in 0.6](docs/updates.md).
Use a fresh VM to try a newer build. Keep backups outside the VM.

- Open Settings from Apps or the gear in Control Center. Search for a
  setting, right-click a quick control or hold it on a touch screen.
  Settings → About maplOS → Open source acknowledgements identifies the
  Fedora base. Accounts, application inventory, storage and updates are
  currently informational.
- [Build the 0.7 development session](image/atomic/README.md).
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
  from the top edge for Control Center. On larger screens, use Overview to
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

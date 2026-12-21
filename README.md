# MapleOS

MapleOS is a Linux operating system project for phones, tablets and desktops on
x86-64 and ARM64. The first goal is to edit a note on a phone, keep editing on
a docked monitor, then unplug and keep the same cursor position and undo history.

## Try MapleOS 0.1 dev

- [Boot the x86-64 or ARM64 ISO](docs/images.md) in QEMU. Each image starts
  a temporary Linux console and tests the shell layout policy on the guest CPU.
- [Try the interactive Hub preview](docs/shell.md) on a Qt desktop. Open Hub
  with a mouse, keyboard or an up-and-right swipe. Pin it beside a note on wide
  screens. The preview uses sample data and the default dark maple palette.

![MapleOS Hub beside Notes](docs/screenshots/hub-desktop.png)

The Qt preview runs separately from the console ISOs. A full Fedora Atomic
desktop, real inbox providers, Android support and physical phone support are
planned.

## Run the display policy tests

On Linux with GNU Make and a C++17 compiler, run the following from the repository root.

```sh
make test
```

The tests use simulated displays. You can run them without Qt, a compositor,
a physical dock or administrator privileges.

## Start here

- [Shell policy](shell/presentation.hpp) chooses a layout for one display.
- [Test cases](tests/presentation.cpp) cover docking, rotation, size boundaries and manual overrides.
- [Architecture and milestones](docs/architecture.md) describe the proposed platform and the first hardware tests.
- [Android integration](docs/android.md) covers Waydroid, microG, Aurora Store and F-Droid.

When changing a layout rule, add a test with the logical dimensions, input
capabilities and expected result. Keep platform-specific hardware detection
outside the policy so the same cases can run on both CPU architectures.

## Licensing

The project has yet to select a license. Third-party projects mentioned in
the design documents retain their own licenses.

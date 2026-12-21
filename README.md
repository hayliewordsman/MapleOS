# MapleOS

MapleOS is a Linux operating system project for phones, tablets and desktops on
x86-64 and ARM64. The first goal is to edit a note on a phone, keep editing on
a docked monitor, then unplug and keep the same cursor position and undo history.

**Status** — Early prototype. The repository contains a C++ policy for selecting
a layout per display and tests for that policy. Bootable images, the graphical
shell and Android support are planned.

## Run the tests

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

# mapl keys input and first run

The [Keys session](../shell/MapleKeys.qml) has two assignable buttons. Each
starts Off and can stay Off. The centre sensor is reserved for fingerprint
capture. It has no Home, tap, double tap, hold, wake shortcut or swipe action.
A successful biometric check may authenticate the user. It must never activate
a shell shortcut or synthesize input. The prototype has no biometric driver
or enrollment service.

| First run | Example choices |
| --- | --- |
| ![Setup](keys/setup.png) | ![Hub and Notes](keys/example.png) |

Select Triangle or Square, choose an action and select Continue. Choices include
Hub, Overview, Apps, Notes, Control Center, Messages, Mail, Calendar, Calls
and Off. Messages, Mail, Calendar and Calls open filtered Hub views. The keys
can share an action. A hold never repeats an action. Back is a gesture and
Overview replaces Recents. Neither physical button is reserved for navigation.

Open Settings and choose Keyboard shortcuts to change assignments. The keyboard icon in Control Center also opens this editor. Save
applies the draft. Cancel preserves both previous assignments. On a persistent
account, settings live in `$XDG_CONFIG_HOME/MapleOS/shortcuts.ini` (normally
`~/.config/MapleOS/shortcuts.ini`). Only action IDs and setup completion are
stored. The generic preview and external keyboards do not trigger setup.

## Sym in the Sway session

Set `MAPL_FORM_FACTOR=keys` in the session environment for mapl keys.
Use the physical keyboard to type. Press **Sym** in an editor to open
three pages of symbols and two pages of emoji. Pick a character to insert
it at the cursor. Press **Sym** again or tap the down arrow to close.
The Keys profile suppresses automatic keyboards, QWERTY, suggestions, numeric
keypads and the on-screen keyboard launchers. The Keyboard shortcuts control
still edits the Triangle and Square assignments.

The provisional board contract uses Linux `KEY_F24` (evdev 194) on the
`Maple Keys keyboard` typing device. The Sway binding only applies to
that device and ignores key repeat. The code is a test convention pending
an ODM trace. Set `MAPL_SYM_EVDEV` to the verified decimal Linux keycode
and `MAPL_SYM_DEVICE` to the exact typing device identifier from
`swaymsg -t get_inputs` if the board uses different values. The session
adds the XKB offset of eight. Never bind the navigation or biometric
device for Sym.

Run `make sym-test` to test the isolated Sway profile. The test sends
simulated Sym events and inserts characters in Notes and an independent
Wayland client. The standalone Qt setup preview below covers first-run
shortcuts. Physical wiring, key repeat, suspend and lock-screen isolation
still require a board.

## Exercise the session

After installing [the Qt preview dependencies](shell.md), run the following
from the repository root on a Linux desktop.

```sh
build/qt/bin/pyside6-qml shell/MapleKeys.qml
build/qt/bin/python tests/keys.py
```

The shell receives F29 and F30 as internal Triangle and Square shortcuts.
The Linux tests feed two simulated devices directly into Qt's evdev plugin
using pipes. The pipes lack keyboard LED support, so a query warning is
expected. Tests run in a temporary configuration directory and never read
the host's input devices. See the [graphical VM instructions](../image/graphical/README.md)
for a bootable setup preview.

## ODM input contract

These are proposed board requirements. The Titan Pocket image establishes
physical placement only. Confirm codes and wiring on the ODM sample.

* Expose the two adjacent buttons on a separate Linux input node named
  `Maple Keys navigation`. Triangle emits `KEY_BACK` (158) and Square emits
  `KEY_APPSELECT` (580). The [strip map](../image/graphical/strip-keymap.sh)
  admits only those two codes on that device. Home, Homepage, mouse clicks
  and other events from this node are discarded before Qt dispatch.
* Expose typing and touch separately as `Maple Keys keyboard` and
  `Maple Keys touchscreen`. Preserve normal Home on typing keyboards. Never
  duplicate navigation or sensor presses on these devices.
* Disable fingerprint navigation and key emulation in firmware and the
  sensor driver. Route the scanner only to the biometric service. A shared
  sensor and keyboard node needs driver separation or verified scancodes
  before hardware enablement. Do not ignore Home globally.
* The input test uses dedicated evdev readers. The Sway
  session must enforce the same per-device isolation before client dispatch,
  including on the lock screen and for Android apps. Verify the built-in
  device path against the board description when integrating that session.

On hardware, record the board and firmware revision. Verify tap, hold,
double tap, swipe, failed authentication and successful authentication on
the scanner produce no keyboard, pointer or navigation events. Test the
two buttons independently with keys Off, after reassignment, after suspend,
and after restarting. Confirm the keyboard, gestures and scanner still work
together and external Home keeps moving the text cursor.

## Proposed keyboard pointer test

Ask the ODM for the keyboard controller specification, Linux driver and a
sample input trace from a finger moving horizontally, vertically and diagonally
across the keycaps. Check whether Linux receives continuous X/Y positions or
relative motion. Scroll events or predefined swipe directions alone cannot
provide free pointer movement. Confirm how contact starts and ends and whether
the controller reports taps separately from physical key presses.

If the keyboard supports it, expose the touch surface separately from typing
and the fingerprint scanner. Test libinput recognition, pointer precision on
the external monitor, click and drag, and rejection of accidental touches while
typing. Verify that the phone touchscreen still controls its own screen and
that unplugging the monitor restores handheld behavior. Keep the scanner
exclusively for authentication.

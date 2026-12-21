# MapleOS architecture

## One session across displays

KWin would manage Wayland windows and physical outputs. A Qt 6 and QML shell
would render controls on each output. Applications built with Kirigami would
adapt to their window size, even in a narrow desktop window.

The [prototype policy](../shell/presentation.hpp) takes logical dimensions
after scaling, whether the output supports touch and an optional user choice.
The user choice takes priority. Otherwise a non-touch display uses desktop
controls. A touch display uses mobile controls when its shorter edge is below
600 logical pixels and tablet controls at 600 or above.

This provisional threshold keeps rotation from turning a phone into a tablet.
A touchscreen laptop currently needs a desktop override. Test keyboard
attachment, hinge posture and touch monitors before refining the heuristic.
Do not treat a keyboard plugged into a dock as a global mode switch.

## Proposed system

| Area | Starting point | First verification |
| --- | --- | --- |
| Base | Fedora Atomic with OSTree deployments | Boot and roll back a development image on each CPU architecture |
| Graphics | Linux DRM/KMS, Mesa, Wayland and KWin | Hot-plug a second display with different scaling |
| Shell | Qt 6, QML and Kirigami | Show two layouts simultaneously and preserve focus |
| Native apps | Flatpak and desktop portals | Open a user-selected file and deny access to unrelated files |
| Mobile | ModemManager, NetworkManager and PipeWire | Verify suspend, call wake-up and audio routing on a reference phone |
| Android | [Optional Waydroid environment](android.md) | Install and launch an app from the shell on ARM64 |

## Milestones

1. **Simulated outputs.** Run the policy tests on x86-64 and ARM64. The current
   GitHub Actions workflow targets x86-64. Record ARM64 results separately.
2. **Nested session.** Connect the policy to a Qt shell running inside a nested
   Wayland compositor. Type in a notes window, move it between outputs, then
   remove the external output. Verify the same process, text, selection and
   undo history survive. Test a manual override on just one output.
3. **Boot and recovery.** Build images for an x86-64 VM and an ARM64 VM.
   Verify boot, an update and rollback with user data intact. Select a phone
   with working external display support before the physical docking test.
4. **Hardware and Android.** Repeat the notes test with a physical dock.
   Run the Android acceptance tests and compare idle power consumption with
   the runtime enabled and disabled.

A successful VM boot says little about a phone's modem, GPU, camera or standby
power. Record the device model, firmware, kernel and image revision for each
hardware result.

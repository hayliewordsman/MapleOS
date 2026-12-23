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

The [shell roadmap](shell.md) covers the dark maple theme, gesture navigation,
pointer and keyboard equivalents, and the unified Hub.

The [Maple Keys input contract](keyboard.md) separates fingerprint capture,
programmable buttons and typing.

## 0.4 window management

The [Fedora prototype](../image/atomic/README.md) runs a shared Qt editor on
a phone shell and a Sway-managed desktop window. Qt reports display changes
and Sway IPC places the windows. The Fedora direct-boot VM and two-output
userspace tests are separate. The planned KWin backend and installed bootc
deployment tests remain open.

## 0.3 VM session

The [0.3 prototype](../image/session/README.md) boots an unprivileged
Wayland client on a single virtual display on both architectures. Cage manages
the QML window. The app windows inside it are simulated. A host tool selects
a checked kernel, initramfs and read-only SquashFS root as a unit. An optional
ext4 disk keeps the draft and Keys settings across deployments. This exercises
a local rollback workflow. Fedora deployment integration, real window management
and moving an app between outputs remain open.

## Proposed system

| Area | Starting point | First verification |
| --- | --- | --- |
| Base | Fedora Atomic with OSTree deployments | Boot and roll back a development image on each CPU architecture |
| Graphics | Linux DRM/KMS, Mesa, Wayland and KWin | Hot-plug a second display with different scaling |
| Shell | Qt 6, QML and Kirigami | Show two layouts simultaneously and preserve focus |
| Native apps | Flatpak and desktop portals | Open a user-selected file and deny access to unrelated files |
| Mobile | ModemManager, NetworkManager and PipeWire | Verify suspend, call wake-up and audio routing on a reference phone |
| Android | [Optional Waydroid environment](android.md) | Install and launch an app from the shell on ARM64 |

## Why Fedora Atomic

[Fedora Kinoite](https://fedoraproject.org/atomic-desktops/kinoite/) is the
first candidate for the full desktop because it integrates KDE Plasma, KWin
and Qt. The [0.1 boot test](images.md) uses lightweight Alpine VM components.
That work verifies CPU and console bring-up. Fedora deployment is a separate
milestone.

With a conventional rpm-ostree deployment, the running system uses a read-only
`/usr`. An update stages a new bootable tree. Reboot to switch trees and retain
the previous deployment for recovery. Local configuration in `/etc` is merged
across upgrades. Mutable state under `/var`, including home directories, is
shared across deployments. Maintain backups and test data migrations in both
directions. Booting the older system cannot reverse a broken database migration.

- Keep the compositor, MapleOS shell, input stack, firmware and critical
  services in a tested base. Compare a custom OSTree compose with a bootc
  image build before selecting the distribution pipeline.
- Ship independent GUI apps as Flatpaks. Use Toolbx for developer toolchains.
  Reserve package layering for host integrations that genuinely require it.
- Test Waydroid's Binder requirements and SELinux policy on the host. Plan
  Android security updates and app data recovery separately.

See Fedora's [OSTree architecture guide](https://docs.fedoraproject.org/en-US/fedora-silverblue/technical-information/)
for filesystem layout and [update and rollback guide](https://docs.fedoraproject.org/en-US/fedora-silverblue/updates-upgrades-rollbacks/)
for deployment behaviour shared by the Atomic desktops.

## Milestones

1. **Development images and preview.** Boot both VM targets and run the
   policy checks inside each guest. Exercise the standalone Qt Hub preview
   with a pointer, simulated touch and keyboard.
2. **Nested session.** Connect the policy to a Qt shell running inside a nested
   Wayland compositor. Type in a notes window, open Hub, move the window
   between outputs, then remove the external output. Verify the same process,
   text, selection and undo history survive. Test a manual override on one output.
3. **Fedora deployment and recovery.** Build a desktop image for both VM
   targets. Stage an update, boot it, roll back and check user data, settings
   and Android state. Select a phone with working external display support
   before the physical docking test.
4. **Hardware and Android.** Repeat the notes test with a physical dock.
   Run the Android acceptance tests and compare idle power consumption with
   the runtime enabled and disabled.

A successful VM boot says little about a phone's modem, GPU, camera or standby
power. Record the device model, firmware, kernel and image revision for each
hardware result.

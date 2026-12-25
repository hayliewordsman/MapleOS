# maplOS roadmap to 1.0 beta

The shell, session archive and Fedora installers on this branch use
**0.6.1-dev**. The 0.5 compatibility checks below remain open. Each
milestone has a test the team can repeat. Versions describe proposed scope, with no
promised dates. Publish results separately for desktop, tablet and each
phone board, including the CPU, GPU, display path and tested runtime versions.

## Hardware direction

All first-party devices target **ARM64**. The proposed first product is
**mapl compute**, a compact desktop. It lets us test the production architecture
and app compatibility before adding the battery and display requirements of
**mapl book**, the laptop, or the modem and handheld constraints of the
two phones, **mapl keys** with a physical keyboard and **mapl leaf** with
an all-touch display.
Rockchip RK3588 is a candidate for mapl compute. The board and launch order
remain open pending physical tests.

Keep **x86-64** as an installation target for compatible user-owned PCs.
Run install, update and recovery tests on both architectures. Publish
compatibility results separately for each architecture and board.

Before selecting a board for mapl compute, boot the ARM64 Fedora base on
real hardware and verify accelerated Sway graphics, display hotplug, storage,
networking, audio and recovery. Run two Android apps alongside Notes. Test
x86 Windows applications with Wine and CPU translation on that board and
record responsiveness and memory use. The x86-64 Wine results alone cannot
establish ARM64 compatibility.

## 0.5 · Windows, Music and continuity

- **Working on x86-64 with virtual displays.** Sway reports open and hidden
  windows to Dock and Overview. Minimize and restore the same client. Edit
  Notes through two disconnects without losing selection or undo. Keep one
  local [Music queue](../image/atomic/README.md) across the switch. Audio
  decoding has been checked with generated WAV files. Speaker output is open.
- **Experiment.** Run Windows 7-Zip under Wine with the [rounded Maple
  frame](../experiments/wine/README.md). Exercise the archive at 358 × 360
  logical pixels. The UI still has desktop-sized controls.
- **Required to finish 0.5.** Run the [two-app Android test](android.md) on
  a Binder-capable host. Confirm both apps alongside Notes, minimize and
  restore each from the Dock and verify its identity after relaunch. Test
  audio output, focus, title-bar controls and recovery from resize glitches.
  Keep the Wine adapter in the lab until the supported cases are documented.

**Start the hardware work now.** Ask the ODM for a Linux board support package,
kernel sources, firmware redistribution rights, boot and recovery instructions,
input event map and a display block diagram. Require a live demonstration of
the internal panel plus an independent external desktop while charging on the
proposed Helio G99 board. Confirm graphics drivers and modem access before
locking the design. If the board cannot do this, revisit the board or display
bridge while the shell work continues.

## 0.5.1 · Shell refinement

- Keep **dark mapl** as the default. Test both themes in Settings, Hub, Dock,
  Notes and Music. Verify Settings fits the 358 × 360 logical Keys display.
- Test desktop right-click, snap and restore using real Sway windows. Browse
  a local folder alongside Notes with the read-only Files preview.
- Check unavailable controls and permission failures in the live session.
  Validate Wi-Fi, Bluetooth, sound and backlight changes on physical devices.
- Review startup, login and lock visuals separately. Production authentication
  and locking belong to the installed system.

## 0.6 · Install, update and recover

The [Fedora validation guide](fedora-validation.md) tracks the independent
installer, deployment and session checks. The x86-64 direct boot tests
restored Notes across boots and demonstrated systemd login, lock, unlock
and logout. A separate headless Sway test restored a saved draft after an
abrupt shell exit. The installed x86-64 and ARM64 VMs rejected an unsigned
update, recovered from interruption and verified a signed upgrade and
offline rollback with a separate LUKS2 home disk. ARM64 used an explicit
finalization step under emulation. Both installer ISOs reached the Fedora
installer menu on virtual UEFI systems. The [branded builds](https://github.com/hayliewordsman/MapleOS/actions/runs/51808355334)
also reached the maplOS menu on both architectures.

**Open after the 0.6 source milestone.** The [public update plan](updates.md)
uses GitHub Container Registry. No public update channel ships in 0.6.

Build signed Fedora bootc deployments for x86-64 and ARM64. Boot from an
installer on reference machines, create a user, start Sway, update, interrupt
an update, roll back and recover offline. Keep encrypted user data, Notes
and shortcut settings intact. Test startup, crash recovery, logout, display
hotplug and suspend with real audio and GPU drivers. Automate these checks in CI.

## 0.6.1 · Native apps

Build the native suite alongside the remaining installation and recovery
work. The first increment adds [searchable Notes and document copies](notes.md).
Full document editing belongs to mapl office.

- Bring all system settings into one mapl Settings app across desktop,
  tablet and phone. Link Control Center shortcuts to the corresponding
  Settings pages and keep their values in sync.
- Explore **mapl office**, a downstream LibreOffice suite for local documents,
  spreadsheets and presentations. Begin with an optional desktop package on
  ARM64 and x86-64. Keep the upstream engines, track security releases and
  start with a small set of changes for mapl branding, dark and light themes,
  file associations, Dock, Overview and keyboard navigation. Assess the cost
  of maintaining a fork before committing to long-term divergence.
- Check offline editing, printing, PDF export and round trips for ODT, ODS,
  ODP, DOCX, XLSX and PPTX. Test touch separately. Start with viewing on
  phones during prototyping. **Undocked editing is a 1.0 beta requirement.**
  Compare LibreOfficeKit with a maintained downstream LibreOffice build
  before choosing the mobile integration. Preserve the [upstream notices](https://www.libreoffice.org/about-us/licenses/),
  publish corresponding source for covered changes and review trademarks
  and third-party licences before redistribution.
- Complete Files with safe copy, move, trash, restore and open-with actions.
- Keep the Notes migration, import, search and restart checks passing.
  Persist Music playlists and queue position. Add a desktop terminal.
- Exercise app identity, Dock and Overview, permissions, keyboard focus and
  touch layouts on each supported target. Reopen the same data after an OS
  upgrade and rollback. Check migrations against the earlier app version.

## 0.7 · A usable shell and Hub

Prove the same workflows with touch, a physical keyboard, mouse and assistive
technology across phone, tablet and desktop. Test the grab bar over third-party
apps, swipeable pages, persistent shell navigation outside apps and top swipe
for Control Center only. Finish lock screen, Settings, network, Bluetooth,
files, search, playback controls and accessible focus.

Replace Hub samples with notifications, SMS and mail. Check category filtering,
read state, offline drafts, direct replies, retries without duplicates and
lock-screen privacy. Test IMAP and POP3 retrieval, SMTP sending and OAuth 2.0
or SSO with named providers. Keep credentials in the system secret store.

For mapl office, prototype a reflowing phone editor with selection handles,
undo, clipboard, lists, basic formatting and an on-screen keyboard. Test
physical arrow keys, selection and shortcuts on mapl keys. Keep the insertion
point visible above the keyboard. Trial ODT before DOCX interoperability.

## 0.8 · App compatibility and permissions

Ship the optional Android path first. Test Waydroid per app on each supported
architecture, including files, clipboard, Hub actions, audio, updates and
uninstall. Check F-Droid and Aurora Store separately and make microG opt-in.
Document apps that require unsupported Google services or device integrity.

Use portals for native apps. Test isolated Wine prefixes with a separate
sandbox, trusted file access and reset. Qualify Windows programs individually
for desktop and small screens, covering dialogs, focus, scaling and safe close.
Measure ARM64 translation such as FEX on hardware before promising support.
List DRM, anti-cheat and driver limitations.

Exercise mapl office offline. Reopen ODT and DOCX fixtures in LibreOffice
and check text, styles, lists, tables and images after a mobile edit. Make
unsupported features explicit and offer a copy instead of silently stripping
content. Test interrupted saves, low storage and recovery of unsaved edits.

## 0.9 · mapl keys and a physical dock

On the selected LTE board, verify boot, cameras, sensors, storage, charging,
thermals, battery life and overnight suspend. Test cellular data, SMS, call
wake-up, VoLTE and audio routing with target carriers. Arrange authorized
emergency-call validation with carriers and certification labs. Verify the
fingerprint scanner sends no Home action, both adjacent keys are remappable
during setup and the capacitive keyboard can control a pointer. Repeat the
Notes and Music tests while physically docking, sleeping and unplugging.
In mapl office, start a document on the phone, dock mid-edit, then unplug
and keep the same document, selection, cursor and undo history.

## 1.0 alpha · Integrate the release

Feature-complete mobile document editing before the freeze. Test mapl office
on both phone layouts, using touch and the physical keyboard independently.
Freeze the feature set per device. Run clean installs and upgrades from prior
builds. Exercise a full day of calls, mail, offline work, media, docking and
recovery. Compare boot time, idle drain, wake latency, frame pacing and crash
rates against published per-device budgets. Audit permissions, accessibility,
updates, data deletion and backup restore. Triage every failure by device.

## 1.0 beta · Open testing on qualified devices

Publish signed images, checksums, install and recovery instructions, a tested
app and device matrix, known issues and a privacy-preserving bug reporting
path. Require repeatable install, upgrade and rollback, working recovery,
and no open release blockers for data loss, security, essential input or
device safety. Require validated cellular and emergency functions before
listing any phone as supported. A desktop can enter beta independently.

**Mobile document editing is a phone beta gate.** On both mapl keys and
mapl leaf, disconnected from a monitor and the network, create a document,
edit existing ODT and DOCX files, format text, undo, save and reopen after
a restart. Confirm the files also open in desktop LibreOffice without losing
supported content. Verify an interrupted save leaves a recoverable document.
An export-only Notes workflow cannot pass this gate. Spreadsheet and slide
editing on phones are separate scope decisions.

# maplOS roadmap

**1.0 focuses on desktop systems, VMs and VPSs on x86-64 and ARM64.**
The [Beta 1 checklist](#beta-1-checklist) covers this release. Desktop
accessibility, multiple monitors, laptop docks and windowed Android apps
remain in scope. Existing mobile prototypes stay available for development.
New phone and tablet work, touch-specific qualification and mobile app
adaptation move to [v2](#v2--touch-tablets-and-phones). The expected hardware
horizon is at least a year away. No launch date is set.

## Beta 7 desktop priorities

- **Power controls** — Add **Restart** and **Power Off** to the menu opened
  by the top-left maplOS logo. Confirm the selected action, make it easy
  to cancel and warn about unsaved work and other active sessions. Verify
  mouse and keyboard access and respect system permissions.
- **System Settings** — Give category rows consistent vertical padding and
  align icons and labels with even horizontal insets. Check selected, hovered
  and keyboard-focused rows, including long labels and larger text. Verify
  that the first and last categories stay reachable without clipping at
  1024×768 and 1280×720 on a VPS console.

## Beta 6 desktop qualification

- Test [remote desktops](remote-desktop.md) on small VPSs. Check memory pressure,
  session isolation, SSH reconnects and clean sign-out on x86-64 and ARM64.
- Verify native administrator prompts and GTK 3 dialogs after signing in
  with each mapl theme. Check music folder selection using a keyboard and mouse.
- Confirm one packaged mapl Browser launcher. Fresh profiles skip default
  bookmarks. The complete Fedora toolbar group is hidden on older profiles.
  Personal data and the Firefox Library are preserved.
- Check [Waydroid startup](android.md), separate store windows and the full
  Android desktop. Keep Wine and ARM64 x86 translation experimental.

## Beta 5 desktop priorities

Use this checklist to qualify the [Beta 5 changes](release.md) on each target. Contabo and physical hardware still need field testing.

- **Browser** — Make the Firefox-based browser match its mapl launcher.
  Apply dark mapl and light mapl to tabs, navigation, the address bar,
  menus and the new-tab page. Keep site content, security indicators,
  profiles, extensions and Firefox security updates intact. Review the
  running browser on a fresh account and after upgrading an existing one.
- **Thunderbird** — Restore the official icon in Apps, the Dock, Overview
  and App Market. Confirm that starting Thunderbird activates its existing
  Dock entry without adding a generic mail icon.
- **Dock** — Represent every open app, including built-in windows, external
  Linux and Flatpak apps, Wine and Waydroid. Keep minimized windows reachable,
  group multiple windows by application and provide access to overflow on
  narrow displays. Test launch, focus, restore, window selection and closing
  the last window with both pinned and unpinned apps.

- **VPS networking** — Test [Ethernet setup](contabo.md#beta-5-ethernet-setup)
  on a fresh Contabo Custom Image. Check DHCP and static addressing, editable
  DNS, failed connection cleanup, persistence after reboot and the signed
  update check. Confirm the public ISO contains no customer network details.
- **Text console** — Investigate the failed `systemd-vconsole-setup` unit
  shown in the [Beta 4 VM test](https://github.com/hayliewordsman/MapleOS/actions/runs/52510023134).
  Capture the unit journal and check installed keymaps, fonts and the
  initramfs on a clean installation and an upgrade. Verify keyboard input
  on a separate virtual console and keep the graphical login test.

### mapl office

- Restore a visible, draggable title bar with Minimize, Maximize or Restore,
  and Close in Writer. Check each control with a mouse, including restoring
  the window from the Dock and keeping both desktop bars accessible.
- Replace the LibreOffice splash with the mapl office design on cold launch.
  Check launches from All Apps, the suite home and document associations,
  including when another module is already running.
- Give Writer, Calc, Impress, Draw, Base and Math distinct mapl office icons.
  Use the same icon for each module in All Apps, search, Overview and the
  Dock. Keep existing documents, file associations and user preferences
  intact. Retain LibreOffice credits and licence information in About.
- Replace every user-facing LibreOffice logo with mapl office branding
  throughout the shipped suite and shell. Audit the start centre, splash,
  title bars, menus, toolbars, templates, About and Help, dialogs, file
  pickers, document icons, notifications, recovery and error screens.
  Include high-DPI assets, dark and light themes and fallback icons.
  Keep required attribution as text. Leave user-created document content
  untouched. Capture each affected surface to check for leftover logos.
- Check all six modules on a fresh installation and an upgraded profile.
  Verify that document windows have controls, dialogs stay usable and
  upstream launchers do not appear as duplicates.

## Beta 3 development

[mapl Fonts](beta3/README.md) adds local TTF and OTF preview and per-user
installation from Files. Check discovery from other applications on both
architectures before release.

## Route to beta

0.6 is the tagged source milestone. The 0.6.1 Notes work and the first
mapl office integration landed during 0.7. The following milestones
are proposed completion criteria. A feature belongs on the supported list
only after testing it on the specified architecture and device.

| Stage | System work | What has to work before moving on |
| --- | --- | --- |
| 0.7 | Shell, device controls, accounts, Hub and core apps | Complete a normal work session with touch alone, then repeat with a mouse and keyboard. Receive a real message, reply offline, reconnect and deliver it exactly once. |
| 0.8 | [One 0.8.0 milestone](0.8.md) for accounts, apps, permissions, Canadian English, browser, office, compatibility and updates | Restore apps and documents, revoke permissions, browse across displays and verify signed upgrades and offline rollback on both architectures. |
| 1.0 alpha | Qualify installation and recovery on [Contabo](#contabo-vps-testing), VMs and user hardware. Integrate and freeze the supported features. | Complete a day of use, an upgrade, a backup restore and a rollback with no lost work. Test accessibility and resource budgets. |
| 1.0 beta | Public testing on qualified hardware | Ship signed images, repeatable installation and recovery instructions, a tested compatibility list, known issues and a private reporting route. |
| 1.0 RC → stable | Ship for validated enthusiast configurations | Repeat recovery drills, sign final images, publish compatibility limits and a security maintenance plan. |
| v2 | Touch-first tablets, mapl keys and mapl leaf | Validate touch, mobile editing, undocked and docked operation, and each device separately. |

### Work across 1.0 milestones

- **Install and update.** Keep x86-64 and ARM64 builds running from 0.7
  onward. Complete fresh installs from the branded ISOs, first-run setup,
  encrypted storage, account creation and recovery. Trial signed bootc images
  on GitHub Container Registry with a test channel before opening public
  updates. Check interrupted downloads, disk exhaustion, failed boots,
  offline rollback and user data compatibility in every milestone.
- **Desktop and accessibility.** Test large text, contrast, screen readers,
  switch input, reduced motion, keyboard traversal, pointer operation and
  multi-monitor scaling on supported hardware.
- **Security and privacy.** Start app permissions, secure credential storage,
  session locking, privacy on shared displays and erase/restore tests with
  the first real data providers. Review update keys and third-party licences
  before publishing. Keep crash reporting opt-in and redact personal content.
- **Hardware and performance.** Begin board bring-up in parallel. Track GPU
  acceleration, audio, radios, battery, heat, memory, wake and frame timing
  by board. Keep x86-64 PCs and ARM64 desktops on independent
  qualification lists. A generic ARM image alone cannot qualify a board.

## Hardware direction

**1.0 stable targets enthusiasts using their own hardware, VMs and VPSs.**
Keep x86-64 and ARM64 builds in parallel. List tested board, firmware and VM
combinations individually. No first-party device is expected before stable.

All future first-party devices target **ARM64**. The proposed first product is
**mapl compute**, a compact desktop. It lets us test the production architecture
and app compatibility before adding the battery and display requirements of
**mapl book**, the laptop, or the modem and handheld constraints of the
two phones, **mapl keys** with a physical keyboard and **mapl leaf** with
an all-touch display.
The [mapl compute target](compute.md) is Shenzhen Xunlong’s Orange Pi 5 Max
with the Rockchip RK3588, 8 GB of LPDDR5 and 256 GB of storage in a
custom-branded acrylic case. Storage type and physical validation remain open.

Keep **x86-64** as an installation target for compatible user-owned PCs.
Run install, update and recovery tests on both architectures. Publish
compatibility results separately for each architecture and board.

Before shipping mapl compute, boot the ARM64 Fedora base on
real hardware and verify accelerated Sway graphics, display hotplug, storage,
networking, audio and recovery. Run two Android apps alongside Notes. Test
x86 Windows applications with Wine and CPU translation on that board and
record responsiveness and memory use. The x86-64 Wine results alone cannot
establish ARM64 compatibility.

## Earlier prototypes

The 0.x plans below record the original scope. Touch and mobile work from
these milestones carries forward to v2. It does not gate a 1.0 release.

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
  tablet and phone. Link Control Centre shortcuts to the corresponding
  Settings pages and keep their values in sync.
- Carry [mapl office](../office/README.md) into 0.7 as a full-suite
  integration. Keep Notes lightweight and separate from document editing.
- Check offline editing, printing, PDF export and round trips for ODT, ODS,
  ODP, DOCX, XLSX and PPTX. Test touch separately. Start with viewing on
  phones during prototyping. **Undocked editing moves to the v2 phone beta.**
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

| Development milestone | Scope | Acceptance check |
| --- | --- | --- |
| 0.7.1 | Touch keyboard, cross-app gestures and tablet windows | Type, switch apps, rotate and restore a window with touch. Verify real touch hardware and third-party editors. |
| [0.7.2](0.7.2.md) | Unified Settings, Files, Music, Terminal, live Hub, mail, contacts, calendar, SMS, replies, mobile office, installation, updates and stabilization | Exercise the complete [review checklist](0.7.2.md), including provider, touch, installation and rollback checks per target. |

0.7.2 consolidates all remaining 0.7 work. Carry forward outstanding 0.7.1
hardware checks here. Keep the earlier milestone as the regression baseline.

**0.7.1 software milestone.** The mapl keys profile opens the
[extended panel](keyboard.md#sym-in-the-sway-session) only on Sym.
The simulated key mapping still needs confirmation on the ODM device.

**Shell review.** The [touch-first tablet](shell.md#tablet) uses a two-pane
Hub, a window switcher and a searchable app grid. A non-modal Settings window
can share a display with Notes on desktop and tablet. The initial tests use
synthetic touch and a virtual pointer on Sway. The keyboard reserves space
for native editors. Separate Qt and GTK 3 test clients activate it through
Wayland text-input-v3. Verify physical touch, third-party full-screen editor
avoidance, arbitrary window pairs and focus after rotation on real hardware.

**Native apps.** Complete unified Settings, Files write operations, a terminal,
Notes, Music and search. Connect contacts, calendar, calls, messaging and mail
to the Hub. Test provider permissions and account removal. Validate the
browser, photo viewer, camera, audio playback and sharing workflows on each
device that supports them. Expose unavailable features clearly.

Prove the same workflows with touch, a physical keyboard, mouse and assistive
technology across phone, tablet and desktop. Test the grab bar over third-party
apps, swipeable pages, persistent shell navigation outside apps and top swipe
for Control Centre only. Finish lock screen, Settings, network, Bluetooth,
files, search, playback controls and accessible focus.

Replace Hub samples with notifications, SMS and mail. Check category filtering,
read state, offline drafts, direct replies, retries without duplicates and
lock-screen privacy. Test mailbox and calendar access in Thunderbird.

The first mapl office integration launches all six LibreOffice modules.
Test compact menus and Writer Web View on the phone. Quick draft covers simple
text, inline emphasis, clipboard, undo, literal bullets and ODT copies.

Build a dedicated touch interface around the upstream document engine.
Prioritize Writer selection, keyboard avoidance, file dialogs and reflow.
Then address Calc cell entry and Impress slides. Test Draw tools, Math input
and the Base wizard separately. Verify full documents across hotplug and
real touch input before claiming phone support for any module.

## 0.8.0 · One integrated development milestone

The [implementation and test checklist](0.8.md) covers all previous 0.8
work in this single version. Use Canadian English throughout mapl UI.
Route the desktop logo to system actions and Apps to the launcher.
Use stock Thunderbird for mail, contacts and calendar. Test its local
Hub extension with real providers and retain drafts on failed handoffs.
Deliver a unified App Market, app permissions, compatibility and offline
document recovery alongside browsing and update checks. Use a test update
to confirm the browser layout and tabs survive. Treat every pre-1.0 ISO
as alpha. Keep installation media and release signing separate from a
local development session build.

### Adaptive browser

Prototype mapl browser with upstream Firefox first. In the initial x86-64
Sway test, stock Firefox ESR and Chromium both gave a responsive page a
500 CSS pixel viewport on narrower displays. An experimental Firefox
profile fit both phone widths. Repeat the comparison on Fedora on ARM64
and x86-64 before choosing the engine or committing to a fork.

- On mapl leaf, test thumb-reachable navigation, a bottom address bar and
  touch tab switching at 390 × 844. On mapl keys, test 358 × 360 with the
  physical keyboard, shortcuts, capacitive scrolling and the Sym panel.
- On tablets, keep touch controls in split and floating windows. On a
  desktop or docked display, expose a full tab strip and keyboard commands.
- Pass when the same session retains tabs, form input and scroll position
  through docking and undocking. Check that the site origin, security
  warnings, permission prompts, sign-in and downloads remain accessible
  without clipping. Verify that an upstream security update preserves the UI.

### GitHub-powered OTA updates

Build the [over-the-air update channel](updates.md#proposed-public-channel)
with GitHub Actions and GitHub Container Registry (GHCR). Start with a test
channel. Devices should be able to fetch signed system images without a
GitHub account or a dedicated mapl update server.

- Build and sign Fedora bootc images for x86-64 and ARM64. Publish a
  multi-architecture index and verify the signed release and selected
  architecture against the trust policy installed on each device.
- In Settings → System Update, show version, size and release notes. Let
  users defer downloads on metered networks, stage the verified update and
  choose when to restart. Confirm the booted image after restart.
- Before promoting a stable channel, test anonymous retrieval, key rotation,
  rejection of invalid or stale images, interrupted downloads, low storage
  and failed boots. On each architecture, install the update, disconnect
  from the network and roll back with user data intact. Verify a migration path for
  existing local-image installations.

### App compatibility and permissions

Qualify optional Android support before Windows programs. Test Waydroid
per app on each supported architecture, including files, clipboard, Hub actions, audio, updates and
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

## 1.0 alpha · Installer, recovery and integration

All planned 0.9 work is part of this milestone. Keep the first public
0.8.0 alpha installer unchanged. Validate on both architectures before beta.

- In System Update → Advanced, show the available rollback target and
  request administrator confirmation before changing the next boot.
  Distinguish a previous test deployment from a known stable recovery point.
  Verify data and recovery after each rollback, including application migrations.
- Test transparent window edges on Sway, particularly overlapping windows,
  the Dock and popups, with software rendering and accelerated graphics.
- Bundle Waydroid and its Android images with F-Droid and Aurora Store.
  Keep Android stopped until requested. Test first launch offline, updates,
  Binder and GPU requirements, separate windows, and the unsupported-host UI.

### Installer and upgrade qualification on user-owned systems

Use disposable VMs to validate installations on blank disks and safe refusal on
occupied disks, encrypted storage, UEFI boot, virtio storage and networking,
software graphics, first login and offline recovery. Repeat on x86-64 PCs
and compatible ARM64 environments. Publish separate support and known-issue
lists. Test account sign-in, update channel migration, app installation,
browser recovery, file permissions, accessibility, backups and driver failures.

### Contabo VPS testing

Use [Contabo Custom Images](contabo.md) to install 1.0.0 alpha on the test VPS.
Use 1.0 alpha for upgrade and recovery qualification. Confirm the instance architecture, accepted
image format, firmware, console and rescue access before preparing the image.
Verify boot from the installed disk, networking, login and the Sway desktop
through the remote console.

Keep that installation through beta. Stage the first beta manually via
the tested-build path over SSH. Alpha only checks GitHub for newer versions.
From beta onward test [signed installation in Settings](updates.md), restart,
rollback and recovery. Check
that user files and settings survive each transition. Record VPS results
separately from physical device tests.

### User-owned devices

Test input, graphics, Wi-Fi, sound, external displays, sleep and resume,
multi-monitor focus, laptop lid and power management. Test keyboard and mouse
input when connecting and disconnecting external displays.
Record real hardware evidence separately from virtual machines.

### Integrate and freeze

Freeze the supported configurations. Run clean installs and upgrades from
0.8.0 alpha, check data migration, boot and memory budgets, account privacy, backups,
accessibility, browser security and a full day of offline and online use.
Verify offline desktop document editing and recovery after interrupted saves.

## 1.0 beta · Public testing on qualified systems

### Beta 1 checklist

Each item is a target until supported by results for a specific platform.

- [ ] Install on blank and encrypted disks. Qualify an x86-64 Contabo VPS,
  VMs on both architectures and each proposed hardware configuration.
- [ ] Exercise the signed update path below, interrupted downloads,
  offline rollback and backup restore with real user data fixtures.
- [ ] Test Thunderbird sign-in and Hub replies, browser security, privacy,
  accessibility and a full working day with and without a network.
- [ ] Publish an app matrix for Waydroid, Wine and native applications.
  Include windowing, Dock integration, input and known exclusions.
- [ ] Verify keyboard and mouse use, laptop docks, multiple monitors,
  sleep and resume, and desktop Office document recovery.
- [ ] Publish signed downloads, support limits, recovery instructions and
  issue reporting guidance, including private security reporting.

### Update qualification

Require Settings → System Update to discover a signed image, validate the
architecture and channel, stage it with administrator approval and offer
a separate restart. Reject changed, unsigned or stale offers and exercise
interrupted downloads on both architectures. Verify a beta-to-beta upgrade
and a beta-to-stable upgrade before public rollout.

Publish signed images, checksums, install and recovery instructions, the
configuration and app matrix, an issue reporting guide and known limitations.
Require tested rollback and no unresolved blockers for data loss, security,
essential input or device safety. Track regressions from public testers.

## 1.0 release candidate and stable

Freeze release inputs. Rehearse signing, key rotation, emergency security
updates, offline recovery and upgrades from beta. Release only the tested
targets with support windows, incident contacts and a maintenance cadence.
Defer individual targets independently.

## First-party hardware after stable

Qualify mapl compute separately on the selected board. Repeat laptop,
thermal, suspend, charging and display tests for mapl book.

## v2 · Touch, tablets and phones

### Touch-first interface

- **Touch and accessibility.** Pick the shell for each display from the
  device class. Phones and tablets start with touch targets, swipes and
  visible alternatives. All-touch devices get a software keyboard. On mapl
  keys the physical keyboard handles typing and Sym opens symbols and emoji.
  A mouse on a tablet must preserve the touch layout. Give a docked external
  monitor its own desktop. Verify large text, contrast, screen readers, switch
  input, reduced motion and keyboard traversal. Test portrait, landscape,
  split windows and rotation while typing.
- **Tablets.** Keep touch navigation with windowed applications, accessible
  window controls, split views, a touch-friendly Hub and Control Centre.
  Test keyboard and mouse as secondary input and verify display handoff.
- **Applications.** Adapt the browser, Settings, Hub, Android and Wine
  windows to narrow screens. Check both simulated phone sizes and then
  physical hardware. Test mobile document recovery offline.

### mapl keys and mapl leaf

Complete carrier and emergency validation before listing any phone.

Treat the Helio G99 as an LTE candidate until the ODM demonstrates
simultaneous independent displays and charging. Repeat touch-only input
and telephony on mapl leaf when there is a board. Keep a 5G requirement
out of the first phone generation.

On the selected LTE board, verify boot, cameras, sensors, storage, charging,
thermals, battery life and overnight suspend. Test cellular data, SMS, call
wake-up, VoLTE and audio routing with target carriers. Arrange authorized
emergency-call validation with carriers and certification labs. Verify the
fingerprint scanner sends no Home action, both adjacent keys are remappable
during setup and the capacitive keyboard can control a pointer. Repeat the
Notes and Music tests while physically docking, sleeping and unplugging.
In mapl office, start a document on the phone, dock mid-edit, then unplug
and keep the same document, selection, cursor and undo history.

### Mobile office

**Mobile document editing is a v2 phone beta gate.** On both mapl keys and
mapl leaf, disconnected from a monitor and the network, create a document,
edit existing ODT and DOCX files, format text, undo, save and reopen after
a restart. Confirm the files also open in desktop LibreOffice without losing
supported content. Verify an interrupted save leaves a recoverable document.
An export-only Notes workflow cannot pass this gate. Spreadsheet and slide
editing on phones are separate scope decisions.

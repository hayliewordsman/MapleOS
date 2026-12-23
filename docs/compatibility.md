# Windowed Android apps and Windows programs

Proposed direction for MapleOS. The first compatibility milestone is two
Android apps in separate windows beside Maple Notes. Windows programs follow
the same quality criteria, starting with x86-64 desktop utilities. Both
runtimes are optional. Both require separate installation in 0.5-dev.

## 0.5-dev results

The Dock and Overview now use Sway window IDs, including hidden windows.
The [7-Zip adapter](../experiments/wine/README.md) uses the shared MapleBar
and reads the active document name. In the x86-64 study, the rounded window
minimized into the scratchpad and restored from the Dock. A separate run
tested Overview restore. The adapter stays outside the session archive.

On a virtual 716 × 720 Keys display at 2×, the desktop window overflowed.
Selecting an external task on the undocked phone requests full screen.
7-Zip redrew at 358 × 360 logical pixels. Backspace and Enter navigated the
archive, but columns and controls remained cramped. Full screen fills the
display right to the corners. Watch for stale edges on resize until the next
repaint. This test establishes neither touch usability nor ARM64 performance.

Music in the session is now a native Qt Multimedia player. The Android
gallery studies use separate Qt clients with Android-style IDs. Running
two real APKs still requires the [Waydroid test](android.md).

## What a supported app should feel like

A user opens an app from Apps or search, switches to it from Overview, and
returns to the right document from Hub. There is no intervening Android home
screen or Windows desktop. The user can tell which runtime and permissions an
app uses in Settings. The app keeps its own name, icon and visual identity.

- **Window controls.** Show one title bar and one set of window controls.
  Respect client-drawn frames. Use Maple styling where the host owns the frame.
  Keep dialogs with their parent, including on another monitor. Check menus,
  tooltips and file pickers at 100%, 150% and 200% scaling.
- **Appearance.** Follow the muted dark Maple theme by default. Ask Android
  to use its dark theme and check adaptive apps, light-only apps and custom
  controls. For Wine, try DM Sans, system colors and metrics in a per-program
  profile. Keep a reset to the program defaults. Avoid global recoloring,
  forced dark filters and hidden commands. Check contrast for focused,
  selected, disabled and error states, including text in dialogs.
- **Input.** Verify drag, resize, maximize, scrolling, right-click, keyboard
  shortcuts, text entry and touch. Preserve the system gesture area on phones
  and the mouse route to Hub on desktop. Test real pointer drags and
  compositor-initiated resizing independently.
- **Continuity.** Dock mid-edit, change scale, unplug and repeat. Check
  selection, undo, scroll and unsaved text. Fit fixed portrait apps without
  stretching. If a program cannot fit the Keys screen, offer to keep it
  running for the next monitor and provide a way to close it safely.
- **Notifications and files.** Route notifications to Hub by app and category.
  Preserve supported actions and avoid duplicate alerts. Swipe down stays
  reserved for Control Center. Test opening one granted document, denying
  access to a sibling file and revoking the grant.

Record results per app version, runtime, architecture and display mode. Only
recommend an app for a mode after its core workflow and these checks pass.
Keep launch-only results marked experimental. Repeat after runtime upgrades.

## Implementation order

1. **Android first.** Follow the [Waydroid test](android.md). Android runs in
   a container sharing the host kernel. Sway should manage each exported
   top-level window. Test ARM64 packages on ARM64. Start x86-64 tests with
   apps that have no native code or include compatible x86 libraries.
   Treat ARM-only APKs on x86 as a separate translation project.
2. **Shared shell integration.** Keep the existing
   [session](../image/atomic/session.py) PID filter for the shell's own
   windows. Add a separate window tracker using Sway IPC events and a tree
   snapshot on reconnect. Associate launch records with Android tasks or
   Wine programs and track each live window by compositor ID. Treat titles
   and app IDs as display hints, never as permission credentials. Handle
   multiple windows per app, parent dialogs and runtime crashes.
3. **Windows on x86-64.** Test [Wine's Wayland driver](https://gitlab.winehq.org/wine/wine/-/raw/wine-10.0/ANNOUNCE.md)
   with XWayland disabled. Give each program its own prefix for settings and
   dependencies. Enforce file and device isolation separately with a sandbox.
   A Wine prefix alone permits host access. Test one standard Win32 program
   and one with custom controls before choosing a default theme.
4. **Maple Keys.** Validate Binder, graphics acceleration, suspend and the
   external display path on the proposed Helio G99 board. Evaluate
   [FEX with Wine](https://fex-emu.com/) for x86 Windows programs on ARM64
   separately. Measure cold start, memory pressure with Android active,
   sustained temperature and battery drain. Hardware video output and
   acceptable translation performance remain unverified.

No blanket compatibility claim for kernel drivers, anti-cheat, DRM or
Android device integrity checks. Review runtime licensing, updates and
isolation before distributing images.

## Earlier 0.4 desktop experiment with 7-Zip

The official [7-Zip 26.06 Windows x64 build](https://github.com/ip7z/7zip/releases/tag/26.06)
opened a two-file ZIP beside the 0.4 Qt Notes window on an x86-64 headless
Sway 1.11 desktop. Wine 10.19 ran in a disposable Alpine environment using
software rendering, with DISPLAY unset and XWayland disabled. Sway reported
separate xdg_shell windows for 7zfm.exe and Notes. The shell used sample Hub
data. This was a userspace experiment outside the Fedora image.

- Compared stock Wine with a dark DM Sans profile. 7-Zip's own column and
  toolbar settings were tested separately. Its original icons and classic
  window buttons remain visible with the toolbar enabled.
- Backspace and Enter left and reopened the archive. The pointer opened
  File. F7 opened Create Folder and Escape dismissed it. Dragging a corner
  resized the content from 784 × 546 to 804 × 686. Closing 7-Zip with the
  pointer returned focus to Notes.
- Placement required manual Sway commands. A dialog initially straddled
  Notes and 7-Zip. One Sway resize request changed the window allocation to
  800 × 600 while Wine continued drawing at 784 × 546. Verify both geometry
  and rendered content during automatic placement and docking.

### Shared window frame study

A separate design experiment reused the Notes header in a small Wayland
adapter for that 7-Zip window. The floating windows used the existing 21 px
Maple panel radius and a 58 px title bar. The file name appeared alongside
the application name. The full path stayed in the address field. Music and
Calculator were Qt mockups of possible Android layouts.

On one 1840 × 1060 virtual output at scale 1, the prototype routed the
middle button through Sway's full-screen command. It reported a resize in
progress to Wine during geometry changes. Two round trips returned the
content to 784 × 546. A separate 800 × 600 resize and return also matched
the Wine viewport. Minimize hid the window in Sway's scratchpad. Restoring
it took a Sway command. The pointer also opened File and closed the app.

The test used a fixed document label, manually arranged windows and a single
marked client. The adapter is outside the OS image. Before adopting a frame,
test dynamic titles, dialogs, hit targets, mixed scaling and restoration
from Overview. Exclude apps with custom frames unless they opt in.

Next test on a Binder-capable host with GPU access. This run did not exercise
Android, ARM64, physical docking, real Hub integration or installation from
the MapleOS launcher.

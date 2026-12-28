# Shell roadmap

maplOS takes inspiration from the way BlackBerry 10 let you peek at incoming
messages without leaving an app. The goal is to check an interruption and get
back to the exact line you were editing. Every essential gesture needs a
visible pointer target and a keyboard route.

![Desktop Hub pinned beside a draft](screenshots/hub-desktop.png)

## Working Qt preview

The [x86-64 graphical image](../image/graphical/README.md) and the desktop preview
load the same Qt Quick files. The desktop session opens with Hub pinned.
Close Hub, then right-click or hold its top-bar button to peek.

Select the desktop leaf and wordmark for About, Settings, System Update, App Market and screen locking.
Select Apps in the Dock to open Applications. Both menus open in the
centre of the space between the top bar and Dock. In the installed desktop,
Super+Enter opens Terminal. In App Market, Ctrl+F selects the search box.
Typing filters the local catalogue, installed apps and bundled stores.
Alt+F3 also opens it when the shell has focus. Choose a category or search
across all applications. Use the arrow keys and Enter to select a result.
The live Sway session adds installed desktop entries from XDG application
directories and uses GIO to launch them. The standalone preview lists
built-in apps only.

Go to Settings from the application menu, the Dock or the mobile Apps page.
Open **About maplOS** to see the shell version and current display dimensions.
On mobile, Back returns to Settings and the handle goes to Overview. Settings
also controls Hub message previews and unread badges on the top bar and mobile
toolbar. These preferences and the chosen colour scheme are shared across
displays and persist in
`$XDG_CONFIG_HOME/MapleOS/shell.ini` (normally `~/.config/MapleOS/shell.ini`).
Keyboard shortcuts are available on the Keys profile.

The [wordmark](../shell/MapleUI/Wordmark.qml) sets **mapl** in Fraunces
SemiBold (600) and the suffix in DM Sans Medium (500) on one baseline.
Only **maplOS** joins the two without a space. Use **mapl technologies**
for the company, **mapl compute** for the compact desktop, **mapl book**
for the laptop, **mapl keys** for the keyboard phone and **mapl leaf**
for the all-touch phone. See the [outlined artwork](brand/). Existing
settings paths and application IDs stay unchanged.

The shell bundles two static subsets for these names. They use the named
weights and optical sizes of the bundled fonts, with the slanted final stroke
on the Fraunces “m” preserved even at toolbar sizes. To rebuild the subsets
with fonttools 4.61.1, run `python3 tools/wordmarks.py` from the repository
root. The original typefaces and their OFL licences remain in the fonts folder.

The [standalone preview](../shell/Preview.qml) has a sample Hub and an editable
note. It starts in dark mode. The sample inbox and standalone note reset on exit.
Use a Linux desktop with Python 3.12 and a display. Run from the checkout root.

```sh
python3 -m venv build/qt
build/qt/bin/python -m pip install PySide6-Essentials==6.9.3
build/qt/bin/pyside6-qml shell/Preview.qml
```

For the physical keyboard model use the [mapl keys setup](keyboard.md).
The fingerprint sensor has no navigation role.

### Phone navigation

The preview treats a short edge below 600 logical pixels as a phone. The
Hub, Overview and Apps tabs stay visible on the three shell pages. The
Hub badge counts unread events across all categories. There is no Hub close
button on mobile.

| From | Swipe left | Swipe right |
| --- | --- | --- |
| Hub | Overview | Stay on Hub |
| Overview | Apps | Hub |
| Apps | Stay on Apps | Overview |

Open Notes from Overview or Apps. While an app is in front, only the off-white
handle remains in the system footer. Swipe right from the left edge
to go back from Notes, an inline reply, Control Centre or a shortcut picker.
Horizontal drags away from that edge belong to the app.
Swipe up from the handle and release to return to Overview. Tapping the
handle or pressing Esc also works. Lift and hold for a read-only Peek, then
release to stay in the app or slide right to open Hub. Inline replies are part
of Hub and keep the tabs visible.

Tap any toolbar destination to jump directly to it. Swipe down from the top
edge or click the status icons to open Control Centre. It contains quick settings
only. Done or Esc returns to the same page. Dragging vertically inside the
Hub scrolls the list. The preview's switches and brightness slider are local
to the demo and cannot change the host. The Sway session queries NetworkManager,
BlueZ, WirePlumber, brightnessctl and the battery driver. Missing device
controls are disabled. No elevated helper is installed.

### Desktop and session previews

Right-click the wallpaper to open Files, arrange Notes and Files side by
side, choose Appearance or open Settings. Files browses local directories
and filters the current folder. It cannot edit or launch files yet. In Sway,
use Super+Left or Super+Right to snap a window and Super+Down to center it.
Super+right-drag resizes floating windows.

Run `pyside6-qml shell/SessionReview.qml` to preview startup and login.
Enter the desktop, press Ctrl+Alt+L for the lock design and swipe up or
click to return to login. Ctrl+Alt+B replays startup. These screens are
visual prototypes only. They provide no authentication or security and
must never be used to lock a session.

To exercise the interactive previews without a display, activate the Qt
environment and run these commands from the repository root.

```sh
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software
python3 tests/desktop.py
python3 tests/hub.py
python3 tests/keys.py
```

![Mobile Hub with the three navigation tabs](screenshots/hub-phone.png)

### Hub and notifications

Hub is the single notification destination. Choose All categories, Texts,
Email, Calls, Calendar or Apps. On desktop, the Texts filter appears only
when there are SMS records from the modem. The desktop Dock has no fixed
Messages shortcut. Ordinary chat notifications appear in Apps, including
notifications from VoIP clients that use the desktop notification service.
A notification alone does not provide SMS access or inline replies.
Switch between Newest and By type to group the same records by source.
All, Unread and Flagged apply within the selected category. Select a row to
toggle its read state or its flag icon to change only the flag. Thunderbird handles mail, calendars and contacts.

In the live session the reply arrow opens a saved draft. Review opens a draft in
Thunderbird. Send submits a text to the modem.
See [Mail and Hub replies](mail.md) for account setup. Wi-Fi appears only
while connected. The battery indicator requires a system battery reading.
In the standalone design preview, drafts stay in memory and Send simulates
the action locally.

The preview uses sample events. It does not connect to a phone modem,
an email account or a live notification daemon. Text and email sending
require the corresponding providers.

### Tablet

Phones and tablets are touch-first. The Sway session detects a touchscreen
at startup. A short edge of at least 600 logical pixels enables the tablet
workspace on a touch-first display. Set MAPL_FORM_FACTOR=tablet or
MAPL_FORM_FACTOR=desktop in the session environment to override touch
detection on convertibles or a test seat. Attaching a mouse or keyboard
does not change the presentation. An external monitor uses the desktop.

Swipe horizontally or tap Hub, Overview and Apps in the bottom bar. Hub
keeps the source categories beside the inbox. Overview shows a draft and
restorable windows. Search Apps or use the five shortcuts beside the tabs.
Swipe down from the top for Control Centre. Swipe up from the handle to
return to Overview. The shell can minimize windows when changing pages.
In the single-display touch session, a separate Wayland app gets a bottom
handle. Tap it or swipe up for Overview, swipe up and right for Hub or
pull down from the top edge for Control Centre. Back sends Escape, which
some apps handle differently. Touchscreen devices offer a keyboard button.
External apps can be restored from Overview.

Settings is a separate Wayland window on tablet and desktop. Drag the header
to move it, drag the lower-right grip to resize, use the title controls to
minimize, expand or close, and restore it from Overview. The split button
arranges Notes and Settings side by side in landscape or stacked on a tall
portrait display. Small screens need enough room for two minimum window sizes.
The standalone Qt preview supports the --tablet flag. Use the live session
for Sway window management and installed apps.

### Touch keyboard

On [mapl keys](keyboard.md#sym-in-the-sway-session), only **Sym** opens
the symbols and emoji panel. The typing keyboard stays physical. No field
automatically opens a panel. This profile has no keyboard launcher.

On all-touch phones and tablets, tap a native editable field to show the keyboard. Independent Wayland apps
open it when they enable text-input-v3. The maplOS single-seat input method
uses input-method-v2 to commit text and virtual-keyboard-v1 for Backspace,
Enter and Escape. A virtual keyboard also supplies the seat capability GTK
needs on touch-only hardware. Sessions with another input method or apps
without compatible text input retain the manual button and wtype fallback.

A physical keyboard detected by Sway through libinput suppresses automatic
opening. Connecting one dismisses an automatically opened panel. The keyboard
button still works on all-touch phones and tablets. Desktop and docked sessions
leave the panel off.

Backspace follows P. Enter follows L. Tap either Shift for one capital,
twice for Caps Lock and again to clear it. Use ?123 and #+= for numbers
and symbols or the smiley for two pages of emoji. Space, period and
Minimize keep their positions throughout. To hide the keyboard hold
Minimize for 350 ms and release. A tap shows a hint. Slide off to cancel.
The top keyboard button offers a single-tap alternative.

The layer panel leaves keyboard focus with the editor. Native tablet windows
temporarily move or shrink above it and restore on dismissal. Rotation
dismisses the panel. Full-screen third-party content may be covered.
The session keyboard does not run on the greeter or lock screen.

The EN / FR switch selects English or French while keeping QWERTY. In FR
tap é for accents. In compatible prose fields tap a suggestion to complete
a word and insert a space. The small offline dictionaries use only the
current prefix typed on the panel. Nothing is learned or saved. Sentence
capitalization follows field hints. Email fields offer @ and domain
shortcuts. Phone, number and PIN fields get dedicated keypads.

Password, PIN and sensitive hints suppress suggestions and automatic
capitalization. Apps are responsible for declaring sensitive fields and
masking their contents. The input method checks whether supplied surrounding
text is empty without decoding or forwarding the text. A focus change
invalidates queued text from the previous field. Verify specific third-party
applications, physical keyboards and touch devices before shipping.

### Desktop

**Overview** in the top bar switches between windows, including minimized
apps. Super+Tab also opens Overview in Sway. **Hub** stays beside it and toggles the inbox. The Dock starts with
**Apps**, which opens the categorized application menu. The Dock
also shows shortcuts, pinned apps and running apps.

With Hub closed, right-click or hold **Hub** for a read-only Peek. Press
Esc to dismiss it or choose **Open Hub** to interact. On compact desktop layouts you can
also lift from the bottom handle and hold without marking anything read.
Release the gesture to cancel or continue right to open Hub. Click Hub or
press Ctrl+Shift+H for the full interactive view. At 800 logical pixels wide
or above, Pin keeps the Hub beside the editor. Close or Esc restores focus.
Gestures only operate inside this preview window.

Run the automated checks without a display with the following command.

```sh
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software build/qt/bin/python tests/hub.py
```

## Default appearance

[MapleUI](../shell/MapleUI/Style.qml) loads DM Sans for shell headings, labels,
notifications and the editor. Fraunces also appears in note titles, including
the small title in Overview. The prototype uses weight 460 and optical size
44 for the note title. Both variable fonts load from local files, including
in the offline guest. The shell uses the variable axes API from Qt 6.7+.

- [DM Sans](https://github.com/google/fonts/tree/main/ofl/dmsans) and
  [Fraunces](https://github.com/google/fonts/tree/main/ofl/fraunces) ship with
  their [SIL Open Font Licenses](../shell/MapleUI/fonts/).
- The [Lucide icons](https://lucide.dev) include their
  [license](../shell/MapleUI/icons/LICENSE.txt). The North Shore landscape
  is an original maplOS wallpaper.

The shell starts in **dark mapl** on every display. Choose **light mapl**
in Settings → Appearance to switch the [shared palette](../shell/MapleTheme.qml).
The Qt boot preview always uses the dark top bar colour, even when the saved
theme is light.
Respect later user choices and propagate the preferred appearance through the
desktop portal. Test high contrast, larger text and reduced motion.

| Role | Colour | Use |
| --- | --- | --- |
| Bark | `#191617` | Canvas |
| Dark surface | `#211D1E` | Desktop top bar and Qt boot background |
| Walnut | `#272122` | Panels |
| Maple | `#E49B82` | Primary actions |
| Amber | `#DFB87D` | Secondary accents |
| Sage | `#B2C3A1` | Calendar and status accents |
| Paper | `#F5EAE0` | Primary text |

Pair colour with labels or icons. Require at least 4.5:1 contrast for regular
text and 3:1 for control boundaries and focus indicators.

## Next milestones

1. **System navigation.** Test system-wide edge recognition in a nested Sway session.
   Swipe up and release to see running app cards, hold to peek, then slide
   right to enter Hub. Reverse to cancel. Test that the top-bar Overview button
   and Super+Tab expose the same windows. Add a system-wide Control Centre
   gesture and clickable cards. Keep notification history exclusively in Hub. Preserve app scrolling and selection away from reserved edges.
2. **Unified inbox.** Integrate SMS through the modem service, email
   through an account provider, calendar invitations, calls and application
   events through the desktop notification service. Support composing and
   replying to texts and emails with explicit send actions. Route unrecognized
   app categories into Apps and include them in All categories. Deduplicate events by
   account and source ID. Offer filters, search, read state, replies and
   deep links where supported. Show a clear offline state for each provider.
   Connect Android notifications only with permission. Peeking never sends
   a read receipt.
3. **Desktop.** Provide a resizable pinned Hub, wheel scrolling,
   keyboard traversal, visible action menus and split views. A mouse alone
   must complete every task without edge drags or hover timing. Support touch
   and mouse in the same session without resetting active selections.
4. **Privacy and continuity.** Keep notification bodies hidden on locked,
   shared and newly attached displays until the user opts in. Open Hub on
   the invoking display. Restore focus on dismissal. Disconnect a monitor
   mid-reply and verify the draft survives without exposing it on another
   screen. Test screen readers, physical touchscreens and real docking.

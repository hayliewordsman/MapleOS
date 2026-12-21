# Shell roadmap

MapleOS takes inspiration from the way BlackBerry 10 let you peek at incoming
messages without leaving an app. The goal is to check an interruption and get
back to the exact line you were editing. Every essential gesture needs a
visible pointer target and a keyboard route.

![Desktop Hub pinned beside a draft](screenshots/hub-desktop.png)

## Working Qt preview

The [standalone preview](../shell/Preview.qml) has a sample Hub and an editable
note. It starts in dark mode. Data stays in memory and disappears when you quit.
Use a Linux desktop with Python 3.12 and a display. Run from the checkout root.

```sh
python3 -m venv build/qt
build/qt/bin/python -m pip install PySide6-Essentials==6.9.3
build/qt/bin/pyside6-qml shell/Preview.qml
```

| Task | Touch | Mouse | Keyboard |
| --- | --- | --- | --- |
| Preview without marking read | Slide up from the bottom bar and hold | Click Peek | Tab to Peek and press Space |
| Open Hub | Continue right and release, or tap Hub | Click Hub | Ctrl+Shift+H |
| Return to the draft | Reverse the peek or tap Close | Click Close or outside the overlay | Esc |
| Work side by side | Tap Pin on wide screens | Click Pin or Unpin | Tab to Pin and press Space |
| Change read status | Tap an inbox item | Click the item | Tab to an item and press Space |

Resize the same window below 800 logical pixels to try the overlay. A pinned
panel becomes an overlay on narrow screens. The note keeps its cursor and text.
The preview handles gestures inside its own window. It cannot intercept input
from other applications.

![Narrow Hub overlay](screenshots/hub-phone.png)

Run the automated checks without a display with the following command.

```sh
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software build/qt/bin/python tests/hub.py
```

## Default appearance

Use the [dark maple palette](../shell/MapleTheme.qml) across the shell, Hub,
settings and native controls. The first session starts dark on every display.
Respect later user choices and propagate the preferred appearance through the
desktop portal. Test high contrast, larger text and reduced motion.

| Role | Colour | Use |
| --- | --- | --- |
| Bark | `#191617` | Canvas |
| Walnut | `#272122` | Panels |
| Maple | `#E49B82` | Primary actions |
| Amber | `#DFB87D` | Secondary accents |
| Sage | `#B2C3A1` | Calendar and status accents |
| Paper | `#F5EAE0` | Primary text |

Pair colour with labels or icons. Require at least 4.5:1 contrast for regular
text and 3:1 for control boundaries and focus indicators.

## Next milestones

1. **System navigation.** Move edge recognition into a nested KWin session.
   Swipe up and release to see running app cards, hold to peek, then slide
   right to enter Hub. Reverse to cancel. Add a taskbar overview button and
   Meta+Tab, clickable cards, a top-edge settings gesture and a clickable
   status menu. Preserve app scrolling and selection away from reserved edges.
2. **Unified inbox.** Bring in mail, messages, calendar invitations and
   notifications through separate opt-in providers. Deduplicate events by
   account and source ID. Offer filters, search, read state, replies and
   deep links where supported. Show a clear offline state for each provider.
   Connect Android notifications only with permission. Peeking never sends
   a read receipt.
3. **Desktop and tablet.** Provide a resizable pinned Hub, wheel scrolling,
   keyboard traversal, visible action menus and split views. A mouse alone
   must complete every task without edge drags or hover timing. Support touch
   and mouse in the same session without resetting active selections.
4. **Privacy and continuity.** Keep notification bodies hidden on locked,
   shared and newly attached displays until the user opts in. Open Hub on
   the invoking display. Restore focus on dismissal. Disconnect a monitor
   mid-reply and verify the draft survives without exposing it on another
   screen. Test screen readers, physical touchscreens and real docking.

"""Exercise the standalone Qt Quick preview with synthetic pointer and key input."""

from pathlib import Path
import os
import tempfile

from PySide6.QtCore import QObject, QPoint, QPointF, Qt
from PySide6.QtGui import QGuiApplication, QFontInfo
from PySide6.QtQml import QQmlApplicationEngine
from PySide6 import QtQuick  # Register QQuickWindow with the QML engine.
from PySide6.QtTest import QTest

config = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = config.name
app = QGuiApplication([])
engine = QQmlApplicationEngine()
engine.load(str(Path(__file__).resolve().parents[1] / "shell" / "Preview.qml"))
window = engine.rootObjects()[0]
preferences = window.findChild(QtQuick.QQuickWindow, "settingsWindow")
QTest.qWait(100)


def item(name, parent=None):
    # Repeater delegates are children in the visual tree.
    if parent is None:
        other = preferences
        if other and other.isVisible():
            found = item(name, other.contentItem())
            if found is not None:
                return found
    parent = parent or window.contentItem()
    if parent.objectName() == name:
        return parent
    for child in parent.childItems():
        match = item(name, child)
        if match is not None:
            return match
    return None


def click(name, button=Qt.LeftButton, hold=False, parent=None):
    control = item(name, parent)
    assert control.isVisible() and control.isEnabled(), name
    center = control.mapToScene(QPointF(control.width() / 2, control.height() / 2))
    if hold:
        QTest.mousePress(window, button, pos=center.toPoint())
        QTest.qWait(app.styleHints().mousePressAndHoldInterval() + 150)
        QTest.mouseRelease(window, button, pos=center.toPoint())
    else:
        QTest.mouseClick(preferences if preferences.isVisible() else window, button, pos=center.toPoint())
    QTest.qWait(30)


def check_mark(name, expected="maplOS"):
    mark = item(name)
    assert mark.isVisible() and mark.property("name") == expected
    stem, suffix = (item(part, mark) for part in ("wordmarkStem", "wordmarkSuffix"))
    for text, family, weight in ((stem, "mapl Serif", 600), (suffix, "mapl Sans", 500)):
        font = text.property("font")
        assert font.family() == family
        assert font.weight() == weight and not font.variableAxisTags()
        assert QFontInfo(font).family() == family
    assert suffix.x() == stem.width()
    assert abs(stem.y() + stem.baselineOffset() - suffix.y() - suffix.baselineOffset()) < 0.01


def centred(name):
    popup = window.findChild(QObject, name)
    assert abs(popup.property("x") * 2 + popup.property("width") - window.width()) <= 1
    assert abs((popup.property("y") - window.property("workTop")) * 2
               + popup.property("height") - window.property("workHeight")) <= 1
    assert popup.property("y") >= window.property("workTop")

def check_dock():
    ids = ["thunderbird", "libreoffice-writer", "waydroid.org.example.chat", "wine.exe"]
    ids.extend("org.test.App" + str(i) for i in range(32))
    tasks = [dict(key=key,label=key,icon="file",tone=1,windows=[dict(id=n+1,key=key,icon="file",tone=1,label=key,title=key,focused=False,hidden=True)])
             for n,key in enumerate(ids)]
    tasks[0]["label"] = "Thunderbird"
    window.setProperty("tasks", tasks)
    QTest.qWait(180)
    assert item("dockNext").isVisible() and item("dock").width() <= window.width()
    assert item("dockthunderbird") and not item("dockThunderbird")
    assert all(item("dock" + key) for key in ids)
    assert item("docklibreoffice-writer").property("contentItem").property("artwork").endswith("writer.svg")
    click("dockNext")
    assert item("dockViewport").property("contentX") > 0
    click("dockPrevious")
    actions = []
    window.taskAction.connect(lambda ident,verb: actions.append((ident,verb)))
    click("dockwine.exe")
    assert actions == [(4, "focus")], actions
    window.setProperty("tasks", [])
    QTest.qWait(120)
    assert not item("dockNext").isVisible() and item("dockThunderbird")
    assert item("dockViewport").property("contentX") == 0
    print("PASS Dock overflow, hidden app restore, module artwork and Thunderbird grouping")


check_dock()
assert not item("dockMessages") and not item("hubInbox").property("showTexts")
assert not item("dockCalls") and not item("hubInbox").property("showCalls")
check_mark("headerWordmark")
overview, hub = item("desktopOverview"), item("hub")
assert overview.isVisible() and hub.isVisible()
assert overview.x() + overview.width() <= hub.x()
assert not item("dockOverview") and not item("dockHub")
click("desktopOverview")
assert window.findChild(QObject, "previewOverview").property("visible")
click("task-1", parent=item("overviewPanel"))
assert window.property("alongside")
click("dockApps")
centred("applications")
assert window.findChild(QObject, "applications").property("visible")
QTest.keyClick(window, Qt.Key_Escape)
QTest.qWait(100)
print("PASS pinned Hub, Overview and Dock Apps launcher")
for width, height in ((1024, 768), (1280, 720)):
    window.resize(width, height)
    QTest.qWait(200)
    click("openSystemMenu")
    centred("systemMenu")
    click("systemPower Off")
    centred("powerPrompt")
    assert item("cancelPower").hasActiveFocus()
    assert not item("confirmPower").isEnabled()  # no host service in preview
    QTest.keyClick(window, Qt.Key_Escape)
    QTest.qWait(120)
    assert not window.findChild(QObject, "powerPrompt").property("visible")
    window.openSettings("")
    QTest.qWait(250)
    nav = item("settingsNavigation")
    first, last = item("settingsAppearance"), item("settingsAbout")
    assert first.height() >= 44 and last.height() >= 44
    assert item("settingsConnections").y() - first.y() - first.height() >= 4
    assert last.property("topPadding") == last.property("bottomPadding") == 8
    for row in (last, first):
        row.forceActiveFocus(Qt.TabFocusReason)
        QTest.qWait(100)
        y = row.mapToItem(nav, QPointF()).y()
        assert 0 <= y and y + row.height() <= nav.height() + 1, (width, height, y)
    click("closeSettings")
window.resize(1280, 800)
QTest.qWait(180)
print("PASS power confirmation, Settings row insets and keyboard scrolling at VPS sizes")
click("openSystemMenu")
centred("systemMenu")
assert item("systemAbout maplOS").isVisible()
assert not window.findChild(QObject, "applications").property("visible")
QTest.keyClick(window, Qt.Key_Escape)
QTest.qWait(100)
click("dockApps")
click("category-System")
assert item("appResults").property("count") == 2
click("app-settings")
item("settingsAbout").forceActiveFocus(Qt.TabFocusReason)
QTest.qWait(120)
click("settingsAbout")
check_mark("aboutWordmark")
click("openSource")
QTest.qWait(120)
assert item("attribution").property("text") == "maplOS is based on Fedora Linux 44."
assert not item("aboutWordmark").isVisible()
click("settingsBack")
check_mark("aboutWordmark")
check_mark("companyWordmark", "mapl technologies")
click("closeSettings")
assert not window.findChild(QObject, "settingsWindow").property("visible")
click("openControls")
click("Wi-Fi", Qt.RightButton)
assert item("settingsApp").property("page") == "Connections"
assert item("radio-wifi").property("checked")
click("radio-wifi")
click("closeSettings")
click("openControls")
assert not item("Wi-Fi").property("checked")
click("Wi-Fi")
click("Do not disturb")
click("Do not disturb", hold=True)
assert item("settingsApp").property("page") == "Hub"
assert item("quietMode").property("checked")
click("quietMode")
click("closeSettings")
click("openControls")
assert not item("Do not disturb").property("checked")
click("controlSettings")
assert item("settingsApp").property("page") == "Appearance"
click("closeSettings")
print("PASS shared Settings, quick controls, right-click, hold and gear")
QTest.keyClick(window, Qt.Key_F3, Qt.AltModifier)
QTest.qWait(100)
for key in (Qt.Key_N, Qt.Key_O, Qt.Key_T):
    QTest.keyClick(window, key)
assert item("appResults").property("count") == 1
QTest.keyClick(window, Qt.Key_Return)
QTest.qWait(80)
assert not window.findChild(QObject, "applications").property("visible")
print("PASS application menu category selection, search and keyboard launch")
print("PASS maplOS typefaces, weights and shared baseline in header and About")
note = item("note")
assert window.property("uiFont") == "DM Sans"
assert item("noteTitle").property("font").family() == "Fraunces"
assert note.property("font").family() == "DM Sans"
print("PASS bundled shell and note typefaces")
if window.property("opened"):
    click("close")
note.setProperty("text", "A test draft.")
note.setProperty("cursorPosition", 9)
draft = note.property("text")
click("hub", Qt.RightButton)
assert window.property("peeking") and not window.property("opened")
click("close")
click("hub")
click("pin")
assert window.property("alongside") and note.isEnabled()
QTest.keyClick(window, Qt.Key_Escape)
assert not window.property("showing") and note.hasActiveFocus()
QTest.keyClick(window, Qt.Key_H, Qt.ControlModifier | Qt.ShiftModifier)
assert window.property("opened")
click("close")
print("PASS mouse, pin, keyboard and focus restoration")

# Compact desktop Peek remains a read-only overlay.
window.resize(768, 1024)
QTest.qWait(80)
click("hub", hold=True)
assert window.property("peeking") and not window.property("opened")
target = item("event1").mapToScene(QPointF(60, 28))
QTest.mouseClick(window, Qt.LeftButton, pos=target.toPoint())
assert window.property("unread") == 3
click("close")
assert note.hasActiveFocus()
print("PASS compact desktop Peek preserves unread count and focus")

window.resize(390, 780)
QTest.qWait(100)
touch = QTest.createTouchDevice()


def swipe(start, end, step_ms=20):
    QTest.touchEvent(window, touch, False).press(0, start, window).commit()
    for step in range(1, 9):
        point = start + (end - start) * (step / 8)
        QTest.touchEvent(window, touch, False).move(0, point, window).commit()
        QTest.qWait(step_ms)
    QTest.touchEvent(window, touch, False).release(0, end, window).commit()
    QTest.qWait(450)


def check_app():
    assert window.property("inApp") and note.isVisible()
    assert item("homeHandle").isVisible() and item("gesture").isEnabled()
    assert not any(item(name).isVisible() for name in ("tabHub", "tabOverview", "tabApps"))


def check_page(index):
    assert window.property("page") == index, window.property("page")
    assert not any(item(name).isVisible() for name in ("close", "hub", "pin", "desktopOverview"))
    assert all(item(name).isVisible() for name in ("tabHub", "tabOverview", "tabApps"))


check_page(1)
click("tabHub")
QTest.qWait(400)
check_page(0)
left, right = QPoint(42, 266), QPoint(350, 266)
for expected in [1, 2]:
    swipe(right, left)
    check_page(expected)
for expected in [1, 0]:
    swipe(left, right)
    check_page(expected)
assert window.property("unread") == 3
click("event1")
assert window.property("unread") == 2
print("PASS horizontal pagination in both directions without accidental reads")

click("tabApps")
QTest.qWait(400)
check_page(2)
click("launchNotes")
QTest.qWait(400)
check_app()
swipe(right, left)
check_app()
swipe(QPoint(190, 769), QPoint(190, 610), step_ms=75)
check_page(1)
click("tabHub")
QTest.qWait(400)
check_page(0)
click("tabOverview")
QTest.qWait(400)
click("cardNotes")
assert note.isVisible() and note.property("text") == draft and note.property("cursorPosition") == 9
assert window.property("unread") == 2
check_app()
print("PASS app hides tabs, swipe up restores Overview and retains draft")

start = QPoint(175, 765)
QTest.mousePress(window, Qt.LeftButton, pos=start)
QTest.mouseMove(window, start + QPoint(0, -80))
assert not window.property("peeking")
QTest.qWait(400)
assert window.property("peeking")
QTest.mouseRelease(window, Qt.LeftButton, pos=start + QPoint(0, -80))
assert not window.property("showing") and note.isVisible()
QTest.mousePress(window, Qt.LeftButton, pos=start)
QTest.mouseMove(window, start + QPoint(0, -80))
end = start + QPoint(120, -90)
QTest.mouseMove(window, end)
QTest.mouseRelease(window, Qt.LeftButton, pos=end)
QTest.qWait(450)
check_page(0)
window.resize(780, 390)
QTest.qWait(100)
check_page(0)
swipe(QPoint(700, 135), QPoint(45, 135))
check_page(1)
click("cardNotes")
check_app()
QTest.keyClick(window, Qt.Key_Escape)
check_page(1)
print("PASS held Peek, up-and-right gesture, landscape navigation and Escape")


window.resize(390, 780)
QTest.qWait(120)
click("tabHub")
QTest.qWait(450)
inbox = item("hubInbox")
assert inbox.property("count") == 8
click("sort")
assert inbox.property("grouped")
click("sort")
category = item("category")
assert inbox.property("showCalls")
for index, count in enumerate([8, 2, 2, 1, 1, 2]):
    category.setProperty("currentIndex", index)
    QTest.qWait(30)
    assert inbox.property("count") == count
category.setProperty("currentIndex", 2)
click("filterUnread")
assert inbox.property("count") == 1
click("filterFlagged")
assert inbox.property("count") == 1
click("flag2")
assert inbox.property("count") == 0
click("filterAll")
assert inbox.property("count") == 2
print("PASS notification sources, grouping, status filters and flag state")

for index, tab in enumerate(["tabHub", "tabOverview", "tabApps"]):
    click(tab)
    QTest.qWait(400)
    swipe(QPoint(180, 4), QPoint(180, 210))
    assert window.property("controlsOpen"), tab
    check_page(index)
    assert window.property("unread") == 2
    click("done")
    assert not window.property("controlsOpen")
    check_page(index)
click("launchMessages")
QTest.qWait(450)
check_page(0)
assert inbox.property("category") == "Texts"
print("PASS top swipe only opens Control Centre and preserves page")

def luminance(color):
    channels = (color.redF(), color.greenF(), color.blueF())
    return sum((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) * weight
               for v, weight in zip(channels, (0.2126, 0.7152, 0.0722)))


theme = window.findChild(QObject, "theme")
for surface in ("canvas", "panel", "raised", "line"):
    for text in ("ink", "muted", "maple", "amber", "sage"):
        ratio = (luminance(theme.property(text)) + 0.05) / (luminance(theme.property(surface)) + 0.05)
        assert ratio >= 4.5, (surface, text, ratio)
print("PASS text contrast on dark surfaces including hover")

# A 2x device scale maps these logical dimensions to the 716 × 720 panel.
window.resize(358, 360)
QTest.qWait(160)
check_page(0)
click("tabOverview")
QTest.qWait(450)
click("cardNotes")
check_app()
swipe(QPoint(180, 5), QPoint(180, 150))
assert window.property("controlsOpen") and not item("tabApps").isVisible()
assert not item("openSystemMenu").isVisible()
click("done")
check_app()
click("gesture")
check_page(1)
click("cardNotes")
check_app()
swipe(QPoint(179, 350), QPoint(180, 250))
check_page(1)
click("tabHub")
QTest.qWait(450)
check_page(0)
print("PASS Keys handle tap, upward swipe and Control Centre return")
click("tabApps")
QTest.qWait(400)
click("launchSettings")
QTest.qWait(400)
assert window.property("inApp") and not item("tabApps").isVisible()
click("settingsHub")
click("showPreviews")
click("showBadges")
assert not item("showPreviews").property("checked") and not item("showBadges").property("checked")
click("settingsBack")
click("settingsSearch")
for key in (Qt.Key_A, Qt.Key_B, Qt.Key_O):
    QTest.keyClick(window, key)
QTest.qWait(120)
assert not item("settingsHub")
click("settingsAbout")
check_mark("aboutWordmark")
click("openSource")
QTest.qWait(120)
assert item("attribution").property("text") == "maplOS is based on Fedora Linux 44."
assert not item("aboutWordmark").isVisible()
click("settingsBack")
check_mark("aboutWordmark")
check_mark("companyWordmark", "mapl technologies")
swipe(QPoint(175, 4), QPoint(175, 175))
assert window.property("controlsOpen")
click("done")
check_mark("aboutWordmark")
check_mark("companyWordmark", "mapl technologies")
QTest.keyClick(window, Qt.Key_Escape)
QTest.qWait(100)
assert item("settingsAbout").isVisible() and window.property("inApp")
click("gesture")
check_page(1)
click("tabHub")
QTest.qWait(400)
assert item("event1").parentItem().property("summary") == "Texts"
print("PASS Settings, nested About, Control Centre return and Hub preview privacy")
category.setProperty("currentIndex", 0)
click("reply2")
pane = item("replyPane")
body = item("replyBody")
assert pane.isVisible() and body.hasActiveFocus()
assert window.property("unread") == 1
assert not item("sendReply").isEnabled()
body.setProperty("text", "Reserved for two")
click("replyBack")
click("reply1")
assert body.property("text") == ""
body.setProperty("text", "At nine")
QTest.keyClick(window, Qt.Key_Escape)
assert not pane.isVisible() and window.property("opened")
click("reply2")
assert body.property("text") == "Reserved for two"
QTest.keyClick(window, Qt.Key_Return, Qt.ControlModifier)
assert pane.property("previous") == "Reserved for two" and not body.property("text")
click("replyBack")
click("reply1")
assert body.property("text") == "At nine"
click("sendReply")
assert pane.property("previous") == "At nine"
click("tabOverview")
QTest.qWait(420)
check_page(1)
click("tabHub")
QTest.qWait(420)
check_page(0)
assert pane.property("previous") == "At nine"
click("replyBack")
window.resize(1440, 900)
QTest.qWait(160)
click("reply2")
assert pane.isVisible() and pane.property("previous") == "Reserved for two"
click("replyBack")
assert not pane.isVisible()
print("PASS square display, isolated reply drafts, local send preview and desktop replies")

"""Integration test for maplOS on a private Wayland seat."""
import subprocess
import sys

from PySide6.QtCore import QPointF
from PySide6.QtQuick import QQuickItem, QQuickWindow
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from docking import Session, capture, directory, sway, views, wait_for
from wayland_pointer import Pointer

app = QGuiApplication([])
app.setDesktopFileName("org.mapleos.Session")
engine = QQmlApplicationEngine()
engine.load(str(directory / "Continuity.qml"))
root = engine.rootObjects()[0]
session = Session(app, root)
touch = QTest.createTouchDevice()
output = "HEADLESS-1"


def tap(window, point):
    QTest.touchEvent(window, touch, False).press(0, point, window).commit()
    QTest.qWait(60)
    QTest.touchEvent(window, touch, False).release(0, point, window).commit()
    QTest.qWait(500)


try:
    wait_for(lambda: views().get("Maple Handset", {}).get("focused"), "handset")
    QTest.qWait(500)
    root.editNote()
    QTest.qWait(400)
    note = root.property("note")
    pt = note.mapToScene(QPointF(35, 21)).toPoint()
    tap(root, pt)
    wait_for(lambda: root.height() < 800, "keyboard did not reserve space")
    capture("keyboard", output)
    pointer = Pointer()
    # A new, empty draft already enables sentence capitalization.
    assert note.property("text") == ""
    for x, y in [(208, 695), (259, 643), (150, 812), (156, 640), (364, 640)]:
        pointer.press(x, y)
    assert note.hasActiveFocus() and note.property("text") == "Hi ", note.property("text")
    pointer.press(352, 753)
    pointer.press(39, 751)
    pointer.press(19, 640)
    pointer.press(54, 640)
    assert note.property("text") == "Hi QW"
    pointer.press(352, 753)
    pointer.press(364, 640)
    pointer.press(364, 640)
    draft = "Meet me at the footbridge "
    note.setProperty("text", draft)
    note.setProperty("cursorPosition", len(draft))
    pointer.press(86, 814)
    pointer.event(1, 5, 5, 390, 844)
    capture("emoji", output)
    pointer.press(293, 753)
    assert note.property("text") == draft + "🍁", note.property("text")
    draft = "Meet me at the footbridge at "
    note.setProperty("text", draft)
    note.setProperty("cursorPosition", len(draft))
    pointer.press(22, 814)
    pointer.event(1, 5, 5, 390, 844)
    capture("numbers", output)
    pointer.press(60, 640)
    pointer.press(31, 750)
    pointer.event(1, 5, 5, 390, 844)
    capture("symbols", output)
    pointer.press(22, 640)
    pointer.press(303, 814)
    pointer.press(356, 697)
    assert note.property("text") == draft + "2[.\n", note.property("text")
    note.setProperty("text", draft + "2 pm.")
    pointer.press(22, 814)
    pointer.press(360, 814)
    pointer.event(1, 5, 5, 390, 844)
    capture("hold", output)
    assert root.property("keyboardOpen"), "stray tap hid the keyboard"
    pointer.press(360, 814, dx=-90, hold=400)
    assert root.property("keyboardOpen"), "sliding off should cancel dismissal"
    pointer.press(360, 814, hold=420)
    wait_for(lambda: root.height() == 844, "keyboard did not release space")
    print("PASS touch field, Shift, text, delete, emoji, numbers, symbols, Enter, guarded dismiss", flush=True)

    client = subprocess.Popen([sys.executable, "-c", """
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
app = QGuiApplication([])
app.setDesktopFileName("org.mapl.Test")
engine = QQmlApplicationEngine()
engine.loadData(b'''import QtQuick
Window {
    visible: true
    width: 340; height: 600
    title: "Client " + edit.text
    TextEdit { id: edit; anchors.fill: parent; focus: true }
}''')
app.exec()
"""])
    try:
        wait_for(lambda: session.tracker.rows, "missing Wayland client")
        ident = next(iter(session.tracker.rows))
        def focus_client():
            session.tracker.perform(ident, "focus")
            wait_for(lambda: session.touch.last["edges"], "missing edge gestures")
            QTest.qWait(450)

        focus_client()
        wait_for(lambda: root.property("keyboardOpen"), "automatic keyboard")
        assert session.touch.last["protocol"] and session.touch.ime.virtual
        QTest.qWait(300)
        pointer.press(22, 640)
        wait_for(lambda: session.tracker.rows[ident]["title"] == "Client q", "external typing")
        pointer.press(360, 814, hold=420)
        QTest.qWait(350)
        pointer.press(195, 830, dy=-120)
        wait_for(lambda: session.tracker.rows[ident]["hidden"], "Overview swipe")
        assert root.property("page") == 1 and not root.property("inApp")
        focus_client()
        if root.property("keyboardOpen"):
            pointer.press(360, 814, hold=420)
            QTest.qWait(350)
        pointer.press(160, 830, dx=120, dy=-125)
        wait_for(lambda: root.property("page") == 0, "Hub swipe")
        focus_client()
        pointer.press(150, 6, dy=120)
        wait_for(lambda: root.property("controlsOpen"), "Control Centre swipe")
        root.setControls(False)
        print("PASS independent Wayland app, automatic typing, Overview, Hub, Control Centre", flush=True)
    finally:
        client.terminate()
        client.wait(timeout=5)

    root.setProperty("touchPrimary", True)
    sway("output HEADLESS-1 mode 1180x820")
    wait_for(lambda: root.property("tablet"), "tablet profile")
    QTest.qWait(550)
    root.openSettings("Appearance")
    wait_for(lambda: views().get("mapl Settings", {}).get("focused"), "Settings")
    settings = root.findChild(QQuickWindow, "settingsWindow")
    search = root.findChild(QQuickItem, "settingsSearch")
    QTest.qWait(400)
    original = views()["mapl Settings"]["rect"]
    tap(settings, search.mapToScene(QPointF(55, 16)).toPoint())
    wait_for(lambda: root.height() < 800, "tablet keyboard")
    QTest.qWait(350)
    capture("tablet-keyboard", output)
    resized = views()["mapl Settings"]["rect"]
    assert resized["y"] + resized["height"] < root.height(), resized
    assert root.property("tablet")
    pointer.press(169, 577, 1180, 820)
    assert search.property("text") == "q"
    pointer.press(995, 784, 1180, 820, hold=420)
    wait_for(lambda: views()["mapl Settings"]["rect"] == original, "restore floating window")
    search.setProperty("text", "")
    pointer.press(839, 277, 1180, 820)
    wait_for(lambda: root.property("officeLight"), "light mapl")
    sway("output HEADLESS-1 mode 768x1024")
    wait_for(lambda: root.width() == 768, "portrait")
    QTest.qWait(600)
    sway('[title="^mapl Settings$"] focus')
    QTest.qWait(350)
    tap(settings, search.mapToScene(QPointF(55, 16)).toPoint())
    wait_for(lambda: root.height() < 1000, "portrait keyboard")
    capture("portrait-keyboard", output)
    sway("output HEADLESS-1 mode 1180x820")
    wait_for(lambda: root.width() == 1180 and not root.property("keyboardOpen"), "rotation dismiss")
    print("PASS tablet keyboard placement, restore, light mapl and rotation")
    root.closeSettingsWindow()
    sway("output HEADLESS-1 mode 716x720 scale 2")
    wait_for(lambda: root.width() == 358 and root.property("mobile"), "compact phone")
    QTest.qWait(550)
    root.editNote()
    QTest.qWait(400)
    note.forceActiveFocus()
    root.keyboardRequested.emit()
    wait_for(lambda: root.height() < 310, "compact keyboard")
    capture("compact", output)
    pointer.press(28, 340, 358, 360)
    pointer.press(18, 250, 358, 360)
    assert "1" in note.property("text"), "compact ?123 did not open numbers"
    assert root.height() >= 180
    root.keyboardRequested.emit()
    wait_for(lambda: root.height() == 360, "compact keyboard restore")
    print("PASS 2x scaling and compact phone keyboard")
finally:
    session.touch.stop()
    session.tracker.stop()
    session.stop_devices()

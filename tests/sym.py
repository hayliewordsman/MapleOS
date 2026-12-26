"""Exercise the Keys-only panel through a device-scoped Sway binding."""
import subprocess
import sys

from PySide6.QtCore import QPointF
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest
from docking import Session, capture, directory, views, wait_for
from wayland_pointer import Pointer
import input_method

# Use the test compositor’s virtual seat as a simulated built-in Sym key.
app = QGuiApplication([])
app.setDesktopFileName("org.mapleos.Session")
pointer = Pointer()
input_method.KEYMAP = input_method.KEYMAP.replace(b"<ESC>=9;", b"<FK24>=202; <ESC>=9;").replace(
    b"key <ESC>", b"key <FK24> { [ F24 ] }; key <ESC>")
input_method.SPECIAL["sym"] = 194
engine = QQmlApplicationEngine()
engine.load(str(directory / "Continuity.qml"))
root = engine.rootObjects()[0]
session = Session(app, root)
panel = session.touch
output = "HEADLESS-1"


def sym(opened):
    assert panel.ime.special("sym")
    wait_for(lambda: panel.active == opened, "Sym did not toggle the panel")
    wait_for(lambda: root.height() < 240 if opened else root.height() == 360, "panel reservation")
    QTest.qWait(300)
    if opened:
        assert panel.last["symbolsOnly"] and "mode" not in panel.last


def press(x, y):
    pointer.press(x, y, 358, 360)


client = None
try:
    wait_for(lambda: views().get("Maple Handset", {}).get("focused"), "handset ready")
    wait_for(lambda: panel.binding, "device binding")
    assert root.property("symbolsOnly") and not panel.auto
    assert not root.findChild(QQuickItem, "toggleKeyboard").isVisible()
    root.editNote()
    QTest.qWait(500)
    note = root.property("note")
    point = note.mapToScene(QPointF(30, 15)).toPoint()
    device = QTest.createTouchDevice()
    QTest.touchEvent(root, device, False).press(0, point, root).commit()
    QTest.touchEvent(root, device, False).release(0, point, root).commit()
    QTest.qWait(350)
    assert note.hasActiveFocus() and not panel.active
    root.keyboardRequested.emit()
    QTest.qWait(150)
    assert not panel.active
    capture("typing", output)
    note.setProperty("text", "See you at the trailhead ")
    note.setProperty("cursorPosition", len(note.property("text")))
    sym(True)
    capture("symbols", output)
    press(25, 255)
    wait_for(lambda: note.property("text").endswith("@"), "symbol input")
    press(298, 222)
    capture("extended", output)
    press(25, 255)
    wait_for(lambda: note.property("text").endswith("@£"), "second symbol page")
    press(135, 222)
    capture("emoji", output)
    press(25, 255)
    wait_for(lambda: note.property("text").endswith("@£😀"), "emoji input")
    sym(False)
    assert note.hasActiveFocus()
    print("PASS Sym-only native input, page switch, emoji and focus restoration", flush=True)
    client = subprocess.Popen([sys.executable, "-c", """
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
app = QGuiApplication([])
app.setDesktopFileName("org.mapl.SymTest")
engine = QQmlApplicationEngine()
engine.loadData(b'''import QtQuick
Window {
    visible: true
    width: 340; height: 350
    title: entry.text === "@" ? "Received" : "Waiting"
    TextInput { id: entry; anchors.fill: parent; focus: true; inputMethodHints: Qt.ImhEmailCharactersOnly }
}''')
app.exec()
"""])
    wait_for(lambda: panel.epoch is not None, "external editor not ready")
    QTest.qWait(500)
    assert not panel.active
    press(332, 344)
    assert not panel.active
    sym(True)
    press(25, 255)
    wait_for(lambda: session.tracker.rows[panel.owner]["title"] == "Received", "external symbol")
    sym(False)
    print("PASS external Wayland field, hidden keyboard shortcut and Sym delivery")
finally:
    if client:
        client.terminate()
        client.wait(timeout=5)
    panel.stop()
    session.tracker.stop()
    session.stop_devices()

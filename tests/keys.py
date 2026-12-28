"""Exercise the Maple Keys session with two isolated Linux input streams."""

import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from PySide6.QtCore import QObject, QPoint, QPointF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest

ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) == 1:
    # A second process proves that completion and choices survive restart.
    with tempfile.TemporaryDirectory() as config:
        env = dict(os.environ, XDG_CONFIG_HOME=config, QT_QPA_PLATFORM="offscreen",
                   QT_QUICK_BACKEND="software")
        env.pop("QT_QPA_EVDEV_KEYBOARD_PARAMETERS", None)
        for stage in ("initial", "restart"):
            subprocess.run([sys.executable, __file__, stage], check=True, env=env)
    sys.exit(0)

# Real Qt evdev decoders read only synthetic events from pipes. Pipes have
# no LED ioctl, so Qt can report "Failed to query led states" here.
keymap = Path(os.environ["XDG_CONFIG_HOME"]) / "strip.qmap"
keymap.write_bytes(subprocess.check_output(["sh", ROOT / "image/graphical/strip-keymap.sh"]))
strip_in, strip = os.pipe()
keyboard_in, keyboard = os.pipe()
app = QGuiApplication(["keys-test", "-plugin", f"evdevkeyboard:/dev/fd/{strip_in}:keymap={keymap}",
                       "-plugin", f"evdevkeyboard:/dev/fd/{keyboard_in}"])
engine = QQmlApplicationEngine()
engine.load(str(ROOT / "shell/MapleKeys.qml"))
window = engine.rootObjects()[0]
QTest.qWait(120)
setup = window.findChild(QObject, "keySetup")
note = window.findChild(QQuickItem, "note")
touch = QTest.createTouchDevice()


def find(name, parent=None):
    parent = parent or window.contentItem()
    if parent.objectName() == name:
        return parent
    for child in parent.childItems():
        result = find(name, child)
        if result is not None:
            return result
    return None


def click(name):
    item = find(name)
    assert item and item.isVisible() and item.isEnabled(), name
    center = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
    QTest.mouseClick(window, Qt.LeftButton, pos=center.toPoint())
    QTest.qWait(60)


def press(code, device=strip, values=(1, 0)):
    for value in values:
        os.write(device, struct.pack("llHHi", 0, 0, 1, code, value))
        QTest.qWait(25)
    QTest.qWait(80)


def back():
    QTest.touchEvent(window, touch, False).press(0, QPoint(3, 151), window).commit()
    for x in range(10, 140, 12):
        QTest.touchEvent(window, touch, False).move(0, QPoint(x, 151), window).commit()
        QTest.qWait(16)
    QTest.touchEvent(window, touch, False).release(0, QPoint(140, 151), window).commit()
    QTest.qWait(150)


if sys.argv[1] == "initial":
    assert window.property("configuringKeys")
    assert setup.property("triangle") == setup.property("square") == "off"
    assert find("assign-sensor") is None
    click("assign-triangle")
    back()
    assert setup.property("choosing") == ""
    click("assign-triangle")
    click("pick-hub")
    click("assign-square")
    click("pick-notes")
    press(580)
    assert not window.property("inApp")
    click("saveKeys")
    assert not window.property("configuringKeys")
    click("tabApps")
    QTest.qWait(400)
    click("launchSettings")
    QTest.qWait(400)
    click("settingsHub")
    click("showBadges")
    click("showPreviews")
    click("settingsBack")
    click("settingsKeys")
    assert window.property("configuringKeys")
    click("cancelKeys")
    QTest.qWait(650)
    print("PASS first-run assignments and Back gesture")
else:
    assert not window.property("configuringKeys")
    click("tabApps")
    QTest.qWait(400)
    click("launchSettings")
    QTest.qWait(400)
    click("settingsHub")
    assert not find("showBadges").property("checked")
    assert not find("showPreviews").property("checked")
    click("gesture")
    print("PASS Settings preferences survived restart")
    press(580)
    QTest.qWait(400)
    assert window.property("inApp") and note.hasActiveFocus()
    note.setProperty("text", "Keyboard test draft")
    note.setProperty("cursorPosition", 9)
    for code in (102, 172, 28, 57, 272):  # Home, Homepage, Enter, Space, mouse button
        press(code, values=(1, 2, 0))
    assert window.property("inApp") and note.property("cursorPosition") == 9
    press(102, keyboard)
    assert note.property("cursorPosition") == 0
    back()
    assert not window.property("inApp") and window.property("page") == 1
    press(158)
    QTest.qWait(400)
    assert window.property("page") == 0
    print("PASS restored keys, scanner isolation and normal external Home")
    click("openControls")
    click("editKeys")
    click("assign-square")
    click("pick-off")
    click("cancelKeys")
    press(580)
    QTest.qWait(400)
    assert window.property("inApp")
    click("openControls")
    click("editKeys")
    click("assign-square")
    click("pick-off")
    click("assign-triangle")
    click("pick-controls")
    click("saveKeys")
    press(580)
    assert window.property("inApp") and not window.property("controlsOpen")
    press(158, values=(1, 2, 0))
    assert window.property("controlsOpen")
    print("PASS cancellation, reassignment, Off and repeat suppression")

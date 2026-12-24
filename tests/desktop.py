"""Check theme selection, desktop context actions and local folder navigation."""

from pathlib import Path
import os
import tempfile

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6 import QtQuick  # Register QQuickWindow with the QML engine.
from PySide6.QtTest import QTest

config = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = config.name
os.environ["HOME"] = config.name
(Path(config.name) / "Journals").mkdir()
(Path(config.name) / "Journals" / "Maple.txt").write_text("Maple")
app = QGuiApplication([])
engine = QQmlApplicationEngine()
engine.load(str(Path(__file__).resolve().parents[1] / "shell" / "SessionReview.qml"))
window = engine.rootObjects()[0]
window.resize(1440, 900)
QTest.qWait(100)


def item(name, parent=None):
    # Repeater delegates are children in the visual tree.
    parent = parent or window.contentItem()
    if parent.objectName() == name:
        return parent
    for child in parent.childItems():
        match = item(name, child)
        if match is not None:
            return match
    return None


def click(name):
    control = item(name)
    assert control.isVisible() and control.isEnabled(), name
    center = control.mapToScene(QPointF(control.width() / 2, control.height() / 2))
    QTest.mouseClick(window, Qt.LeftButton, pos=center.toPoint())
    QTest.qWait(250)


assert window.property("scene") == "boot"
for _ in range(60):
    if window.property("scene") == "login":
        break
    QTest.qWait(100)
assert window.property("scene") == "login"
click("enterPreview")
assert window.property("scene") == "desktop"
QTest.keyClick(window, Qt.Key_L, Qt.ControlModifier | Qt.AltModifier)
QTest.qWait(200)
assert window.property("scene") == "lock"
QTest.mouseClick(window, Qt.LeftButton, pos=QPoint(720, 600))
QTest.qWait(200)
assert window.property("scene") == "login"
click("enterPreview")
assert window.property("scene") == "desktop"
print("PASS startup, login and lock design transitions")

click("dockSettings")
click("settingsAppearance")
click("lightMode")
assert item("lightMode").property("chosen")
click("darkMode")
assert item("darkMode").property("chosen")
click("closeSettings")
QTest.qWait(250)
QTest.mouseClick(window, Qt.RightButton, pos=QPoint(1070, 252))
QTest.qWait(160)
click("context1")
QTest.qWait(350)
assert window.property("paired")
click("file-Journals")
QTest.qWait(150)
assert item("file-Maple.txt").isVisible()
item("fileFilter").setProperty("text", "pine")
assert not item("file-Maple.txt").isVisible()
click("parentFolder")
QTest.qWait(150)
assert item("file-Journals").isVisible()
print("PASS both themes, desktop menu, folder navigation and filtering")

"""Check theme selection, desktop context actions and local folder navigation."""

from pathlib import Path
import os
import tempfile

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtQml import QQmlApplicationEngine
from PySide6 import QtQuick  # Register QQuickWindow with the QML engine.
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtTest import QTest

config = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = config.name
os.environ["HOME"] = config.name
(Path(config.name) / "Journals").mkdir()
(Path(config.name) / "Journals" / "Maple.txt").write_text("Maple")
app = QGuiApplication([])
root = Path(__file__).resolve().parents[1]
leaf = root / "shell/maple.svg"
brand = root / "docs/brand"
assert leaf.read_bytes() == (brand / "maple-logomark.svg").read_bytes()
for asset in (leaf, brand / "maple-logomark-black.svg", brand / "maple-logomark-white.svg"):
    renderer = QSvgRenderer(str(asset))
    image = QImage(400, 400, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    with QPainter(image) as painter:
        renderer.render(painter)
    # A solid blade, clear centre and two clear branching veins.
    assert image.pixelColor(160, 180).alpha() == 255
    for x, y in ((200, 200), (160, 230), (240, 230)):
        assert image.pixelColor(x, y).alpha() == 0, asset
print("PASS standalone and shell leaves have transparent veins")

engine = QQmlApplicationEngine()
engine.load(str(root / "shell" / "SessionReview.qml"))
window = engine.rootObjects()[0]
preferences = window.findChild(QtQuick.QQuickWindow, "settingsWindow")
window.resize(1440, 900)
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


def click(name):
    control = item(name)
    assert control.isVisible() and control.isEnabled(), name
    center = control.mapToScene(QPointF(control.width() / 2, control.height() / 2))
    QTest.mouseClick(preferences if preferences.isVisible() else window, Qt.LeftButton, pos=center.toPoint())
    QTest.qWait(250)


assert window.property("scene") == "boot"
boot_colour = window.grabWindow().pixelColor(20, 20)
assert boot_colour.name() == "#211d1e"
for _ in range(60):
    if window.property("scene") == "login":
        break
    QTest.qWait(100)
assert window.property("scene") == "login"
click("enterPreview")
assert window.property("scene") == "desktop"
screen = window.grabWindow()
assert screen.pixelColor(screen.width() // 2, 20) == boot_colour
print("PASS boot background matches the dark mapl top bar")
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
assert item("darkMode").property("modelData") == "dark mapl"
assert item("lightMode").property("modelData") == "light mapl"
click("lightMode")
assert item("lightMode").property("chosen")
click("darkMode")
assert item("darkMode").property("chosen")
item("settingsAbout").forceActiveFocus(Qt.TabFocusReason)
QTest.qWait(120)
click("settingsAbout")
assert item("aboutVersion").property("text") == "Version 1.0.0-beta.7"
item("settingsApp").select("Users")
QTest.qWait(150)
assert item("remoteUsername").isVisible()
click("remoteNavigate")
assert item("remoteSummary").isVisible() and item("remoteUsername") is None
print("PASS desktop account and remote settings navigation")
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

# Test the desktop shortcut and the actual helper through its validation-only path.
import sys
sys.path.insert(0, str(root / "image/atomic"))
from services import Services
os.environ["XDG_DATA_HOME"] = config.name
backend = Services(window)
window.setProperty("services", backend)
window.setProperty("liveSession", True)
window.setProperty("deviceState", {"network": "offline", "offlineEthernet": "ens18"})
QTest.qWait(200)
click("setupEthernet")
assert item("wiredAddress").isVisible()
assert item("wiredDNS").property("text") == "1.1.1.1, 1.0.0.1"
assert not item("testEthernet").isEnabled()
for field, value in [("wiredAddress","192.0.2.34"),("wiredMask","255.255.248.0"),("wiredGateway","invalid")]:
    item(field).setProperty("text", value)
click("testEthernet")
for _ in range(50):
    if not backend.ethernetBusy:
        break
    QTest.qWait(50)
assert "gateway" in item("wiredResult").property("text"), backend.ethernetMessage
window.setProperty("deviceState", {"network":"ethernet"})
QTest.qWait(100)
assert not item("setupEthernet").isVisible() and not item("wiredAddress").isVisible()
backend.stop()
print("PASS desktop Ethernet setup, editable DNS defaults and invalid input handling")

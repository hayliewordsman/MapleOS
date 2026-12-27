"""Thunderbird entry points, App Market and channel choices with isolated local fixtures."""

import os
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "image/atomic"))
from services import Services

home = tempfile.TemporaryDirectory()
os.environ.update(HOME=home.name, XDG_DATA_HOME=home.name, XDG_CONFIG_HOME=home.name)
app = QGuiApplication([])
engine = QQmlApplicationEngine()
engine.load(str(root / "shell/Preview.qml"))
window = engine.rootObjects()[0]
settings = window.findChild(QQuickWindow, "settingsWindow")
personal = window.findChild(QQuickWindow, "personalWindow")
backend = Services()
window.setProperty("services", backend)


def find(name, item=None):
    if item is None:
        for target in (settings, personal, window):
            if target.isVisible():
                result = find(name, target.contentItem())
                if result:
                    return result
        return None
    if item.objectName() == name and item.isVisible():
        return item
    for child in item.childItems():
        result = find(name, child)
        if result:
            return result


def click(name):
    item = find(name)
    assert item and item.isEnabled(), name
    centre = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
    QTest.mouseClick(
        settings if settings.isVisible() else personal if personal.isVisible() else window,
        Qt.LeftButton,
        Qt.NoModifier,
        centre.toPoint(),
    )
    QTest.qWait(100)


def shot(name, target=window):
    QTest.qWait(285)
    if os.getenv("MAPLE_CAPTURES"):
        assert target.grabWindow().save(str(Path(os.environ["MAPLE_CAPTURES"]) / (name + ".png")))


window.resize(390, 844)
QTest.qWait(300)
assert not window.property("inApp")
window.openSettings("Hub")
QTest.qWait(300)
assert find("openThunderbird") and not find("addAccount")
shot("hub-settings")
window.showOverview()
window.openPersonal("App Market")
QTest.qWait(280)
assert find("searchMarket")
shot("app-market")
window.closePersonal()
window.showOverview()
window.resize(1280, 800)
QTest.qWait(350)
click("openSystemMenu")
shot("system")
click("systemSystem Update")
QTest.qWait(200)
assert find("channel2").property("selected")
click("channel0")
click("channel1")
assert find("channel0").property("selected")
click("cancelChannel")
QTest.qWait(180)
assert find("channel0").property("selected")
click("channel1")
click("confirmChannel")
QTest.qWait(180)
assert find("channel1").property("selected")
click("channel2")
shot("warning", settings)
click("confirmChannel")
QTest.qWait(180)
assert find("channel2").property("selected")
shot("channels", settings)
click("closeSettings")
click("dockApps")
shot("launcher")
QTest.keyClick(window, Qt.Key_Escape)
QTest.qWait(150)
window.openPersonal("App Market")
shot("market", personal)
assert personal.isVisible()
window.closePersonal()
assert find("dockThunderbird") and not find("dockMail")
print("PASS Thunderbird launcher, Hub settings, App Market and update channel warnings")

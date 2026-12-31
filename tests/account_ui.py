"""Thunderbird entry points, App Market and channel choices with isolated local fixtures."""

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QPointF, Qt, Slot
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
bundles = patch("android.bundle_issue", return_value="")
bundles.start()
class TestServices(Services):
    @Slot(str, str)
    def software(self, action, key):
        if action in ("restart", "poweroff"):
            power_requests.append((action, key))
        else:
            super().software(action, key)


power_requests = []
backend = TestServices()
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
for label, action in (("Restart", "restart"), ("Power Off", "poweroff")):
    before = list(power_requests)
    click("openSystemMenu")
    click("system" + label)
    assert find("confirmPower").property("text") == label
    assert find("cancelPower").hasActiveFocus()
    click("cancelPower")
    assert power_requests == before
    click("openSystemMenu")
    click("system" + label)
    click("confirmPower")
    assert power_requests == before + [(action, "")]
    assert not find("confirmPower").isEnabled()
    click("cancelPower")
with patch.dict(os.environ, MAPL_REMOTE_SESSION="1"):
    remote = TestServices()
    window.setProperty("services", remote)
    QTest.qWait(150)
    click("openSystemMenu")
    assert not find("systemPower Off") and not find("systemRestart")
    QTest.keyClick(window, Qt.Key_Escape)
    QTest.qWait(150)
    window.setProperty("services", backend)
    remote.stop()
print("PASS local-only, confirmed power controls with simulated requests")
click("openSystemMenu")
shot("system")
click("systemSystem Update")
QTest.qWait(200)
target = find("settingsSystem Update")
nav = find("settingsNavigation")
assert 0 <= target.mapToItem(nav, QPointF()).y() <= nav.height() - target.height() + 1
assert find("channel1").property("selected")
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
advanced = find("advancedUpdates")
version_row = find("systemVersionRow")
gap = version_row.mapToScene(QPointF()).y() - advanced.mapToScene(QPointF(0, advanced.height())).y()
assert gap >= 16, gap
assert not find("installUpdate")
offer = dict(tag="v1.0.0-beta.2", arch="x86_64", channel=2, size=4400000000, token="a"*64)
backend.offer = offer
backend.softwareChanged.emit()
QTest.qWait(200)
shot("offer", settings)
assert find("channel0").mapToScene(QPointF(0, 0)).y() >= 120
click("installUpdate")
QTest.qWait(150)
shot("install", settings)
click("cancelInstall")
QTest.qWait(150)
assert not backend.softwareBusy
click("installUpdate")
backend.offer = dict(offer, token="b"*64)
backend.softwareChanged.emit()
QTest.qWait(150)
assert not find("confirmInstall").isEnabled()
click("cancelInstall")
QTest.qWait(180)
click("channel0")
assert not find("installUpdate")
backend.offer = {}
backend.restartPending = True
backend.softwareChanged.emit()
QTest.qWait(150)
assert not find("checkUpdate")
click("restartUpdate")
QTest.qWait(150)
shot("restart", settings)
click("cancelInstall")
QTest.qWait(180)
assert not backend.softwareBusy
backend.restartPending = False
backend.softwareChanged.emit()
QTest.qWait(150)
print("PASS verified offer, cancellation, stale target, channel filtering and restart prompt")
click("advancedUpdates")
assert not find("restoreStable").isEnabled() and not find("restorePrevious")
previous = dict(digest="sha256:" + "a" * 64)
stable = dict(digest="sha256:" + "b" * 64, version="1.0.0")
window.setProperty("simulated", dict(recovery=dict(previous=previous, stable=stable)))
QTest.qWait(240)
assert find("restoreStable").isEnabled() and find("restorePrevious").isEnabled()
shot("advanced", settings)
click("restoreStable")
QTest.qWait(200)
assert find("cancelRollback") and find("confirmRollback")
shot("rollback", settings)
click("cancelRollback")
QTest.qWait(200)
assert not backend.softwareBusy and not find("confirmRollback")
click("restorePrevious")
window.setProperty("simulated", dict(recovery={}))
QTest.qWait(200)
assert not find("confirmRollback").isEnabled()
click("cancelRollback")
QTest.qWait(150)
print("PASS unavailable rollback, stable and previous targets, cancellation and changed target")

click("closeSettings")
click("dockApps")
shot("launcher")
QTest.keyClick(window, Qt.Key_Escape)
QTest.qWait(150)
window.openPersonal("App Market")
shot("market", personal)
assert personal.isVisible()
# Native windows leave a transparent margin for the software-rendered shadow.
image = personal.grabWindow()
assert not image.isNull()
y = image.height() // 2
alpha = [image.pixelColor(x, y).alpha() for x in range(14)]
assert alpha[0] == 0 and 0 < alpha[9] < alpha[12] and alpha[13] == 255, alpha
assert all(x <= y for x, y in zip(alpha, alpha[1:])), alpha
assert find("storeStatus-com.aurora.store").property("text") == "Android · Included with maplOS"
click("store-com.aurora.store")
shot("android-confirm", personal)
assert find("startAndroid") and not backend.softwareBusy
click("store-com.aurora.store")
assert not find("startAndroid")
backend.androidFallback = "com.aurora.store"
backend.softwareChanged.emit()
QTest.qWait(100)
assert find("androidDesktop")
backend.androidFallback = ""
backend.softwareChanged.emit()
click("searchMarket")
assert find("searchMarket").hasActiveFocus()
for key in (Qt.Key_F, Qt.Key_Minus, Qt.Key_D, Qt.Key_R, Qt.Key_O, Qt.Key_I, Qt.Key_D):
    QTest.keyClick(personal, key)
assert find("searchMarket").property("text") == "f-droid"
assert not find("store-com.aurora.store")
QTest.qWait(200)
click("store-org.fdroid.fdroid")
assert find("startAndroid") and not backend.softwareBusy
click("store-org.fdroid.fdroid")
bundles.stop()
with patch("android.bundle_issue", return_value="Waydroid isn’t installed"):
    missing = Services()
    window.setProperty("services", missing)
    QTest.qWait(250)
    assert find("storeStatus-org.fdroid.fdroid").property("text") == "Waydroid isn’t installed"
    assert not find("store-org.fdroid.fdroid")
    window.setProperty("services", backend)
    missing.stop()
print("PASS transparent native shadow edge and opt-in bundled store controls")
window.closePersonal()
assert find("dockThunderbird") and not find("dockMail")
print("PASS Thunderbird launcher, Hub settings, App Market and update channel warnings")

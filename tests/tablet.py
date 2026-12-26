"""Exercise the touch-first shell in an isolated Sway compositor."""
from PySide6.QtCore import Qt, QPoint, QPointF
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest

from docking import Session, capture, directory, sway, views, wait_for

app = QGuiApplication([])
app.setDesktopFileName("org.mapleos.Session")
engine = QQmlApplicationEngine()
engine.load(str(directory / "Continuity.qml"))
root = engine.rootObjects()[0]
session = Session(app, root)
output = "HEADLESS-1"
touch = QTest.createTouchDevice()


def find(name, parent):
    if parent.objectName() == name:
        return parent
    for child in parent.childItems():
        match = find(name, child)
        if match is not None:
            return match
    return None


def tap(name, window=root):
    target = find(name, window.contentItem())
    assert target and target.isVisible() and target.isEnabled(), name
    pt = target.mapToScene(QPointF(target.width()/2, target.height()/2)).toPoint()
    assert 0 < pt.x() < window.width() and 0 < pt.y() < window.height(), (name, pt)
    QTest.touchEvent(window, touch, False).press(0, pt, window).commit()
    QTest.qWait(50)
    QTest.touchEvent(window, touch, False).release(0, pt, window).commit()
    QTest.qWait(400)


def swipe(start, end):
    QTest.touchEvent(root, touch, False).press(0, start, root).commit()
    for step in range(1, 11):
        pt = start + (end-start)*(step/10)
        QTest.touchEvent(root, touch, False).move(0, pt, root).commit()
        QTest.qWait(22)
    QTest.touchEvent(root, touch, False).release(0, end, root).commit()
    QTest.qWait(550)


try:
    wait_for(lambda: root.property("tablet") and root.property("standalone"), "tablet profile")
    wait_for(lambda: root.width() == 1180 and views()["Maple Handset"]["focused"], "tablet ready")
    QTest.qWait(350)
    assert not find("dock", root.contentItem()).isVisible()
    assert not find("openApplications", root.contentItem()).isVisible()
    assert root.property("page") == 1
    capture("tablet-home", output)
    swipe(QPoint(1090, 335), QPoint(185, 335))
    assert root.property("page") == 2
    capture("tablet-apps", output)
    tap("tabletSearch")
    for key in (Qt.Key_S, Qt.Key_E, Qt.Key_T, Qt.Key_T):
        QTest.keyClick(root, key)
    QTest.qWait(250)
    tap("tabletApp-settings")
    wait_for(lambda: views().get("mapl Settings", {}).get("focused"), "Settings not focused")
    settings = root.findChild(QQuickWindow, "settingsWindow")
    tap("settingsHub", settings)
    capture("tablet-settings", output)
    tap("pairSettings", settings)
    wait_for(lambda: views()["mapl Settings"]["rect"]["x"] > 570, "split view failed")
    capture("tablet-pair", output)
    assert views()["Maple Notes"]["visible"]
    tap("tabletTabOverview")
    wait_for(lambda: not root.property("tabletWorking"), "Overview failed")
    capture("tablet-windows", output)
    assert root.property("settingsOpen")
    session.services.add("fixture", dict(uid="1",category="Email",title="Tablet test",body="Touch"))
    session.services.reload()
    tap("tabletTabHub")
    tap("tabletCategory2")
    assert find("hubInbox", root.contentItem()).property("category") == "Email"
    assert find("hubInbox", root.contentItem()).property("categoryUnread") == 1
    capture("tablet-hub", output)
    tap("tabletCategory0")
    swipe(QPoint(700, 8), QPoint(700, 245))
    assert root.property("controlsOpen") and root.property("page") == 0
    root.setControls(False)
    sway("output HEADLESS-1 mode 768x1024")
    wait_for(lambda: root.width() == 768, "portrait")
    assert root.property("tablet")
    capture("tablet-portrait", output)
    tap("tabletPin-settings")
    wait_for(lambda: views().get("mapl Settings", {}).get("focused"), "restore Settings")
    assert find("settingsApp", settings.contentItem()).property("page") == "Hub"
    tap("pairSettings", settings)
    wait_for(lambda: views()["mapl Settings"]["rect"]["y"] > 420, "portrait split")
    capture("tablet-stack", output)
    tap("closeSettings", settings)
    assert not root.property("settingsOpen")
    print("PASS touch swipe, Apps, Hub categories, Control Center, window restoration, landscape and portrait split")
finally:
    session.touch.stop()
    session.tracker.stop()

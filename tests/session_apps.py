"""Review the same Hub, Files and Terminal on virtual Sway displays."""

import os
import subprocess
import wave
from pathlib import Path

from docking import Session, directory, sway, views, wait_for
from PySide6.QtCore import QPointF, Qt, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest

app = QGuiApplication([])
app.setDesktopFileName("org.mapleos.Session")
engine = QQmlApplicationEngine()
engine.load(str(directory / "Continuity.qml"))
root = engine.rootObjects()[0]
session = Session(app, root)
svc = session.services
# Isolate the launchers from unrelated desktop applications installed on the runner.
session.tracker.dirs = [str(Path(os.environ["XDG_DATA_HOME"]) / "applications")]


def find(name, item=None):
    if item is None:
        item = root.contentItem()
    if item.objectName() == name and item.isVisible():
        return item
    for child in item.childItems():
        result = find(name, child)
        if result:
            return result
    return None


def click(name):
    target = find(name)
    assert target, name
    point = target.mapToScene(QPointF(target.width() / 2, target.height() / 2)).toPoint()
    QTest.mouseClick(root, Qt.LeftButton, Qt.NoModifier, point)
    QTest.qWait(280)


def shot(name):
    QTest.qWait(500)
    if os.getenv("MAPLE_CAPTURES"):
        path = Path(os.environ["MAPLE_CAPTURES"]) / (name + ".png")
        subprocess.run(["grim", "-o", "HEADLESS-1", path], check=True)


try:
    wait_for(lambda: root.width() == 390 and svc.connected, "session bus and phone")
    assert not find("skipSetup") and not root.property("inApp")
    svc.add("calendar",dict(uid="1",category="Calendar",title="Design review",body="Tomorrow"))
    svc.add(
        "sms",
        {
            "category": "Texts",
            "uid": "3",
            "title": "Ari",
            "recipient": "+15550102",
            "body": "I’ll meet you at the ferry.",
        },
    )
    svc.add(
        "thunderbird",
        {
            "category": "Email",
            "uid": "4",
            "title": "Robin Roy",
            "recipient": "robin@example.invalid",
            "body": "Winter field notes",
            "detail": "Could you bring the notebook to our meeting on Thursday?",
        },
    )
    svc.bridge.keys["4"] = True
    svc.reload()
    subprocess.run(
        [
            "gdbus",
            "call",
            "--session",
            "--dest",
            "org.freedesktop.Notifications",
            "--object-path",
            "/org/freedesktop/Notifications",
            "--method",
            "org.freedesktop.Notifications.Notify",
            "Files",
            "0",
            "",
            "Import complete",
            "Two files added",
            "[]",
            "{}",
            "0",
        ],
        check=True,
    )
    wait_for(lambda: len(svc.events) == 4, "missing notification")
    root.openHub()
    QTest.qWait(400)
    for device in ({}, {"network": "offline", "wifi": True}):
        root.setProperty("deviceState", device)
        assert not any(find(key) for key in ("networkIndicator", "batteryIndicator", "batteryPercent"))
    root.setProperty("deviceState", {"network": "ethernet", "battery": 0})
    assert (
        find("networkIndicator").property("symbol") == "globe"
        and find("batteryPercent").property("text") == "0%"
    )
    root.setProperty("deviceState", {"network": "wifi", "battery": 78})
    assert find("networkIndicator").property("symbol") == "wifi"
    assert find("batteryIndicator").property("level") == 78
    shot("phone-hub")
    assert root.property("unread") == 4
    click("reply3")
    body = find("replyBody")
    assert body
    body.setProperty("text", "Absolutely. I’ll bring the sketches, too.")
    touch = QTest.createTouchDevice()
    point = body.mapToScene(QPointF(60, 20)).toPoint()
    QTest.touchEvent(root, touch, False).press(0, point, root).commit()
    QTest.qWait(60)
    QTest.touchEvent(root, touch, False).release(0, point, root).commit()
    wait_for(lambda: root.height() < 800, "touch reply should activate keyboard")
    body.setProperty("cursorPosition", len(body.property("text")))
    shot("phone-reply")
    assert find("replyThread").height() < 100 and find("replyEditor").height() < 160
    assert find("sendReply").mapToScene(QPointF(0, 35)).y() < root.height()
    session.touch.show(False)
    wait_for(lambda: root.height() == 844, "keyboard release")
    assert svc.draft(3).startswith("Absolutely")
    click("replyBack")
    root.showOverview()
    folder = Path.home() / "Documents"
    folder.mkdir(exist_ok=True)
    for name in ("Winter notes.txt", "Lake survey.txt", "Workshop schedule.txt"):
        (folder / name).write_text("Field journal")
    root.runShortcut("apps")
    shot("phone-apps")
    assert not session.tracker.catalog
    click("launchFiles")
    QTest.qWait(400)
    click("file-Documents")
    click("file-Winter notes.txt")
    shot("phone-files")
    assert find("fileCopy").isEnabled()
    root.showOverview()
    root.requestOffice.emit()
    QTest.qWait(300)
    click("quickDraft")
    session.office.title.setProperty("text", "Field journal")
    session.office.editor.setProperty(
        "text",
        "The lake is quiet this morning. A narrow trail follows the shoreline.\n\nAlong the trail\n• Photograph the birches\n• Mark the shoreline on the map\n• Pick up the samples",
    )
    click("officeFind")
    find("officeNeedle").setProperty("text", "shoreline")
    click("officeNext")
    assert session.office.editor.property("selectedText") == "shoreline"
    QTest.mouseMove(root, QPointF(200, 620).toPoint())
    shot("phone-office")
    root.setProperty("officeVisible", False)
    root.showOverview()
    sway("output HEADLESS-1 mode 1180x820 scale 1")
    root.setProperty("touchPrimary", True)
    wait_for(lambda: root.property("tablet") and root.property("standalone"), "tablet")
    assert find("tabletNavigation").width() >= 220
    root.openHub()
    shot("tablet-hub")
    assert root.property("unread") == 3
    root.openSettings("Hub")
    wait_for(lambda: "mapl Settings" in views(), "settings")
    shot("tablet-settings")
    root.closeSettingsWindow()
    root.setProperty("touchPrimary", False)
    sway("output HEADLESS-1 mode 1366x820 scale 1")
    wait_for(lambda: root.width() == 1366 and not root.property("tablet"), "desktop")
    root.dismiss()
    root.hideNotes.emit()
    root.openPersonal("App Market")
    wait_for(lambda: "mapl App Market" in views(), "desktop market")
    shot("desktop-market")
    market = next(w for w in app.allWindows() if w.title() == "mapl App Market")
    field = find("searchMarket", market.contentItem())
    wait_for(lambda: market.isActive() and field.hasActiveFocus(), "market focus")
    subprocess.run(["wtype", "aurora"], check=True)
    wait_for(lambda: field.property("text") == "aurora", "market input")
    assert find("storeStatus-com.aurora.store", market.contentItem())
    assert not find("storeStatus-org.fdroid.fdroid", market.contentItem())
    root.closePersonal()
    library = Path.home() / "Music"
    library.mkdir(exist_ok=True)
    for name in ("Birch Grove", "Early Light", "Lake Crossing", "Snowfall", "Still Water"):
        with wave.open(str(library / (name + ".wav")), "wb") as stream:
            stream.setparams((1, 2, 8000, 0, "NONE", ""))
            stream.writeframes(bytes(160000))
    session.music.openFolder(QUrl.fromLocalFile(str(library)))
    session.music.favourite()
    root.requestMusic.emit()
    wait_for(lambda: "Maple Music" in views(), "music")
    shot("desktop-music")
    player = next(w for w in app.allWindows() if w.title() == "Maple Music")
    find("musicFolder", player.contentItem()).clicked.emit()
    wait_for(lambda: find("musicChoose", player.contentItem()) and
             find("musicChoose", player.contentItem()).isEnabled(), "choose music folder")
    shot("music-picker")
    find("musicChoose", player.contentItem()).clicked.emit()
    wait_for(lambda: not find("musicChoose", player.contentItem()), "close music picker")
    assert session.music.directory == str(library)
    root.setProperty("musicMinimized", True)
    svc.terminal()
    wait_for(
        lambda: any(r["key"] == "org.maplos.Terminal" for r in session.tracker.rows.values()),
        "VTE terminal",
    )
    subprocess.run(["wtype", "PS1='mapl $ '; clear"], check=True)
    subprocess.run(["wtype", "-k", "Return"], check=True)
    QTest.qWait(200)
    subprocess.run(["wtype", "printf 'maplOS  •  Terminal\\n'; uname -m"], check=True)
    subprocess.run(["wtype", "-k", "Return"], check=True)
    shot("desktop-terminal")
    subprocess.run(["wtype", "exit"], check=True)
    subprocess.run(["wtype", "-k", "Return"], check=True)
    wait_for(
        lambda: not any(r["key"] == "org.maplos.Terminal" for r in session.tracker.rows.values()),
        "PTY exit",
    )
    print(
        "PASS live Hub, local draft, phone Files, Office find, tablet settings, desktop Music and VTE terminal"
    )
finally:
    svc.stop()
    session.stop_devices()
    session.touch.stop()
    session.tracker.stop()

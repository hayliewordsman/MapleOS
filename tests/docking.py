"""Run inside an isolated Sway session with a single headless phone output."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

from PySide6.QtCore import Qt, QUrl, QPointF
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from PySide6.QtQuick import QQuickItem

directory = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(directory))
from session import Session, sway, windows


def wait_for(predicate, message):
    for _ in range(100):
        QTest.qWait(70)
        if predicate():
            return
    raise AssertionError(message)


def views():
    return dict(windows(sway("-t", "get_tree")))


def capture(name, output):
    if "MAPLE_CAPTURES" in os.environ:
        QTest.qWait(500)
        path = Path(os.environ["MAPLE_CAPTURES"]) / (name + ".png")
        subprocess.run(["grim", "-o", output, path], check=True)


def test():
    outputs = sway("-t", "get_outputs")
    assert len(outputs) == 1 and outputs[0]["name"] == "HEADLESS-1", outputs
    assert outputs[0]["rect"]["width"] == 358
    app = QGuiApplication([])
    engine = QQmlApplicationEngine()
    engine.load(str(directory / "Continuity.qml"))
    phone = engine.rootObjects()[0]
    session = Session(app, phone)
    wait_for(lambda: views().get("Maple Handset", {}).get("visible"), "phone missing")
    QTest.qWait(350)
    # Open the same native player on a virtual Keys display and on the desktop.
    library = Path(os.environ["HOME"]) / "Autumn sessions"
    library.mkdir()
    for title in ["Cedar Bay", "Glacial Drift", "Heading Home", "Waking Hours"]:
        with wave.open(str(library / (title + ".wav")), "wb") as track:
            track.setparams((1, 2, 8000, 0, "NONE", ""))
            track.writeframes(bytes(160000))
    session.music.openFolder(QUrl.fromLocalFile(str(library)))
    phone.requestMusic.emit()
    wait_for(lambda: phone.property("musicActive"), "mobile Music did not open")
    capture("keys-music", "HEADLESS-1")
    phone.showOverview()
    phone.editNote()
    QTest.qWait(450)
    editor = phone.property("note")
    original = editor.property("text")
    editor.setProperty("cursorPosition", len(original))
    editor.insert(len(original), " Meet at sunset.")
    editor.select(len(original) + 9, len(original) + 15)
    assert editor.property("selectedText") == "sunset"
    capture("phone", "HEADLESS-1")
    session.services.add("fixture", dict(category="Email",uid="1",title="Inbox",body="One shared item"))
    session.services.reload()
    assert phone.property("unread")==1
    for cycle in range(2):
        sway("create_output")
        second = next(
            s["name"] for s in sway("-t", "get_outputs") if s["name"] != "HEADLESS-1"
        )
        sway(f"output {second} mode 1440x900 position 358 0")
        wait_for(
            lambda: (
                views().get("Maple Notes", {}).get("focused")
                and views()["Maple Notes"]["rect"]["width"] == 550
            ),
            "editor placement failed",
        )
        wait_for(lambda: editor.window().isActive() and editor.hasActiveFocus(),
                 "docked Notes editor did not receive keyboard focus")
        assert not phone.property("keyboardOpen")
        assert not session.touch.enabled()
        desktop = next(w for w in app.allWindows() if w.title() == "Maple Desktop")
        assert desktop.property("unread") == phone.property("unread")
        if not cycle:
            session.services.eventAction(session.services.events[0]["id"],"read")
            assert desktop.property("unread")==phone.property("unread")==0
            print("PASS shared Hub and read state across outputs")
        tree = views()
        assert tree["Maple Handset"]["rect"]["width"] == 358
        assert tree["Maple Desktop"]["rect"]["width"] == 1440
        assert tree["Maple Notes"]["type"] == "floating_con"
        assert editor is phone.property("note")
        assert editor.property("selectedText") == "sunset"
        assert editor.window().title() == "Maple Notes"
        if not cycle:
            QTest.keyClick(editor.window(), Qt.Key_D)
            assert editor.property("text").endswith("Meet at d.")
            QTest.keyClick(editor.window(), Qt.Key_Z, Qt.ControlModifier)
            assert editor.property("text") == original + " Meet at sunset."
            editor.select(len(original) + 9, len(original) + 15)
            capture("desktop", second)
            capture("overview", "HEADLESS-1")
            sway('[title="^Maple Notes$"] move right 30 px')
            assert (
                views()["Maple Notes"]["rect"]["x"]
                == tree["Maple Notes"]["rect"]["x"] + 30
            )
        sway(f"output {second} unplug")
        wait_for(
            lambda: (
                set(views()) == {"Maple Handset"}
                and views()["Maple Handset"]["focused"]
            ),
            "phone focus lost",
        )
        QTest.qWait(400)
        assert editor.window() == phone and phone.property("inApp")
        assert editor.property("selectedText") == "sunset"
        assert editor.property("cursorPosition") == len(original) + 15
        assert editor.property("canUndo")
        if cycle == 0:
            capture("returned", "HEADLESS-1")
        print("PASS cycle", cycle + 1, "window placement, focus, selection and cursor")
    QTest.keyClick(phone, Qt.Key_Z, Qt.ControlModifier)
    assert editor.property("text") == original
    print("PASS the original editor and undo history survived both disconnects")
    phone.requestOffice.emit()
    pane = phone.findChild(QQuickItem, "officePane")
    pane.setProperty("home", False)
    draft = session.office.editor
    wait_for(lambda: draft.isVisible(), "Quick draft missing")
    draft.insert(0, "Meet at sunrise")
    draft.select(8, 15)
    sway("create_output")
    second = next(s["name"] for s in sway("-t", "get_outputs") if s["name"] != "HEADLESS-1")
    sway(f"output {second} mode 1440x900 position 358 0")
    wait_for(lambda: views().get("mapl office", {}).get("focused"), "Office missing")
    assert draft.window().title() == "mapl office"
    assert draft.property("selectedText") == "sunrise"
    sway(f"output {second} unplug")
    wait_for(lambda: draft.window() == phone and draft.isVisible(), "Office did not return")
    assert draft.property("selectedText") == "sunrise" and draft.property("canUndo")
    print("PASS Quick draft selection and undo survived docking and unplugging")
    phone.setProperty("officeVisible", False)
    phone.editNote()
    sway("output HEADLESS-1 mode 1440x900 scale 1")
    wait_for(
        lambda: views().get("Maple Notes", {}).get("focused"), "desktop Notes missing"
    )
    assert views()["Maple Handset"]["rect"]["width"] == 1440
    assert editor.window().title() == "Maple Notes"
    phone.hideNotes.emit()
    wait_for(lambda: "Maple Notes" not in views(), "minimize failed")
    phone.requestNotes.emit()
    wait_for(lambda: views().get("Maple Notes", {}).get("focused"), "restore failed")
    assert editor.property("text") == original
    print("PASS standalone desktop, minimize and restore")
    phone.openSettings("Appearance")
    wait_for(lambda: views().get("mapl Settings", {}).get("focused"), "Settings missing")
    assert views()["mapl Settings"]["type"] == "floating_con"
    capture("desktop-settings", "HEADLESS-1")
    sway('[title="^Maple Notes$"] focus')
    wait_for(lambda: views()["Maple Notes"]["focused"], "Settings blocked Notes")
    assert views()["mapl Settings"]["visible"]
    phone.setProperty("settingsMinimized", True)
    wait_for(lambda: "mapl Settings" not in views(), "Settings did not minimize")
    phone.openSettings("")
    wait_for(lambda: views().get("mapl Settings", {}).get("focused"), "Settings restore failed")
    phone.pairSettings()
    wait_for(lambda: views()["mapl Settings"]["rect"]["x"] > 700, "Settings did not snap")
    capture("desktop-pair", "HEADLESS-1")
    phone.closeSettingsWindow()
    wait_for(lambda: "mapl Settings" not in views(), "Settings did not close")
    print("PASS non-modal Settings, independent focus, minimize, restore, split and close")
    phone.pairWindows()
    wait_for(lambda: views().get("mapl files", {}).get("visible"), "Files missing")
    def paired():
        current = views()
        return all(current[name]["rect"] == dict(x=x, y=52, width=702, height=746)
                   for name, x in (("Maple Notes", 12), ("mapl files", 726)))
    wait_for(paired, "Notes and Files did not snap into place")
    capture("pair-live", "HEADLESS-1")
    phone.setProperty("filesOpen", False)
    wait_for(lambda: "mapl files" not in views(), "Files did not close")
    print("PASS snapped Notes and Files in Sway")
    # Exercise an actual GIO launch using a harmless, isolated desktop entry.
    apps = Path(os.environ["HOME"]) / ".local/share/applications"
    apps.mkdir(parents=True, exist_ok=True)
    marker = Path(os.environ["HOME"]) / "launched"
    entry = apps / "org.maplos.Fixture.desktop"
    entry.write_text(
        "[Desktop Entry]\nType=Application\nName=Test utility\nCategories=Utility;\n"
        f'Exec=/usr/bin/touch "{marker}"\n'
    )
    phone.scanApps.emit()
    assert "org.maplos.Fixture" in session.tracker.catalog
    phone.launchInstalled.emit("org.maplos.Fixture")
    wait_for(marker.exists, "desktop launcher did not run")
    print("PASS installed application discovery and GIO launch")
    phone.requestMusic.emit()
    wait_for(lambda: "Maple Music" in views(), "desktop Music missing")
    wait_for(lambda: views()["Maple Music"]["focused"], "Music failed to focus")
    session.music.select(0)
    QTest.qWait(350)
    if session.music.playing:
        session.music.toggle()
    capture("desktop-music", "HEADLESS-1")
    phone.setProperty("musicMinimized", True)
    wait_for(lambda: "Maple Music" not in views(), "Music did not minimize")
    assert session.music.title == "Cedar Bay"
    print("PASS native Music on Keys and desktop, same queue after docking")
    # An unrelated process must appear automatically and stay discoverable when hidden.
    client = subprocess.Popen(
        [
            sys.executable,
            "-c",
            """
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickWindow
app = QGuiApplication([])
app.setDesktopFileName("org.gnome.calculator")
win = QQuickWindow()
win.setTitle("Task fixture")
win.resize(330, 350)
win.show()
app.exec()
""",
        ]
    )
    try:

        def rows():
            return list(session.tracker.rows.values())

        wait_for(lambda: len(rows()) == 1, "missing external client")
        row = rows()[0]
        assert row["label"] == "Calculator", row
        ident = row["id"]

        def find_button(item, name):
            if item.objectName() == name:
                return item
            return next(
                (
                    match
                    for child in item.childItems()
                    if (match := find_button(child, name)) is not None
                ),
                None,
            )

        def click_task(name="dockorg.gnome.calculator"):
            button = find_button(phone.contentItem(), name)
            assert button and button.isVisible()
            center = button.mapToScene(QPointF(button.width() / 2, button.height() / 2))
            QTest.mouseClick(phone, Qt.LeftButton, pos=center.toPoint())

        wait_for(lambda: rows()[0]["focused"], "client focus not reported")
        QTest.qWait(150)
        click_task()
        wait_for(
            lambda: rows() and rows()[0]["hidden"], "window missing from scratchpad"
        )
        click_task("desktopOverview")
        wait_for(lambda: "Maple Overview" in views(), "Overview failed")
        capture("overview-live", "HEADLESS-1")
        phone.toggleTasks()
        QTest.qWait(150)
        click_task()
        wait_for(
            lambda: rows() and rows()[0]["focused"] and not rows()[0]["hidden"],
            "restore failed",
        )
        phone.taskAction.emit(ident, "hide")
        wait_for(lambda: rows() and rows()[0]["hidden"], "second hide failed")
        sway("output HEADLESS-1 mode 716x720 scale 2")
        wait_for(
            lambda: phone.property("mobile") and not phone.property("standalone"),
            "Keys layout did not return",
        )
        QTest.qWait(250)
        phone.showOverview()
        phone.taskAction.emit(ident, "focus")
        wait_for(lambda: rows()[0]["focused"], "mobile task restore failed")

        def full_screen(node):
            if node.get("id") == ident:
                return node["fullscreen_mode"] == 1
            return any(
                full_screen(child) for child in node["nodes"] + node["floating_nodes"]
            )

        wait_for(lambda: full_screen(sway("-t", "get_tree")), "mobile window clipped")
        phone.taskAction.emit(ident, "close")
        wait_for(lambda: not rows(), "closed client still listed")
        print("PASS external client discovery, hide, Overview, restore and close")
    finally:
        if client.poll() is None:
            client.terminate()
        client.wait(timeout=3)
        session.touch.stop()
        session.stop_devices()
        session.tracker.stop()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as config:
        os.environ["XDG_CONFIG_HOME"] = config
        test()

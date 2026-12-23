"""Run inside an isolated Sway session with a single headless phone output."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest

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
    phone.editNote()
    QTest.qWait(450)
    editor = phone.property("note")
    original = editor.property("text")
    editor.setProperty("cursorPosition", len(original))
    editor.insert(len(original), " Meet at sunset.")
    editor.select(len(original) + 9, len(original) + 15)
    assert editor.property("selectedText") == "sunset"
    capture("phone", "HEADLESS-1")
    for cycle in range(2):
        sway("create_output")
        second = next(s["name"] for s in sway("-t", "get_outputs") if s["name"] != "HEADLESS-1")
        sway(f"output {second} mode 1440x900 position 358 0")
        wait_for(lambda: views().get("Maple Notes", {}).get("focused") and
                 views()["Maple Notes"]["rect"]["width"] == 550, "editor placement failed")
        QTest.qWait(350)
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
            assert views()["Maple Notes"]["rect"]["x"] == tree["Maple Notes"]["rect"]["x"] + 30
        sway(f"output {second} unplug")
        wait_for(lambda: set(views()) == {"Maple Handset"} and
                 views()["Maple Handset"]["focused"], "phone focus lost")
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
    sway("output HEADLESS-1 mode 1440x900 scale 1")
    wait_for(lambda: views().get("Maple Notes", {}).get("focused"), "desktop Notes missing")
    assert views()["Maple Handset"]["rect"]["width"] == 1440
    assert editor.window().title() == "Maple Notes"
    phone.hideNotes.emit()
    wait_for(lambda: "Maple Notes" not in views(), "minimize failed")
    phone.requestNotes.emit()
    wait_for(lambda: views().get("Maple Notes", {}).get("focused"), "restore failed")
    assert editor.property("text") == original
    print("PASS standalone desktop, minimize and restore")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as config:
        os.environ["XDG_CONFIG_HOME"] = config
        test()

"""Persist draft state across isolated processes without touching the user's settings."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from PySide6.QtCore import Qt, QSettings
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest

ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) == 1:
    with tempfile.TemporaryDirectory() as folder:
        dest = Path(folder) / "maple"
        shutil.copytree(ROOT / "shell", dest)
        for part in (ROOT / "image/session").glob("*.qml"):
            shutil.copy(part, dest)
        env = dict(os.environ, XDG_CONFIG_HOME=folder, QT_QPA_PLATFORM="offscreen",
                   QT_QUICK_BACKEND="software")
        for stage in ("write", "reload", "empty"):
            subprocess.run([sys.executable, __file__, stage], check=True, env=env)
    print("Draft, cursor, checklist and empty draft survived process restarts.")
    sys.exit(0)

app = QGuiApplication([])
engine = QQmlApplicationEngine()
stage = sys.argv[1]
profile = "KeysSession" if stage == "empty" else "DesktopSession"
engine.load(str(Path(os.environ["XDG_CONFIG_HOME"]) / f"maple/{profile}.qml"))
window = engine.rootObjects()[0]
state = window.findChild(QQuickItem, "sessionState")
path = Path(os.environ["XDG_CONFIG_HOME"]) / "MapleOS/notes.ini"


def wait_for(check, description):
    for _ in range(100):
        QTest.qWait(50)
        if check():
            return
    raise AssertionError(description)


def stored_text():
    if not path.is_file():
        return None
    return QSettings(str(path), QSettings.IniFormat).value("FieldNotes/text")


wait_for(lambda: state.property("ready"), "session failed to finish restoring")
editor = window.findChild(QQuickItem, "note")
sample = "Autumn 🍁\n@North Shore"
if stage == "write":
    assert editor.property("text") == ""
    assert not window.findChild(QQuickItem, "noteTitle").property("text")
    editor.setProperty("text", sample)
    editor.setProperty("cursorPosition", 3)
    window.setProperty("checkedItems", 6)
    wait_for(lambda: stored_text() == sample, "draft was not autosaved")
elif stage == "reload":
    assert editor.property("text") == sample
    assert editor.property("cursorPosition") == 3
    assert window.property("checkedItems") == 6
    editor.setProperty("text", "")
    # Quit immediately, before the timer can run.
    QTest.keyClick(window, Qt.Key_Q, Qt.ControlModifier | Qt.ShiftModifier)
    wait_for(lambda: stored_text() == "", "shortcut did not flush the empty draft")
else:
    assert editor.property("text") == ""
    assert window.property("checkedItems") == 6

"""Run the live QML editor with temporary documents and settings on two launches."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree
from zipfile import ZipFile

from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "image/atomic"))
from office import Office, fragments
from documents import read_copy

sample = "Morning ferry\nBold Italic Underline\nA café by the lake 🍁"
formats = {"Bold": 1, "Italic": 2, "Underline": 4}


def verify_runs(runs):
    runs = list(runs)
    assert "".join(t for t, _ in runs) == sample, runs
    for word, flags in formats.items():
        assert (word, flags) in runs, (word, runs)


def writer_check(home, path):
    # Only this generated test fixture is passed to desktop LibreOffice.
    if not shutil.which("libreoffice") and not os.getenv("REQUIRE_WRITER"):
        return
    subprocess.run(["libreoffice", "-env:UserInstallation=" + (home / "profile").as_uri(),
                    "--headless", "--convert-to", "docx", "--outdir", home, path],
                   check=True, timeout=90, env=dict(os.environ, HOME=str(home)))
    with ZipFile(home / (path.stem + ".docx")) as converted:
        tree = ElementTree.fromstring(converted.read("word/document.xml"))
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    text = "\n".join("".join(t.text or "" for t in p.iter(w + "t")) for p in tree.iter(w + "p"))
    assert text == sample, repr(text)
    for word, tag in zip(formats, ("b", "i", "u")):
        run = next(r for r in tree.iter(w + "r") if any(word in (t.text or "") for t in r.iter(w + "t")))
        prop = run.find(f"{w}rPr/{w}{tag}")
        assert prop is not None and prop.get(w + "val") not in ("0", "false", "none"), word
    print("PASS desktop Writer converted the generated ODT to DOCX with text and three styles intact")


if len(sys.argv) == 1:
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        stage = home / "maple"
        subprocess.run(["sh", root / "image/atomic/install.sh", stage], check=True)
        (home / "user-dirs.dirs").write_text('XDG_DOCUMENTS_DIR="$HOME/Documents"\n')
        env = dict(os.environ, XDG_CONFIG_HOME=tmp, HOME=tmp, QT_QPA_PLATFORM="offscreen",
                   QT_QUICK_BACKEND="software")
        for step in ("edit", "restore"):
            subprocess.run([sys.executable, __file__, step], check=True, env=env)
        file = home / "Documents/mapl office/Ferry.odt"
        verify_runs(read_copy(file, styled=True))
        assert (file.parent / "Ferry (2).odt").exists()
        writer_check(home, file)
    sys.exit(0)

app = QGuiApplication([])
engine = QQmlApplicationEngine()
engine.load(str(Path.home() / "maple/Continuity.qml"))
phone = engine.rootObjects()[0]
office = Office(phone)
phone.setProperty("officeBackend", office)
editor = office.editor
QTest.qWait(250)


def find(name, item=None):
    item = item or phone.contentItem()
    if item.objectName() == name:
        return item
    for child in item.childItems():
        hit = find(name, child)
        if hit is not None:
            return hit
    return None


def click(name):
    item = find(name)
    assert item and item.isEnabled() and item.isVisible(), name
    pos = item.mapToScene(QPointF(item.width()/2, item.height()/2)).toPoint()
    assert 0 < pos.x() < phone.width() and 0 < pos.y() < phone.height(), (name, pos)
    QTest.mouseClick(phone, Qt.LeftButton, pos=pos)
    QTest.qWait(90)


click("tabApps")
QTest.qWait(500)
click("launchOffice")
QTest.qWait(500)
for module in ("Writer", "Calc", "Impress", "Draw", "Math", "Base"):
    item = find("suite" + module)
    assert item.isVisible() and item.height() >= 44
    assert item.mapToScene(QPointF(0, item.height())).y() < phone.height()
if sys.argv[1] == "edit":
    # Exercise the real QProcess bridge with an isolated executable.
    fake = Path.home() / "program/soffice"
    fake.parent.mkdir()
    fake.write_text('#!/bin/sh\nprintf "%s\\n" "$GTK_THEME" "$@" > "$HOME/launch"\n')
    fake.chmod(0o700)
    os.environ["PATH"] = str(fake.parent) + os.pathsep + os.environ["PATH"]
    click("suiteWriter")
    assert not find("officePane").property("status")
    marker = Path.home() / "launch"
    for _ in range(40):
        if marker.is_file():
            break
        QTest.qWait(25)
    lines = marker.read_text().splitlines()
    assert lines[0] == "mapl-dark" and lines[-1] == "--writer"
    assert "/phone/mapl-dark" in lines[1]
click("quickDraft")
assert editor.isVisible() and not find("tabApps").isVisible()
if sys.argv[1] == "edit":
    office.title.setProperty("text", "Ferry")
    editor.setProperty("text", sample)
    editor.forceActiveFocus()
    for word in formats:
        pos = sample.index(word)
        editor.select(pos, pos + len(word))
        if word == "Italic":
            QTest.keyClick(phone, Qt.Key_I, Qt.ControlModifier)
        else:
            click("office" + word)
    verify_runs(fragments(office.document))
    click("officeFind")
    find("officeNeedle").setProperty("text", "italic")
    click("officeNext")
    assert editor.property("selectedText") == "Italic"
    find("officeReplacement").setProperty("text", "Changed")
    click("officeReplace")
    assert ("Changed", 2) in list(fragments(office.document))
    click("officeFind")
    click("officeUndo")
    verify_runs(fragments(office.document))
    click("officeUndo")
    assert ("Underline", 4) not in list(fragments(office.document))
    click("officeRedo")
    verify_runs(fragments(office.document))
    click("officeNew")
    click("officeCancel")
    verify_runs(fragments(office.document))
    click("officeSave")
    assert not office.dirty
    click("officeNew")
    assert not editor.property("text") and not editor.property("canUndo")
    click("officeOpen")
    click("officeFile-0")
    verify_runs(fragments(office.document))
    editor.forceActiveFocus()
    QTest.keyClick(phone, Qt.Key_S, Qt.ControlModifier)
    QTest.qWait(100)
    editor.setProperty("cursorPosition", 2)
    QTest.keyClick(phone, Qt.Key_X)
    assert office.dirty
    QTest.qWait(650)
    print("PASS square display, selection formats, undo, redo, save, new and reopen", flush=True)
    os._exit(0)  # Simulate the process ending without a graceful flush.
else:
    assert office.dirty and editor.property("cursorPosition") == 3
    assert office.title.property("text") == "Ferry"
    assert editor.property("text") == "Moxrning" + sample[7:]
    assert all(pair in list(fragments(office.document)) for pair in formats.items())
    print("PASS draft text, styles, filename and cursor recovered in a fresh process")

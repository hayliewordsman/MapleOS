"""Use private storage for the 0.6 migration, mobile UI and OpenDocument test."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree
from zipfile import ZipFile

from PySide6.QtCore import QPointF, QSettings, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "image/atomic"))
from documents import Documents, save_copy, read_copy

title = "Café & maple"
body = "A Montréal morning 🍁\nMeet at the <bridge>.\n\nBring a camera."
if len(sys.argv) == 1:
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        dest = home / "maple"
        shutil.copytree(ROOT / "shell", dest)
        for part in (ROOT / "image/session").glob("*.qml"):
            shutil.copy(part, dest)
        env = dict(os.environ, HOME=folder, XDG_CONFIG_HOME=folder,
                   QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
        (home / "user-dirs.dirs").write_text('XDG_DOCUMENTS_DIR="$HOME/Documents"\n')
        path = home / "MapleOS/notes.ini"
        path.parent.mkdir()
        path.write_text("[FieldNotes]\ntext=Original draft\ncursor=4\ncheckedItems=5\n")
        for stage in ("mobile", "desktop", "empty", "damaged"):
            if stage == "damaged":
                path.write_text("[FieldNotes]\ntext=Original draft\nlibraryV1=broken\n")
                original = path.read_bytes()
            subprocess.run([sys.executable, __file__, stage], check=True, env=env)
        assert path.read_bytes() == original
        copies = home / "Documents/mapl Notes"
        odt = copies / (title.replace("&", "_") + ".odt")
        assert odt.is_file()
        with ZipFile(odt) as z:
            assert z.read("mimetype") == b"application/vnd.oasis.opendocument.text"
            content = ElementTree.fromstring(z.read("content.xml"))
            paragraphs = ["".join(p.itertext()) for p in content.iter() if p.tag.endswith("}p")]
            assert paragraphs == [title, *body.split("\n")], paragraphs
        print("PASS migration, mobile creation, title and body search, restart, damaged data and ODT content")
        if shutil.which("libreoffice"):
            subprocess.run(["libreoffice", "-env:UserInstallation=" + (home / "profile").as_uri(),
                            "--headless", "--convert-to", "txt:Text (encoded):UTF8",
                            "--outdir", folder, str(odt)], check=True, env=env, timeout=75)
            result = (home / (odt.stem + ".txt")).read_text(encoding="utf-8-sig")
            assert result.rstrip("\n") == title + "\n" + body, repr(result)
            print("PASS LibreOffice Writer opened the exported note with all text intact")
        elif os.getenv("REQUIRE_WRITER"):
            raise RuntimeError("LibreOffice Writer missing")
    sys.exit(0)

app = QGuiApplication([])
home = Path(os.environ["HOME"])
stage = sys.argv[1]
engine = QQmlApplicationEngine()
engine.load(str(home / "maple/DesktopSession.qml"))
window = engine.rootObjects()[0]
exporter = Documents(window)
window.setProperty("noteExporter", exporter)
QTest.qWait(250)


def item(name, parent=None):
    parent = parent or window.contentItem()
    if parent.objectName() == name:
        return parent
    for child in parent.childItems():
        found = item(name, child)
        if found is not None:
            return found
    return None


def click(name):
    button = item(name)
    assert button and button.isVisible() and button.isEnabled(), name
    center = button.mapToScene(QPointF(button.width()/2, button.height()/2)).toPoint()
    assert 0 < center.x() < window.width() and 0 < center.y() < window.height(), (name, center)
    QTest.mouseClick(window, Qt.LeftButton, pos=center)
    QTest.qWait(60)


editor = item("note")
heading = item("noteTitle")
state = window.findChild(QQuickItem, "sessionState")
assert state.property("ready")
path = home / "MapleOS/notes.ini"
if stage == "mobile":
    window.resize(358, 360)
    QTest.qWait(220)
    click("tabOverview")
    QTest.qWait(500)
    click("cardNotes")
    assert editor.property("text") == "Original draft"
    assert editor.property("cursorPosition") == 4 and window.property("checkedItems") == 5
    click("newNote")
    assert heading.hasActiveFocus() and not editor.property("text")
    heading.setProperty("text", title)
    QTest.keyClick(window, Qt.Key_Return)
    assert editor.hasActiveFocus()
    editor.setProperty("text", body)
    editor.setProperty("cursorPosition", 6)
    click("browseNotes")
    item("searchNotes").setProperty("text", "BRIDGE")
    QTest.qWait(70)
    assert item("notesList").property("count") == 1
    click("savedNote-1")
    click("exportNote")
    assert item("exportResult").property("text").startswith("Saved a copy"), item("exportResult").property("text")
    click("browseNotes")
    click("importNote")
    click("importFile-0")
    assert editor.property("text") == body and heading.property("text") == title
    editor.setProperty("cursorPosition", 6)
    QTest.keyClick(window, Qt.Key_X)
    assert editor.property("text") != body
    click("exportNote")
    assert len(list((home / "Documents/mapl Notes").glob("*.odt"))) == 2
    click("browseNotes")
    item("searchNotes").setProperty("text", "café")
    QTest.qWait(80)
    assert item("notesList").property("count") == 2
    click("savedNote-1")
    assert editor.property("text") == body
    # An existing filename or symlink must never be replaced.
    tmp = home / "other"
    tmp.mkdir()
    (tmp / "Title.odt").symlink_to(home / "absent")
    first = save_copy(tmp, "Title", "one")
    original = first.read_bytes()
    assert save_copy(tmp, "Title", "two") != first and first.read_bytes() == original
    assert not (home / "absent").exists()
    assert save_copy(tmp, "../x", "safe").parent == tmp
    assert read_copy(save_copy(tmp, "Whitespace", "a  b\nc\td")) == "Whitespace\na  b\nc\td"
    (tmp / "invalid.odt").write_bytes(b"broken")
    (tmp / "sample.txt").write_text("hello")
    assert read_copy(tmp / "sample.txt") == "hello"
    exporter.paths = [tmp / "invalid.odt", tmp / "Title.odt"]
    assert all("error" in exporter.importText(i) for i in range(2))
    QTest.qWait(600)
    ini = QSettings(str(path), QSettings.IniFormat)
    assert ini.value("FieldNotes/text") == "Original draft"
    assert int(ini.value("FieldNotes/active")) == 1
elif stage == "desktop":
    assert editor.property("text") == body and heading.property("text") == title
    assert editor.property("cursorPosition") == 6
    click("browseNotes")
    search = item("searchNotes")
    search.setProperty("text", "cAFÉ")
    QTest.qWait(70)
    assert item("notesList").property("count") == 2
    search.setProperty("text", "original")
    QTest.qWait(70)
    click("savedNote-0")
    assert editor.property("text") == "Original draft"
    assert editor.property("cursorPosition") == 4 and window.property("checkedItems") == 5
    assert not editor.property("canUndo")
    editor.setProperty("text", "Revised draft")
    click("newNote")
    click("browseNotes")
    search.setProperty("text", "revised")
    QTest.qWait(70)
    click("savedNote-0")
    assert editor.property("text") == "Revised draft"
    click("deleteNote")
    click("keepNote")
    assert editor.property("text") == "Revised draft"
    for _ in range(3):
        click("deleteNote")
        click("confirmDeleteNote")
    assert item("notesList").property("count") == 0
elif stage == "empty":
    assert editor.property("text") == heading.property("text") == ""
    click("browseNotes")
    assert item("notesList").property("count") == 0
    click("newNote")
    editor.setProperty("text", "First after deletion")
    QTest.qWait(120)
    click("browseNotes")
    assert item("notesList").property("count") == 1
else:
    editor.setProperty("text", "Do not save over the damaged library")
    QTest.qWait(650)

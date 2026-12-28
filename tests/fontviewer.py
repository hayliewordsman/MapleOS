"""Exercise the actual Qt viewer against a private fontconfig registry."""
import os
from pathlib import Path
import shutil
import sys
import tempfile

from PySide6.QtCore import QPointF, Qt, QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'image/atomic'))
from fontviewer import FontViewer, font_directory, installed, window

home = tempfile.TemporaryDirectory()
base = Path(home.name)
config = base / "fonts.conf"
config.write_text(f"""<fontconfig><dir>{base}/data/fonts</dir>
<cachedir>{base}/cache</cachedir></fontconfig>""")
os.environ.update(HOME=str(base), XDG_CONFIG_HOME=str(base), XDG_DATA_HOME=str(base/'data'),
                  FONTCONFIG_FILE=str(config), XDG_CACHE_HOME=str(base/'cache'))
app = QGuiApplication([])
for source in (ROOT / "shell/MapleUI/fonts/Fraunces.ttf",
               Path("/usr/share/fonts/opentype/urw-base35/C059-BdIta.otf")):
    path = base / ("Font with spaces" + source.suffix.upper())
    shutil.copyfile(source, path)
    viewer = FontViewer(path)
    assert viewer.info["ready"] and not viewer.info["installed"], viewer.info
    engine = window(viewer)
    w, = engine.rootObjects()
    QTest.qWait(120)
    def item(name):
        return w.findChild(QQuickItem, name)
    assert item("family").property("text") == viewer.info["family"]
    item("sample").setProperty("text", "Café Montréal")
    item("fontSize").setProperty("value", 32)
    assert item("sample").property("font").pixelSize() == 32
    assert not viewer.target.exists()
    path.write_bytes(b"changed after preview")
    control = item("installFont")
    pos = control.mapToScene(QPointF(control.width()/2, control.height()/2))
    QTest.mouseClick(w, Qt.LeftButton, pos=pos.toPoint())
    QTest.qWait(100)
    assert not control.isVisible(), item("fontStatus").property("text")
    assert viewer.target.read_bytes() == source.read_bytes()
    assert installed(*viewer.key), viewer.key
    assert FontViewer(source).info["installed"]
    assert "already" in viewer.install()["message"]
    assert not FontViewer(path).info["ready"]
    w.close()
    engine.deleteLater()
    QTest.qWait(20)
assert len(list(font_directory().iterdir())) == 2
link = base / "link.ttf"
link.symlink_to(source)
assert not FontViewer(link).info["ready"]
bad = base / "bad.ttf"
bad.write_bytes(b"OTTO" + bytes(64))
assert not FontViewer(bad).install()["ok"]
print("PASS TTF and OTF preview, account install, font discovery, duplicate and invalid files")

# Check actual Files delegates and the action toolbar, with a recording backend
# so the test cannot launch an application into the developer's session.
engine = QQmlApplicationEngine()
engine.loadData(b"""
import QtQuick
Window {
    visible: true; width: 760; height: 640
    property int calls: 0
    property string lastAction: ""
    Files {
        anchors.fill: parent
        backend: QtObject {
            property bool fileBusy: false
            property string fileMessage: ""
            property var apps: []
            function fileAction(action, source, folder, choice) {
                lastAction = action + ":" + source
                calls++
            }
        }
    }
}
""", QUrl.fromLocalFile(str(ROOT / "shell/FilesFontTest.qml")))
w, = engine.rootObjects()
QTest.qWait(350)
def visual(name, parent):
    if parent.objectName() == name:
        return parent
    for child in parent.childItems():
        found = visual(name, child)
        if found is not None:
            return found
def hit(name, double=False):
    obj = visual(name, w.contentItem())
    assert obj and obj.isVisible() and obj.isEnabled(), name
    pos = obj.mapToScene(QPointF(obj.width()/2, obj.height()/2))
    (QTest.mouseDClick if double else QTest.mouseClick)(w, Qt.LeftButton, pos=pos.toPoint())
    QTest.qWait(120)
hit("file-Font with spaces.TTF")
assert w.property("calls") == 0
assert visual("fileOpen", w.contentItem()).property("text") == "Preview"
hit("fileOpen")
assert w.property("lastAction").startswith("font:file:") and w.property("lastAction").endswith(".TTF")
hit("file-Font with spaces.OTF", double=True)
assert w.property("calls") == 2 and w.property("lastAction").endswith(".OTF")
hit("file-fonts.conf")
hit("fileOpen")
assert w.property("lastAction").startswith("handlers:")
print("PASS Files preview, double-click and ordinary Open with")

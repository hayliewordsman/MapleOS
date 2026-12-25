"""Export the shell logomark, outlined wordmarks and engraving artwork."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile
import math

from PySide6.QtCore import QBuffer, QIODevice, QSize, Qt
from PySide6.QtGui import QGuiApplication, QPainter, QPainterPath, QFont, QTransform
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtSvg import QSvgGenerator

root = Path(__file__).resolve().parents[1]
out = root / "docs/brand"
out.mkdir(exist_ok=True)
app = QGuiApplication([])
engine = QQmlApplicationEngine()
engine.load(str(root / 'shell/MapleUI/Wordmark.qml'))
mark = engine.rootObjects()[0]
mark.setProperty("pixelSize", 256)
stem = mark.findChild(QQuickItem, "wordmarkStem")
suffix = mark.findChild(QQuickItem, "wordmarkSuffix")


def text_path(item, trim=False):
    path = QPainterPath()
    font = item.property("font")
    font.setHintingPreference(QFont.PreferNoHinting)
    text = item.property("text")
    path.addText(0 if trim else item.x(), 0, font, text.strip() if trim else text)
    return path


def data(path):
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    svg = QSvgGenerator()
    svg.setOutputDevice(buf)
    svg.setSize(QSize(3000, 600))
    painter = QPainter(svg)
    painter.fillPath(path, Qt.black)
    painter.end()
    return ET.fromstring(bytes(buf.data())).find(".//{*}path").attrib["d"]


def centred(path, top, target_width):
    box = path.boundingRect()
    scale = target_width / box.width()
    adjusted = QTransform.fromScale(scale, scale).map(path)
    box = adjusted.boundingRect()
    return adjusted.translated(200 - box.center().x(), top - box.top())


# Use the same compound path for the shell, standalone marks and engraving.
source = root / "shell/maple.svg"
leaf = ET.parse(source).getroot().find("{*}path")
shape = leaf.attrib["d"]
assert leaf.attrib["fill-rule"] == "evenodd"
(out / "maple-logomark.svg").write_bytes(source.read_bytes())
for tone, color in (("black", "#000000"), ("white", "#ffffff")):
    (out / f"maple-logomark-{tone}.svg").write_text(
        source.read_text().replace(leaf.attrib["fill"], color)
    )

engraving = root / "docs/keys/Maple-Keys.svg"
for product in ("OS", "technologies", "compute", "book", "keys", "leaf"):
    mark.setProperty("product", product)
    app.processEvents()
    name = mark.property("name")
    path = text_path(stem)
    path.addPath(text_path(suffix))
    box = path.boundingRect()
    w, h = math.ceil(box.width()) + 16, math.ceil(box.height()) + 16
    assert name == ("maplOS" if product == "OS" else "mapl " + product)
    print(name, w, h)
    d = data(path.translated(8-box.left(), 8-box.top()))
    for tone, color in (("dark", "#f5eae0"), ("light", "#30201c")):
        filename = out / (name.replace(" ", "-") + "-on-" + tone + ".svg")
        filename.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">\n'
                            f'<title>{name}</title>\n<path fill="{color}" d="{d}"/>\n</svg>\n')
    if product == "keys":
        top = centred(text_path(stem), 185, 315)
        bottom = centred(text_path(suffix, True), 340, 160)
        assert top.boundingRect().bottom() < 333 and bottom.boundingRect().bottom() < 435
        engraving.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 435" fill="#000">\n'
            '<title>mapl keys | single-colour engraving artwork</title>\n'
            f'<path transform="translate(115 0) scale(4.25)" fill-rule="evenodd" d="{shape}"/>\n'
            f'<path d="{data(top)}"/>\n<path d="{data(bottom)}"/>\n</svg>\n')

bundle = root / "out/mapl-wordmarks.zip"
bundle.parent.mkdir(exist_ok=True)
with ZipFile(bundle, "w", compression=ZIP_DEFLATED) as archive:
    for artwork in sorted(out.glob("*.svg")):
        archive.write(artwork, artwork.name)
    archive.write(engraving, "mapl-keys-engraving.svg")

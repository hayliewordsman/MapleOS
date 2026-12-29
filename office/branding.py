"""Create LibreOffice build artwork from the same type and mark as maplOS."""
from pathlib import Path
import sys

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter, QPainterPath, QColor
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtSvg import QSvgGenerator, QSvgRenderer

app = QGuiApplication([])
shell = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[1] / "shell"
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
engine = QQmlApplicationEngine()
engine.load(str(shell / "MapleUI/Wordmark.qml"))
wordmark = engine.rootObjects()[0]
wordmark.setProperty("product", "office")
wordmark.setProperty("pixelSize", 52)
app.processEvents()
leaf = QSvgRenderer(str(shell / "maple.svg"))
letters = QPainterPath()
for name in ("wordmarkStem", "wordmarkSuffix"):
    item = wordmark.findChild(QQuickItem, name)
    letters.addText(item.x(), 0, item.property("font"), item.property("text"))
assert wordmark.property("name") == "mapl office" and leaf.isValid()
letters = letters.translated(0, -letters.boundingRect().center().y())


def paint(device, scale=1):
    painter = QPainter(device)
    painter.scale(scale, scale)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.fillRect(0, 0, 648, 200, QColor("#211d1e"))
    painter.translate((648 - letters.boundingRect().width() - 78) / 2, 94)
    leaf.render(painter, QRectF(0, -32, 64, 64))
    painter.translate(78, 0)
    painter.fillPath(letters, QColor("#f5eae0"))
    painter.end()


for factor, name in ((1, "intro.png"), (2, "intro-highres.png")):
    image = QImage(648 * factor, 200 * factor, QImage.Format_RGB32)
    paint(image, factor)
    if not image.save(str(out / name)):
        raise OSError(name)
for name in ("about.svg", "logo.svg"):
    svg = QSvgGenerator()
    svg.setFileName(str(out / name))
    svg.setSize(QSize(648, 200))
    svg.setViewBox(QRectF(0, 0, 648, 200))
    svg.setTitle("mapl office")
    paint(svg)
(out / "progress.conf").write_text(
    'PROGRESSBARCOLOR="228,155,130"\nPROGRESSSIZE="540,5"\n'
    'PROGRESSPOSITION="54,170"\nPROGRESSFRAMECOLOR="57,46,45"\n'
    'PROGRESSTEXTCOLOR="245,234,224"\n')

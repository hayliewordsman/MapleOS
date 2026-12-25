"""Rasterize the SVG pack with alpha preserved, including the leaf cutouts."""
from pathlib import Path
from zipfile import ZipFile

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

out = Path(__file__).resolve().parents[1] / "out"
with ZipFile(out / "mapl-wordmarks.zip") as source, ZipFile(out / "mapl-png.zip", "w") as bundle:
    for name in source.namelist():
        svg = QSvgRenderer(source.read(name))
        if not svg.isValid():
            raise ValueError(name)
        size = svg.defaultSize()
        edge = 2048 if name.startswith("maple-logomark") else 4096
        size.scale(edge, edge, Qt.KeepAspectRatio)
        image = QImage(size, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        with QPainter(image) as painter:
            painter.setRenderHint(QPainter.Antialiasing)
            svg.render(painter)
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        if not image.save(buffer, "PNG"):
            raise OSError(name)
        bundle.writestr(Path(name).with_suffix(".png").name, bytes(buffer.data()))

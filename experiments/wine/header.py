"""Render the shell's own QML header with a private offscreen Qt instance."""

import json
import sys
from pathlib import Path

from PySide6 import QtQuick  # noqa: F401 - register QQuickWindow for PySide
from PySide6.QtCore import QBuffer, QIODevice, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine


def capture():
    image = frame.grabWindow()
    data = QBuffer()
    data.open(QIODevice.WriteOnly)
    if not image.save(data, "PNG"):
        app.exit(2)
        return
    sys.stdout.buffer.write(bytes([frame.property("rounding")]) + data.data().data())
    app.quit()


app = QGuiApplication([])
engine = QQmlApplicationEngine()
engine.setInitialProperties(json.load(sys.stdin))
engine.load(str(Path(__file__).with_name("Header.qml").resolve()))
frame = engine.rootObjects()[0]
QTimer.singleShot(40, capture)
sys.exit(app.exec())

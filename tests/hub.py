"""Exercise the standalone Qt Quick preview with synthetic pointer and key input."""

from pathlib import Path

from PySide6.QtCore import QObject, QPoint, QPointF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest

app = QGuiApplication([])
engine = QQmlApplicationEngine()
engine.load(str(Path(__file__).resolve().parents[1] / "shell" / "Preview.qml"))
window = engine.rootObjects()[0]
QTest.qWait(100)


def item(name):
    return window.findChild(QQuickItem, name)


def click(name):
    control = item(name)
    assert control.isVisible() and control.isEnabled(), name
    center = control.mapToScene(QPointF(control.width() / 2, control.height() / 2))
    QTest.mouseClick(window, Qt.LeftButton, pos=center.toPoint())
    QTest.qWait(30)


note = item("note")
note.setProperty("cursorPosition", 9)
draft = note.property("text")
click("peek")
assert window.property("peeking") and not window.property("opened")
click("close")
click("hub")
click("pin")
assert window.property("alongside") and note.isEnabled()
QTest.keyClick(window, Qt.Key_Escape)
assert not window.property("showing") and note.hasActiveFocus()
QTest.keyClick(window, Qt.Key_H, Qt.ControlModifier | Qt.ShiftModifier)
assert window.property("opened")
click("close")
print("PASS mouse, pin, keyboard and focus restoration")

window.resize(390, 780)
QTest.qWait(60)
start = QPoint(175, 765)
QTest.mousePress(window, Qt.LeftButton, pos=start)
QTest.mouseMove(window, start + QPoint(0, -80))
assert window.property("peeking")
QTest.mouseRelease(window, Qt.LeftButton, pos=start)
assert not window.property("showing")
QTest.mousePress(window, Qt.LeftButton, pos=start)
QTest.mouseMove(window, start + QPoint(0, -80))
end = start + QPoint(120, -90)
QTest.mouseMove(window, end)
QTest.mouseRelease(window, Qt.LeftButton, pos=end)
QTest.qWait(40)
assert window.property("opened") and not item("pin").isVisible()
click("close")
assert note.property("text") == draft and note.property("cursorPosition") == 9
print("PASS narrow layout, canceled peek, up-and-right drag and draft retention")

touch = QTest.createTouchDevice()
QTest.touchEvent(window, touch, False).press(0, start, window).commit()
QTest.qWait(35)
QTest.touchEvent(window, touch, False).move(0, start + QPoint(0, -80), window).commit()
QTest.qWait(35)
QTest.touchEvent(window, touch, False).move(0, end, window).commit()
QTest.qWait(35)
QTest.touchEvent(window, touch, False).release(0, end, window).commit()
QTest.qWait(40)
assert window.property("opened")
QTest.mouseClick(window, Qt.LeftButton, pos=QPoint(120, 235))
assert window.property("unread") == 2
click("close")
print("PASS simulated touch and unread count")


def luminance(color):
    channels = (color.redF(), color.greenF(), color.blueF())
    return sum((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) * weight
               for v, weight in zip(channels, (0.2126, 0.7152, 0.0722)))


theme = window.findChild(QObject, "theme")
for surface in ("canvas", "panel", "raised", "line"):
    for text in ("ink", "muted", "maple", "amber", "sage"):
        ratio = (luminance(theme.property(text)) + 0.05) / (luminance(theme.property(surface)) + 0.05)
        assert ratio >= 4.5, (surface, text, ratio)
print("PASS text contrast on dark surfaces including hover")

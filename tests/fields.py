"""Verify field hand-off across the compositor with an independent GTK app."""
import os
from pathlib import Path
import subprocess
from unittest.mock import patch
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from docking import Session, capture, directory, views, wait_for
from wayland_pointer import Pointer

app = QGuiApplication([])
app.setDesktopFileName("org.mapleos.Session")
engine = QQmlApplicationEngine()
engine.load(str(directory / "Continuity.qml"))
root = engine.rootObjects()[0]
session = Session(app, root)
controller = session.touch
output = "HEADLESS-1"
pointer = Pointer()


def shot(name):
    pointer.event(1, 4, 5, 390, 844)
    capture(name, output)


def field(index, mode, private=False):
    pointer.press(100, 145 + index * 60)
    QTest.qWait(420)
    wait_for(lambda: controller.last.get("mode") == mode, f"automatic {mode} layout")
    assert controller.last["protocol"] and controller.last["private"] == private
    if private:
        assert not controller.last["predict"] and not controller.last["capitalize"]


client = None

try:
    wait_for(lambda: views().get("Maple Handset", {}).get("focused"), "handset ready")
    client = subprocess.Popen(["/usr/bin/python3", str(Path(__file__).with_name("field_client.py"))],
                              env=dict(os.environ, GDK_BACKEND="wayland"))
    wait_for(lambda: session.tracker.rows, "missing GTK client")
    ident = next(iter(session.tracker.rows))
    session.tracker.perform(ident, "focus")
    wait_for(lambda: controller.last["edges"], "client focus")
    QTest.qWait(500)
    assert controller.ime.virtual, "missing virtual keyboard on touch-only seat"
    field(1, "email")
    for x, y in [(54, 643), (362, 641), (19, 643), (98, 596), (54, 643), (259, 596)]:
        pointer.press(x, y)
    shot("email")
    field(2, "tel")
    for x, y in [(340, 699), (50, 643), (145, 699)]:
        pointer.press(x, y)
    shot("phone")
    wait_for(lambda: session.tracker.rows[ident]["title"] == "Phone and email OK", "field commits")
    field(3, "text", True)
    for x in (19, 54, 88, 122, 156, 191):
        pointer.press(x, 645)
    QTest.qWait(750)
    shot("private")
    field(4, "digits", True)
    pointer.press(49, 646)
    pointer.press(145, 646)
    QTest.qWait(750)
    shot("pin")
    field(5, "text")
    pointer.press(208, 700)
    pointer.press(87, 644)
    shot("suggest")
    # Complete "He", remove the trailing space, end the sentence and
    # verify automatic capitalization and a French accented letter.
    for x, y in [(110, 595), (363, 645), (307, 815), (178, 815),
                 (53, 647), (27, 595), (78, 595)]:
        pointer.press(x, y)
    shot("fr")
    pointer.press(20, 645)
    wait_for(lambda: session.tracker.rows[ident]["title"] == "Prose OK", "completion, case and accent")
    pointer.press(150, 510)
    wait_for(lambda: not root.property("keyboardOpen"), "blur did not dismiss panel")
    # Simulate the Sway input inventory reported when a USB keyboard connects.
    field(1, "email")
    keyboard = {"type": "keyboard", "name": "USB Keyboard", "libinput": {}}
    with patch.object(session.tracker, "sway", return_value=[keyboard]):
        controller.scan_devices()
    wait_for(lambda: not root.property("keyboardOpen"), "hardware suppression")
    QTest.qWait(350)
    pointer.press(100, 265)
    QTest.qWait(400)
    assert not root.property("keyboardOpen")
    pointer.press(365, 825)
    wait_for(lambda: root.property("keyboardOpen"), "manual override")
    assert controller.last.get("mode") == "tel"
    controller.scan_devices()
    assert controller.auto
    print("PASS hardware suppression, manual override and detach using a simulated device list")
    print("PASS GTK activation, email, telephone, password, PIN, prose and blur")
finally:
    if client:
        client.terminate()
        client.wait(timeout=5)
    controller.stop()
    session.tracker.stop()
    session.stop_devices()

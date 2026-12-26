"""MapleOS single-seat session. Reuse one editor across two Wayland outputs."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from PySide6.QtCore import QTimer, QProcess
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6 import QtQuick  # Register QQuickWindow with the QML engine.
from tracker import Tracker
from music import Music
from documents import Documents
from office import Office


def sway(*args):
    result = subprocess.run(["swaymsg", "-r", *args], capture_output=True, text=True,
                            timeout=2)
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout)
    return json.loads(result.stdout)


def windows(node):
    if node.get("pid") == os.getpid():
        yield node["name"], node
    for child in node.get("nodes", []) + node.get("floating_nodes", []):
        yield from windows(child)


class Session:
    def __init__(self, app, root):
        self.app, self.root = app, root
        self.probe = QProcess(root)
        self.probe.finished.connect(self.report)
        self.pending = {}
        root.deviceRequest.connect(self.control)
        self.refresh_status = QTimer(root, interval=10000)
        self.refresh_status.timeout.connect(self.control)
        self.refresh_status.start()
        self.control()
        app.aboutToQuit.connect(self.stop_devices)
        self.office = Office(root)
        root.setProperty("officeBackend", self.office)
        app.aboutToQuit.connect(self.office.flush)
        self.officeLayout = QTimer(root, singleShot=True, interval=125)
        self.officeLayout.timeout.connect(lambda: self.place_app("mapl office"))
        root.focusOffice.connect(self.officeLayout.start)
        self.documents = Documents(root)
        root.setProperty("noteExporter", self.documents)
        self.music = Music(root)
        root.setProperty("player", self.music)
        self.tracker = Tracker(root, sway)
        app.aboutToQuit.connect(self.tracker.stop)
        self.builtin = os.getenv("MAPLE_HANDSET") or app.primaryScreen().name()
        self.external = None
        self.layout = QTimer(app)
        self.layout.setSingleShot(True)
        self.layout.timeout.connect(self.place)
        self.attempts = 0
        self.musicLayout = QTimer(root, singleShot=True, interval=125)
        self.musicLayout.timeout.connect(lambda: self.place_app("Maple Music"))
        root.focusPlayer.connect(self.musicLayout.start)
        root.layoutRequested.connect(self.request)
        root.notesFocusRequested.connect(self.focus)
        app.screenAdded.connect(self.watch)
        app.screenRemoved.connect(lambda _: QTimer.singleShot(0, self.refresh))
        for screen in app.screens():
            self.watch(screen)

    def stop_devices(self):
        self.refresh_status.stop()
        self.pending.clear()
        if self.probe.state() != QProcess.NotRunning:
            self.probe.kill()
            self.probe.waitForFinished(1000)

    def control(self, key="", value=0):
        if key:
            self.pending[key] = value
        if self.probe.state() != QProcess.NotRunning:
            return
        args = [str(Path(__file__).with_name("devices.py"))]
        if self.pending:
            name = next(iter(self.pending))
            args += [name, str(self.pending.pop(name))]
        self.probe.start(sys.executable, args)

    def report(self, code, status):
        try:
            data = json.loads(bytes(self.probe.readAllStandardOutput()))
        except ValueError:
            data = {"error": "Status unavailable"}
        self.root.setProperty("deviceState", data)
        if self.pending:
            self.control()

    def watch(self, screen):
        screen.geometryChanged.connect(self.refresh)
        QTimer.singleShot(0, self.refresh)

    def refresh(self):
        screens = {s.name(): s for s in self.app.screens()}
        if not screens:
            return
        if self.builtin not in screens:
            self.builtin = self.app.primaryScreen().name()
        external = next((name for name, s in screens.items() if name != self.builtin
                         and s.geometry().width() >= 800 and s.geometry().height() >= 480), None)
        if external is None:
            self.external = None
            geometry = screens[self.builtin].geometry()
            self.root.undock(geometry.width() >= 800 and geometry.height() >= 600)
            self.request()
            return
        self.external = external
        self.root.dock()
        self.request()

    def place_app(self, title):
        target = self.external or self.builtin
        if not re.fullmatch(r"[a-zA-Z0-9_.:-]+", target):
            return
        try:
            node = dict(windows(sway("-t", "get_tree"))).get(title)
            if node:
                sway(f'[con_id={node["id"]}] floating enable, move to output {target}, focus')
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
            print(title, "placement:", exc, file=sys.stderr)

    def focus(self):
        if self.external or self.root.property("standalone"):
            try:
                sway(f'[pid={os.getpid()} title="^Maple Notes$"] focus')
            except RuntimeError:
                self.request()

    def request(self):
        self.attempts = 0
        self.layout.start(100)

    def place(self):
        if not all(re.fullmatch(r"[a-zA-Z0-9_.:-]+", s) for s in (self.builtin, self.external or self.builtin)):
            raise ValueError("Unsupported connector name")
        try:
            clients = dict(windows(sway("-t", "get_tree")))
            phone = clients["Maple Handset"]["id"]
            target = self.external or self.builtin
            if not self.external:
                sway(f"[con_id={phone}] floating disable, border none, focus")
                if not self.root.property("standalone"):
                    return
            else:
                desk = clients["Maple Desktop"]["id"]
                sway(f"[con_id={phone}] move to output {self.builtin}, floating disable, border none; "
                     f"[con_id={desk}] move to output {target}, floating disable, border none")
            if self.root.findChild(QtQuick.QQuickWindow, "officeWindow").isVisible():
                self.officeLayout.start()
            if not self.root.findChild(QtQuick.QQuickWindow, "notesWindow").isVisible():
                return
            note = clients["Maple Notes"]["id"]
            rect = next(s["rect"] for s in sway("-t", "get_outputs")
                        if s["name"] == target)
            w, h = min(550, rect["width"] - 400), min(544, rect["height"] - 110)
            x = rect["x"] + (rect["width"] + min(390, rect["width"] - w - 16) - w) // 2
            y = rect["y"] + (rect["height"] - h - 35) // 2
            sway(f"[con_id={note}] floating enable, move to output {target}, "
                 f"resize set {w} {h}, move absolute position {x} {y}, focus")
            self.root.property("note").forceActiveFocus()
            if self.root.property("musicOpen") and not self.root.property("musicMinimized"):
                self.musicLayout.start()
            print(f"MapleOS: Notes window on {target}", flush=True)
        except (RuntimeError, KeyError, StopIteration, subprocess.TimeoutExpired) as exc:
            self.attempts += 1
            if self.attempts < 20:
                self.layout.start(150)
            else:
                print(f"MapleOS placement failed: {exc}", file=sys.stderr)


def main():
    app = QGuiApplication(sys.argv)
    app.setDesktopFileName("org.mapleos.Session")
    engine = QQmlApplicationEngine()
    engine.load(str(Path(__file__).with_name("Continuity.qml")))
    if not engine.rootObjects():
        return 1
    session = Session(app, engine.rootObjects()[0])
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

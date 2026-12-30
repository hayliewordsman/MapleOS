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
from services import Services
from documents import Documents
from office import Office
from touch import TouchController
from devices import compute_board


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
        self.settingsLayout = QTimer(root, singleShot=True, interval=140)
        self.settingsLayout.timeout.connect(lambda: self.place_app("mapl Settings"))
        root.focusSettings.connect(self.settingsLayout.start)
        self.marketLayout = QTimer(root, singleShot=True, interval=140)
        self.marketLayout.timeout.connect(lambda: self.place_app("mapl App Market"))
        root.focusMarket.connect(self.marketLayout.start)
        self.documents = Documents(root)
        root.setProperty("noteExporter", self.documents)
        self.services = Services(root)
        root.setProperty("services", self.services)
        self.services.start(root.property("shellVersion"))
        app.aboutToQuit.connect(self.services.stop)
        self.music = Music(root)
        app.aboutToQuit.connect(self.music.remember)
        root.setProperty("player", self.music)
        self.tracker = Tracker(root, sway)
        app.aboutToQuit.connect(self.tracker.stop)
        self.builtin = os.getenv("MAPLE_HANDSET") or app.primaryScreen().name()
        self.external = None
        # Read the primary device class once. Attaching a mouse must not
        # turn a tablet into a desktop. A board profile can override detection.
        profile = os.environ.get("MAPL_FORM_FACTOR", "auto")
        try:
            touch = any(d.get("type") == "touch" for d in sway("-t", "get_inputs"))
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired):
            touch = False
        root.setProperty("phoneInstall", profile in ("phone", "mobile", "keys")
                         or (profile == "auto" and touch and not compute_board()))
        root.setProperty("touchPrimary", profile == "tablet" or (profile == "auto" and touch and not compute_board()))
        self.layout = QTimer(app)
        self.layout.setSingleShot(True)
        self.layout.timeout.connect(self.place)
        self.attempts = 0
        self.musicLayout = QTimer(root, singleShot=True, interval=125)
        self.musicLayout.timeout.connect(lambda: self.place_app("Maple Music"))
        root.focusPlayer.connect(self.musicLayout.start)
        root.layoutRequested.connect(self.request)
        root.notesFocusRequested.connect(self.focus)
        self.typing_window = None
        self.fit_timer = QTimer(root, singleShot=True, interval=110)
        self.fit_timer.timeout.connect(self.fit_editor)
        root.heightChanged.connect(lambda *_: self.fit_timer.start() if self.typing_window else None)
        self.touch = TouchController(app, root, self)
        app.screenAdded.connect(self.watch)
        app.screenRemoved.connect(lambda _: QTimer.singleShot(0, self.refresh))
        for screen in app.screens():
            self.watch(screen)

    def reserve_editor(self, target):
        """Save a floating tablet window before the panel changes the work area."""
        if target is self.root or not self.root.property("tablet"):
            return
        try:
            node = dict(windows(sway("-t", "get_tree"))).get(target.title())
            if node and node["focused"] and not node.get("fullscreen_mode"):
                self.typing_window = (node["id"], node["rect"], target.minimumHeight())
        except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
            print("Keyboard placement:", exc, file=sys.stderr)

    def fit_editor(self, restore=False):
        if not self.typing_window:
            return
        ident, rect, minimum = self.typing_window
        y, h = rect["y"], rect["height"]
        if restore:
            self.typing_window = None
            self.fit_timer.stop()
        else:
            top = self.root.screen().geometry().y()
            bottom = top + self.root.height() - 30
            h = min(h, max(minimum, bottom - top - 52))
            y = max(top, min(y, bottom - h))
        try:
            sway(f'[con_id={ident} pid={os.getpid()}] resize set {rect["width"]} {h}, '
                 f'move absolute position {rect["x"]} {y}')
        except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
            print("Keyboard layout:", exc, file=sys.stderr)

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
        if self.touch.active:
            self.touch.show(False)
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
            windowed = min(geometry.width(), geometry.height()) >= 600
            self.root.undock(windowed)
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
                cmd = f'[con_id={node["id"]}] floating enable, move to output {target}'
                if not self.external and self.root.property("tablet") and not node.get("fullscreen_mode"):
                    rect = self.app.primaryScreen().geometry()
                    w = min(node["rect"]["width"], rect.width() - 32)
                    h = min(node["rect"]["height"], rect.height() - 164)
                    cmd += (f", resize set {w} {h}, move absolute position "
                            f"{rect.x() + (rect.width()-w)//2} {rect.y() + (rect.height()-h-50)//2}")
                sway(cmd + ", focus")
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
            print(title, "placement:", exc, file=sys.stderr)

    def focus(self):
        if self.external or self.root.property("standalone"):
            try:
                sway(f'[pid={os.getpid()} title="^Maple Notes$"] focus')
            except RuntimeError:
                self.request()

    def request(self):
        self.touch.next_update.start()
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
            if "mapl Settings" in clients:
                self.settingsLayout.start()
            if self.root.findChild(QtQuick.QQuickWindow, "officeWindow").isVisible():
                self.officeLayout.start()
            if not self.root.findChild(QtQuick.QQuickWindow, "notesWindow").isVisible():
                return
            note = clients["Maple Notes"]["id"]
            rect = next(s["rect"] for s in sway("-t", "get_outputs")
                        if s["name"] == target)
            w, h = min(550, rect["width"] - 400), min(544, rect["height"] - 158)
            tablet = not self.external and self.root.property("tablet")
            if tablet:
                w, h = min(600, rect["width"] - 38), min(610, rect["height"] - 164)
            offset = 0 if tablet else min(390, rect["width"] - w - 16)
            x = rect["x"] + (rect["width"] + offset - w) // 2
            y = rect["y"] + (rect["height"] - h - (50 if tablet else 35)) // 2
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

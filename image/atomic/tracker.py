"""Maintain a single live task list for both MapleOS outputs."""

import json
import os
import shutil
import subprocess
import sys

from PySide6.QtCore import QObject, QProcess, QSettings, QStandardPaths, QTimer, Signal
from PySide6.QtGui import QIcon
from suite import MODULES
from software import FLATPAKS, flatpak_ids
from tasks import MAIL_IDS, action, applications, groups, launcher, records, snap_commands


SUITE = {"libreoffice-" + name: name for name in MODULES}


class Tracker(QObject):
    inputsChanged = Signal()
    symPressed = Signal()

    def __init__(self, root, sway):
        super().__init__(root)
        self.root, self.sway = root, sway
        self.rows = {}
        self.settings = QSettings("MapleOS", "Dock")
        self.pins = self.settings.value("pins", [], type=list)
        self.dirs = QStandardPaths.standardLocations(
            QStandardPaths.ApplicationsLocation
        )
        self.previous = None
        self.stopping = False
        self.refresh = QTimer(self, singleShot=True, interval=55)
        self.refresh.timeout.connect(self.snapshot)
        self.events = QProcess(self)
        self.events.readyReadStandardOutput.connect(self.read)
        self.events.finished.connect(self.restart)
        self.events.setStandardErrorFile(QProcess.nullDevice())
        self.retry = QTimer(self, singleShot=True, interval=1200)
        self.retry.timeout.connect(self.subscribe)
        root.taskAction.connect(self.perform)
        root.pinAction.connect(self.pin)
        root.launchPinned.connect(self.launch)
        if not QIcon.themeName():
            QIcon.setThemeSearchPaths(
                QStandardPaths.locateAll(QStandardPaths.GenericDataLocation, "icons",
                                         QStandardPaths.LocateDirectory) + QIcon.themeSearchPaths()
            )
            QIcon.setThemeName("hicolor")
        self.catalog = set()
        root.scanApps.connect(self.scan)
        root.snapRequested.connect(self.snap)
        root.launchInstalled.connect(self.launch_installed)
        self.subscribe()

    def subscribe(self):
        self.events.start(
            "swaymsg",
            [
                "-m",
                "-r",
                "-t",
                "subscribe",
                '["window","workspace","output","binding","input"]',
            ],
        )
        self.refresh.start()

    def restart(self):
        if not self.stopping:
            self.retry.start()

    def stop(self):
        self.stopping = True
        self.retry.stop()
        self.refresh.stop()
        if self.events.state() != QProcess.NotRunning:
            self.events.kill()
            self.events.waitForFinished(1000)

    def snap(self, mode):
        try:
            for command in snap_commands(self.sway("-t", "get_tree"), os.getpid(), mode):
                self.sway(command)
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            print("Window arrangement failed:", exc, file=sys.stderr)

    def read(self):
        while self.events.canReadLine():
            line = bytes(self.events.readLine())
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and "input" in event:
                self.inputsChanged.emit()
                continue
            command = event.get("binding", {}).get("command", "") if isinstance(event, dict) else ""
            if command == "nop mapl-sym":
                self.symPressed.emit()
                continue
            if command.startswith("nop mapl-snap-"):
                self.snap(command.removeprefix("nop mapl-snap-"))
            if (
                isinstance(event, dict)
                and event.get("binding", {}).get("command") == "nop maple-overview"
            ):
                if self.handheld():
                    active = next(
                        (row for row in self.rows.values() if row["focused"]), None
                    )
                    if active:
                        self.perform(active["id"], "hide")
                self.root.toggleTasks()
        if not self.refresh.isActive():
            self.refresh.start()

    def snapshot(self):
        try:
            tree = self.sway("-t", "get_tree")
        except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as error:
            print("MapleOS task refresh:", error, file=sys.stderr)
            self.refresh.start(1000)
            return
        previous = self.rows
        self.rows = {r["id"]: r for r in records(tree, os.getpid())}
        if self.handheld():
            for ident, row in self.rows.items():
                if ident not in previous and (row["key"] in SUITE or row["key"] in {"org.maplos.Terminal", "org.gnome.Snapshot", "org.gnome.Loupe", "firefox"}) and row["focused"]:
                    self.perform(ident, "focus")
        current = groups(self.rows.values(), self.pins, self.dirs)
        if current != self.previous:
            self.root.setProperty("tasks", current)
            self.previous = current
        self.refresh.setInterval(55)

    def handheld(self):
        return self.root.property("mobile") and not self.root.property("docked")

    def perform(self, ident, verb):
        row = self.rows.get(ident)
        if row is None:
            self.refresh.start()
            return
        cmd = action(row, verb)
        # Explicit selection from the handheld task list requests the entire
        # display. A floating desktop window may be wider than the phone.
        if cmd and verb == "focus" and self.handheld():
            cmd += ", fullscreen enable"
        try:
            if cmd:
                self.sway(cmd)
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
            print("MapleOS window action:", exc, file=sys.stderr)
        self.refresh.start()

    def pin(self, key):
        if key in self.pins:
            self.pins.remove(key)
        elif launcher(key, self.dirs) and any(
            r["key"] == key for r in self.rows.values()
        ):
            self.pins.append(key)
        self.settings.setValue("pins", self.pins)
        self.refresh.start()

    def scan(self):
        entries = [entry for entry in applications(self.dirs)
                   if not (os.getenv("MAPL_REMOTE_SESSION") == "1" and entry["key"].lower().startswith("waydroid"))
                   if entry["key"].lower() not in MAIL_IDS | {"libreoffice-startcenter"}] if shutil.which("gio") else []
        for entry in entries:
            if entry["key"] in SUITE:
                entry["name"] = "mapl office " + SUITE[entry["key"]].capitalize()
            if entry["key"] in SUITE or not QIcon.hasThemeIcon(entry["themeIcon"]):
                entry["themeIcon"] = ""
        if shutil.which("flatpak"):
            local=flatpak_ids()
            entries=[entry for entry in entries if entry["key"] not in local]
            for key in sorted(local):
                entries.append(dict(key=key,name=FLATPAKS[key],group="Flathub",icon="layout-grid",tone=3,flatpak=True))
        self.catalog = {entry["key"] for entry in entries}
        self.root.setProperty("installedApps", entries)

    def launch_installed(self, key):
        if key in self.catalog and key in flatpak_ids():
            QProcess.startDetached("flatpak",["--user","run",key])
        elif key in self.catalog and key in SUITE:
            self.launch_module(key)
        elif key in self.catalog:
            path = launcher(key, self.dirs)
            if path:
                QProcess.startDetached("gio", ["launch", path])

    def launch_module(self, key):
        problem = self.root.property("officeBackend").launch(
            SUITE[key], self.handheld(), self.root.property("officeLight"))
        if problem:
            print(problem, file=sys.stderr)

    def launch(self, key):
        path = launcher(key, self.dirs)
        if key in self.pins and path and key in SUITE:
            self.launch_module(key)
        elif key in self.pins and key == "firefox" and shutil.which("mapl-browser"):
            QProcess.startDetached("mapl-browser", [])
        elif key in self.pins and path and shutil.which("gio"):
            QProcess.startDetached("gio", ["launch", path])

"""One live data source for the handset and the docked desktop."""

import json
import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from bridge import Bridge
from PySide6.QtCore import (
    Property,
    QObject,
    QProcess,
    QStandardPaths,
    QTimer,
    QUrl,
    Signal,
    Slot,
)

HERE = Path(__file__).parent


class Services(QObject):
    changed = Signal()
    feedback = Signal()
    draftChanged = Signal(int)
    filesChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        home = Path(QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation)) / "maplos/hub"
        home.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = sqlite3.connect(home / "inbox.sqlite", isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
          PRAGMA secure_delete=ON;
          CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, uid TEXT, payload TEXT,
            stamp TEXT, read INTEGER DEFAULT 0, flagged INTEGER DEFAULT 0,
            dismissed INTEGER DEFAULT 0, draft TEXT DEFAULT '', delivery TEXT DEFAULT '',
            UNIQUE(source,uid));
          DELETE FROM events WHERE source='bus';
          UPDATE events SET delivery='Check delivery before retrying' WHERE delivery='Sending…';
        """)
        self.status = ""
        self.bus = None
        self.worker = None
        self.remoteJob = None
        self.remoteNote = ""
        self.remoteState = {}
        self.stopping = False
        self.networkJob = None
        self.networkNote = ""
        self.softwareJob = None
        self.softwareNote = ""
        self.androidFallback = ""
        self.offer = {}
        self.restartPending = False
        self.checking = False
        self.file_job = None
        self.file_note = ""
        self.handlers = []
        self.bridge = Bridge(self)
        self.bridge.arrived.connect(self.arrival)
        self.bridge.completed.connect(self.handoff)
        self.bridge.changed.connect(self.reload)
        self.ready = False
        self.reload()

    def start(self, version):
        self.bridge.start()
        if os.getenv("DBUS_SESSION_BUS_ADDRESS"):
            self.bus = QProcess(self)
            self.bus.readyReadStandardOutput.connect(self.notifications)
            self.bus.finished.connect(self.disconnected)
            self.bus.start("/usr/bin/python3", [str(HERE / "notifications.py"), version])

    def stop(self):
        self.stopping = True
        self.bridge.stop()
        for job in (self.bus, self.worker, self.file_job, self.softwareJob, self.remoteJob):
            if job and job.state() != QProcess.NotRunning:
                job.closeWriteChannel()
                if not job.waitForFinished(800):
                    job.kill()
                    job.waitForFinished(500)

    def disconnected(self, *_):
        self.ready = False
        self.db.execute("DELETE FROM events WHERE source='bus'")
        self.reload()

    def notifications(self):
        while self.bus.canReadLine():
            data = json.loads(bytes(self.bus.readLine()))
            if "ready" in data:
                self.ready = True
                self.changed.emit()
            elif "close" in data:
                self.db.execute("DELETE FROM events WHERE source='bus' AND uid=?", (str(data["close"]),))
                self.reload()
            else:
                self.add("bus", dict(data, uid=str(data["ident"])), replace=True)
                self.reload()

    def add(self, source, item, replace=False):
        stamp = item.get("date") or datetime.now().isoformat()
        sql = "INSERT INTO events(source,uid,payload,stamp) VALUES(?,?,?,?) ON CONFLICT(source,uid) "
        sql += (
            "DO UPDATE SET payload=excluded.payload,stamp=excluded.stamp,read=0"
            if replace
            else "DO NOTHING"
        )
        self.db.execute(sql, (source, item["uid"], json.dumps(item), stamp))

    def reload(self):
        self.items = []
        today = datetime.now().date()
        for row in self.db.execute("SELECT * FROM events WHERE dismissed=0 ORDER BY stamp DESC,id DESC"):
            item = json.loads(row["payload"])
            stamp = datetime.fromisoformat(row["stamp"]).astimezone()
            label = {today: "Today", today - timedelta(days=1): "Yesterday"}.get(
                stamp.date(), stamp.strftime("%b %d, %Y")
            )
            linked = row["source"] == "thunderbird" and row["uid"] in self.bridge.keys
            recipient = item.get("recipient", "") if linked or row["source"] == "sms" else ""
            self.items.append(
                {
                    "id": row["id"],
                    "type": "Apps" if row["source"] == "bus" and item["category"] == "Texts" else item["category"],
                    "title": item["title"],
                    "sender": "",
                    "recipient": recipient,
                    "body": item["body"],
                    "detail": item.get("detail", ""),
                    "date": stamp.isoformat(),
                    "day": label,
                    "time": stamp.strftime("%H:%M"),
                    "read": bool(row["read"]),
                    "flagged": bool(row["flagged"]),
                    "actionable": linked or item.get("actionable", False),
                    "delivery": row["delivery"],
                    "source": row["source"],
                }
            )
        self.changed.emit()

    events = Property("QVariantList", lambda self: self.items, notify=changed)
    thunderbirdConnected = Property(bool, lambda self: self.bridge.peer is not None, notify=changed)
    connected = Property(bool, lambda self: self.ready, notify=changed)
    busy = Property(bool, lambda self: self.worker is not None, notify=feedback)
    message = Property(str, lambda self: self.status, notify=feedback)
    fileMessage = Property(str, lambda self: self.file_note, notify=filesChanged)
    fileBusy = Property(bool, lambda self: self.file_job is not None, notify=filesChanged)
    apps = Property("QVariantList", lambda self: self.handlers, notify=filesChanged)

    def note(self, text):
        self.status = text
        self.feedback.emit()

    @Slot(int, str)
    def eventAction(self, ident, verb):
        row = self.db.execute("SELECT * FROM events WHERE id=?", (ident,)).fetchone()
        if not row:
            return
        if verb == "open" and row["source"] == "thunderbird":
            if not self.bridge.request(row["uid"], "open"):
                self.thunderbird()
            return
        if verb in ("read", "flagged"):
            self.db.execute(f"UPDATE events SET {verb}=1-{verb} WHERE id=?", (ident,))
        elif verb in ("dismiss", "open") and row["source"] == "bus":
            if self.bus:
                self.bus.write((json.dumps([verb, int(row["uid"])]) + "\n").encode())
            return
        elif verb == "dismiss" and not row["draft"]:
            # Retain only the remote identity so refreshing cannot resurrect a dismissal.
            self.db.execute("UPDATE events SET dismissed=1,payload='{}' WHERE id=?", (ident,))
        self.reload()

    @Slot()
    def thunderbird(self):
        started, _ = QProcess.startDetached("thunderbird", [])
        if not started:
            self.note("Thunderbird is unavailable on this system.")

    def arrival(self, uid, author, subject):
        self.add(
            "thunderbird",
            dict(
                uid=uid,
                category="Email",
                title=author,
                body=subject,
                recipient=author,
                detail="Review the original and send in Thunderbird.",
            ),
        )
        self.reload()

    def handoff(self, uid, action, ok):
        if action == "open":
            if ok:
                self.db.execute("UPDATE events SET read=1 WHERE source='thunderbird' AND uid=?", (uid,))
            else:
                self.thunderbird()
        else:
            self.db.execute(
                "UPDATE events SET delivery=? WHERE source='thunderbird' AND uid=?",
                ("Review in Thunderbird" if ok else "Check Thunderbird before retrying", uid),
            )
        self.reload()

    @Slot(int, result=str)
    def draft(self, ident):
        row = self.db.execute("SELECT draft FROM events WHERE id=?", (ident,)).fetchone()
        return row[0] if row else ""

    @Slot(int, str)
    def saveDraft(self, ident, text):
        self.db.execute(
            "UPDATE events SET draft=? WHERE id=? AND dismissed=0 AND delivery!='Sending…'",
            (text, ident),
        )
        self.draftChanged.emit(ident)

    @Slot()
    def checkTexts(self):
        self.requestSms()

    @Slot(int)
    def send(self, ident):
        row = self.db.execute("SELECT * FROM events WHERE id=? AND dismissed=0", (ident,)).fetchone()
        if not row or not row["draft"].strip() or self.busy:
            return
        if row["source"] == "thunderbird":
            if self.bridge.request(row["uid"], "reply", row["draft"]):
                status = "Opening Thunderbird…"
            else:
                status = "Check Thunderbird and retry with a shorter reply."
            self.db.execute("UPDATE events SET delivery=? WHERE id=?", (status, ident))
            self.reload()
        elif row["source"] == "sms":
            self.requestSms(ident, json.loads(row["payload"]), row["draft"])

    def requestSms(self, ident=None, event=None, text=None):
        if self.busy:
            return
        if ident:
            self.db.execute("UPDATE events SET delivery='Sending…' WHERE id=?", (ident,))
            self.reload()
        job = self.worker = QProcess(self)
        self.note("Sending…" if ident else "Checking for texts…")

        def finished(code, *_):
            if self.worker != job:
                return
            self.worker = None
            try:
                items = json.loads(bytes(job.readAllStandardOutput())) if code == 0 else None
            except ValueError:
                items = None
            job.deleteLater()
            if ident:
                status = "Sent" if items is not None else "Check delivery before retrying"
                self.db.execute(
                    "UPDATE events SET delivery=?,draft=CASE WHEN ? THEN '' ELSE draft END WHERE id=?",
                    (status, items is not None, ident),
                )
            elif items is None:
                status = "Check modem, SIM and messaging permissions."
            else:
                for item in items:
                    self.add("sms", item)
                status = "Checked for texts."
            self.note(status)
            self.reload()

        job.finished.connect(finished)
        job.errorOccurred.connect(lambda err: finished(1) if err == QProcess.FailedToStart else None)
        job.setStandardErrorFile(QProcess.nullDevice())
        job.start("/usr/bin/python3", [str(HERE / "communications.py")])
        job.write(json.dumps(dict(event=event, text=text)).encode())
        job.closeWriteChannel()
        timer = QTimer(job, singleShot=True, interval=90000)
        timer.timeout.connect(job.kill)
        timer.start()

    @Slot()
    def lock(self):
        QProcess.startDetached("/usr/bin/swaylock", ["-c", "191617"])

    @Slot()
    def terminal(self):
        QProcess.startDetached("/usr/bin/python3", [str(HERE / "terminal.py")])

    @Slot(str, QUrl, QUrl, str)
    def fileAction(self, action, source, folder, choice):
        if self.file_job or not folder.isLocalFile():
            return
        if action == "font" and source.isLocalFile():
            self.handlers = []
            ok, _ = QProcess.startDetached(
                "/usr/bin/python3", [str(HERE / "fontviewer.py"), source.toLocalFile()])
            self.file_note = "Opened font preview" if ok else "Could not open font preview"
            self.filesChanged.emit()
            return
        job = self.file_job = QProcess(self)
        self.file_note = "Working…"
        self.handlers = []
        self.filesChanged.emit()

        def done(code, *_):
            if self.file_job != job:
                return
            self.file_job = None
            try:
                data = json.loads(bytes(job.readAllStandardOutput())) if not code else None
            except ValueError:
                data = None
            if isinstance(data, list):
                self.handlers = data
                self.file_note = "Choose an application" if data else "No matching application"
            else:
                self.file_note = data or "File operation failed"
            job.deleteLater()
            self.filesChanged.emit()

        job.finished.connect(done)
        job.errorOccurred.connect(lambda err: done(1) if err == QProcess.FailedToStart else None)
        job.start(
            "/usr/bin/python3",
            [str(HERE / "fileops.py"), action, source.toLocalFile(), folder.toLocalFile(), choice],
        )

    softwareChanged = Signal()
    ethernetChanged = Signal()
    ethernetBusy = Property(bool, lambda self: self.networkJob is not None, notify=ethernetChanged)
    ethernetMessage = Property(str, lambda self: self.networkNote, notify=ethernetChanged)

    @Slot(str, str, str, str, str)
    def connectEthernet(self, device, address, mask, gateway, dns):
        if self.networkJob:
            return
        job = self.networkJob = QProcess(self)
        self.networkNote = "Testing the route and GitHub DNS lookup…"
        self.ethernetChanged.emit()

        def finished(code, *_):
            if self.networkJob != job:
                return
            self.networkJob = None
            message = bytes(job.readAllStandardOutput()).decode(errors="replace").strip()
            self.networkNote = message if code == 0 and message else "Could not run Ethernet setup."
            self.ethernetChanged.emit()
            job.deleteLater()

        job.finished.connect(finished)
        job.errorOccurred.connect(lambda err: finished(1) if err == QProcess.FailedToStart else None)
        job.start("/usr/bin/python3", [str(HERE / "ethernet.py")])
        job.write(json.dumps([device, address, mask, gateway, dns]).encode())
        job.closeWriteChannel()

    softwareBusy = Property(bool, lambda self: self.softwareJob is not None, notify=softwareChanged)
    updateOffer = Property("QVariantMap", lambda self: self.offer, notify=softwareChanged)
    restartReady = Property(bool, lambda self: self.restartPending, notify=softwareChanged)
    updateMessage = Property(
        str, lambda self: self.softwareNote if self.checking else "", notify=softwareChanged
    )
    offerAndroidDesktop = Property(bool, lambda self: bool(self.androidFallback), notify=softwareChanged)
    marketMessage = Property(
        str, lambda self: self.softwareNote if not self.checking else "", notify=softwareChanged
    )

    @Property("QVariantList", constant=True)
    def catalogue(self):
        from software import FLATPAKS
        from android import STORES, bundle_issue

        return [dict(name=v, key=k, group="Flathub") for k, v in FLATPAKS.items()] + [
            dict(name=v, key=k, group="Waydroid", issue=bundle_issue(k)) for k, v in STORES.items()
        ]

    @Slot(bool)
    def browser(self, light):
        QProcess.startDetached(
            "/usr/bin/python3", ["-c", "import software; software.browser(" + str(bool(light)) + ")"], str(HERE)
        )

    @Slot(str, str)
    def software(self, action, key):
        if self.softwareJob:
            return
        if action == "android-desktop":
            if not self.androidFallback:
                return
            key = self.androidFallback
        job = self.softwareJob = QProcess(self)
        self.androidFallback = ""
        self.checking = action in ("check", "rollback", "stage", "restart", "poweroff")
        if self.checking:
            self.offer = {}
        self.softwareNote = {
            "check": "Checking GitHub…",
            "stage": "Approve the update to download, verify and prepare it for restart…",
            "restart": "Requesting restart…",
            "poweroff": "Requesting power off…",
            "rollback": "Waiting for administrator approval…",
            "android": "Starting Android…",
            "android-desktop": "Opening the Android desktop…",
        }.get(action, "Working…")
        self.softwareChanged.emit()

        def progress():
            while job.canReadLine():
                self.softwareNote = bytes(job.readLine()).decode(errors="replace").strip()
                self.softwareChanged.emit()

        if action == "android":
            job.readyReadStandardOutput.connect(progress)

        def finished(code, *_):
            if self.softwareJob != job:
                return
            if action == "android":
                progress()
            self.softwareJob = None
            self.softwareNote = self.softwareNote if action == "android" and code == 0 else (
                bytes(job.readAllStandardOutput()).decode(errors="replace").strip().split("\n")[-1]
                if code == 0
                else (
                    {
                        "check": "The local update checker failed. Restart Settings and try again.",
                        "stage": "Could not stage the update. Check your deployment status.",
                        "restart": "Restart cancelled or blocked. Check open apps and administrator permissions.",
                        "poweroff": "Power off cancelled or blocked. Check open apps and administrator permissions.",
                        "rollback": "Check the deployment status before retrying.",
                        "android": "Check Android support and permissions.",
                        "android-desktop": "Could not open the Android desktop.",
                    }.get(action, "Check Flatpak, the user Flathub remote and your connection.")
                )
            )
            if action == "android" and code == 0:
                self.androidFallback = key if self.softwareNote.startswith("Requested ") else ""
            if action == "check" and self.softwareNote.startswith("{"):
                try:
                    self.offer = json.loads(self.softwareNote)
                    self.softwareNote = ""
                except ValueError:
                    self.softwareNote = "Could not read the update offer."
            if action in ("stage", "rollback") and self.softwareNote.startswith(("Update staged.", "Rollback queued.")):
                self.restartPending = True
            job.deleteLater()
            self.softwareChanged.emit()

        job.finished.connect(finished)
        job.errorOccurred.connect(lambda err: finished(1) if err == QProcess.FailedToStart else None)
        job.start("/usr/bin/python3", [str(HERE / "software.py"), action, key])

    remoteChanged = Signal()
    remoteInfo = Property("QVariantMap", lambda self: self.remoteState, notify=remoteChanged)
    remoteMessage = Property(str, lambda self: self.remoteNote, notify=remoteChanged)
    remoteBusy = Property(bool, lambda self: self.remoteJob is not None, notify=remoteChanged)
    remoteSession = Property(bool, lambda self: os.getenv("MAPL_REMOTE_SESSION") == "1", constant=True)

    @Slot(str, str, "QVariantList")
    def manageRemote(self, action, name, values):
        if (self.stopping or self.remoteJob or self.remoteSession
                or action not in ("status", "start", "stop", "create")):
            return
        helper = "/usr/libexec/mapl-remote-admin"
        change = action != "status"
        job = self.remoteJob = QProcess(self)
        if change:
            self.remoteNote = "Waiting for administrator approval…"
        self.remoteChanged.emit()

        def finished(code, *_):
            if self.remoteJob != job:
                return
            self.remoteJob = None
            output = bytes(job.readAllStandardOutput()).decode(errors="replace").strip()
            job.deleteLater()
            if change:
                self.remoteNote = {126: "Cancelled.", 127: "Approval unavailable."}.get(
                    code, output or "Could not complete this action.")
                self.manageRemote("status", "", [])
            else:
                try:
                    data = json.loads(output)
                    if code or not isinstance(data, dict) or not isinstance(data.get("users"), list):
                        raise ValueError
                    self.remoteState = data
                except ValueError:
                    self.remoteState = {}
                    self.remoteNote = "Remote desktop management is unavailable on this system."
            self.remoteChanged.emit()

        job.finished.connect(finished)
        job.errorOccurred.connect(lambda err: finished(1) if err == QProcess.FailedToStart else None)
        job.setStandardErrorFile(QProcess.nullDevice())
        if change:
            job.start("/usr/bin/pkexec", [helper, action, name])
            job.write(json.dumps(values, ensure_ascii=False).encode())
        else:
            job.start(helper, ["status"])
        job.closeWriteChannel()

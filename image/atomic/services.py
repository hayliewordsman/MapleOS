"""One live data source for the handset and the docked desktop."""

import json
import os
import re
import sqlite3
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from communications import address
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
          CREATE TABLE IF NOT EXISTS accounts(key TEXT PRIMARY KEY, data TEXT);
          CREATE TABLE IF NOT EXISTS contacts(address TEXT PRIMARY KEY, name TEXT);
          CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, uid TEXT, payload TEXT,
            stamp TEXT, read INTEGER DEFAULT 0, flagged INTEGER DEFAULT 0,
            dismissed INTEGER DEFAULT 0, draft TEXT DEFAULT '', delivery TEXT DEFAULT '',
            UNIQUE(source,uid));
          DELETE FROM events WHERE source='bus';
          UPDATE events SET delivery='Check delivery before retrying' WHERE delivery='Sending…';
        """)
        self.status = "Connect Mail or check for texts."
        self.bus = None
        self.worker = None
        self.file_job = None
        self.file_note = ""
        self.handlers = []
        self.ready = False
        self.reload()

    def start(self, version):
        if os.getenv("DBUS_SESSION_BUS_ADDRESS"):
            self.bus = QProcess(self)
            self.bus.readyReadStandardOutput.connect(self.notifications)
            self.bus.finished.connect(self.disconnected)
            self.bus.start("/usr/bin/python3", [str(HERE / "notifications.py"), version])

    def stop(self):
        for job in (self.bus, self.worker, self.file_job):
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
        people = dict(self.db.execute("SELECT address,name FROM contacts ORDER BY name"))
        self.people = [{"address": a, "name": n} for a, n in people.items()]
        self.mail = [json.loads(row[0]) for row in self.db.execute("SELECT data FROM accounts")]
        addresses = {a["key"]: a["address"] for a in self.mail}
        self.items = []
        today = datetime.now().date()
        for row in self.db.execute("SELECT * FROM events WHERE dismissed=0 ORDER BY stamp DESC,id DESC"):
            item = json.loads(row["payload"])
            stamp = datetime.fromisoformat(row["stamp"])
            label = {today: "Today", today - timedelta(days=1): "Yesterday"}.get(
                stamp.date(), stamp.strftime("%b %d, %Y")
            )
            recipient = item.get("recipient", "")
            self.items.append(
                {
                    "id": row["id"],
                    "type": item["category"],
                    "title": people.get(item["title"], item["title"]),
                    "sender": addresses.get(row["source"], ""),
                    "recipient": recipient,
                    "body": item["body"],
                    "detail": item.get("detail", ""),
                    "day": label,
                    "time": stamp.strftime("%H:%M"),
                    "read": bool(row["read"]),
                    "flagged": bool(row["flagged"]),
                    "actionable": item.get("actionable", False),
                    "delivery": row["delivery"],
                    "source": row["source"],
                }
            )
        self.changed.emit()

    events = Property("QVariantList", lambda self: self.items, notify=changed)
    contacts = Property("QVariantList", lambda self: self.people, notify=changed)
    accounts = Property("QVariantList", lambda self: self.mail, notify=changed)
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

    @Slot(str, str)
    def contact(self, name, target):
        if address(target) or re.fullmatch(r"\+?\d{3,15}", target):
            if name.strip():
                self.db.execute("INSERT OR REPLACE INTO contacts VALUES (?,?)", (target, name.strip()))
            else:
                self.db.execute("DELETE FROM contacts WHERE address=?", (target,))
            self.reload()
            self.note("Contacts updated")
        else:
            self.note("Enter an email address or phone number.")

    @Slot(str, str)
    def appointment(self, title, date):
        try:
            when = datetime.strptime(date, "%Y-%m-%d %H:%M")
            if not title.strip():
                raise ValueError
        except ValueError:
            self.note("Enter a title and local date as YYYY-MM-DD HH:MM.")
            return
        self.add(
            "calendar",
            {
                "uid": uuid.uuid4().hex,
                "category": "Calendar",
                "title": title.strip(),
                "body": when.strftime("%A, %d %B · %H:%M"),
                "date": when.isoformat(),
            },
        )
        self.reload()
        self.note("Added to Hub → Calendar")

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

    microsoftAvailable = Property(
        bool, lambda self: bool(os.getenv("MAPL_MICROSOFT_CLIENT_ID")), constant=True
    )

    @Slot(str)
    def signIn(self, user):
        if not address(user) or not self.microsoftAvailable:
            self.note("Check the email address and Microsoft registration.")
            return
        key = next(
            (a["key"] for a in self.mail if a["address"] == user and a.get("microsoft")),
            uuid.uuid4().hex,
        )
        self.request(
            "connect",
            {
                "address": user,
                "key": key,
                "incoming": "outlook.office365.com",
                "outgoing": "smtp.office365.com",
                "protocol": "IMAP",
                "oauth": True,
                "microsoft": True,
            },
        )

    @Slot(str, str, str, str, str, bool)
    def connectMail(self, user, incoming, outgoing, password, protocol, oauth):
        if (
            not address(user)
            or not password
            or protocol not in ("IMAP", "POP3")
            or (oauth and protocol != "IMAP")
            or not all(re.fullmatch(r"[A-Za-z0-9.-]+", host) for host in (incoming, outgoing))
        ):
            self.note("Check email, server names and credentials.")
            return
        key = next(
            (
                a["key"]
                for a in self.mail
                if a["address"] == user
                and a["incoming"] == incoming
                and a["protocol"] == protocol
                and not a.get("microsoft")
            ),
            uuid.uuid4().hex,
        )
        self.request(
            "connect",
            {
                "address": user,
                "key": key,
                "incoming": incoming,
                "outgoing": outgoing,
                "protocol": protocol,
                "oauth": oauth,
            },
            password=password,
        )

    def account(self, key):
        return {"key": "sms"} if key == "sms" else next((a for a in self.mail if a["key"] == key), None)

    @Slot(str, str)
    def manage(self, key, action):
        account = self.account(key)
        if account and action in ("sync", "remove") and (key != "sms" or action == "sync"):
            self.request(action, account)

    @Slot(int)
    def send(self, ident):
        row = self.db.execute("SELECT * FROM events WHERE id=? AND dismissed=0", (ident,)).fetchone()
        if not row or not row["draft"].strip() or self.busy:
            return
        account = self.account(row["source"])
        event = json.loads(row["payload"])
        if account and event.get("recipient"):
            self.db.execute("UPDATE events SET delivery='Sending…' WHERE id=?", (ident,))
            self.reload()
            self.request("send", account, ident, event=event, text=row["draft"])

    def request(self, action, account, ident=None, **params):
        if self.busy:
            return
        job = self.worker = QProcess(self)
        self.note("Sending…" if ident else "Working…")

        def finished(code, *_):
            if self.worker != job:
                return
            self.worker = None
            try:
                items = json.loads(bytes(job.readAllStandardOutput())) if code == 0 else None
            except ValueError:
                items = None
            job.deleteLater()
            self.complete(action, account, ident, items)

        job.finished.connect(finished)
        job.errorOccurred.connect(lambda err: finished(1) if err == QProcess.FailedToStart else None)
        job.start("/usr/bin/python3", [str(HERE / "communications.py")])
        job.write(json.dumps(dict(action=action, account=account, **params)).encode())
        job.closeWriteChannel()
        timer = QTimer(
            job,
            singleShot=True,
            interval=240000 if account.get("microsoft") and action == "connect" else 90000,
        )
        timer.timeout.connect(job.kill)
        timer.start()

    def complete(self, action, account, ident, items):
        key = account["key"]
        if ident:
            status = "Sent" if items is not None else "Check delivery before retrying"
            self.db.execute(
                "UPDATE events SET delivery=?,draft=CASE WHEN ? THEN '' ELSE draft END WHERE id=?",
                (status, items is not None, ident),
            )
        elif items is None:
            status = (
                "Check modem, SIM and messaging permissions."
                if key == "sms"
                else "Could not finish. Check the network, servers and unlocked keyring."
            )
        elif action == "remove":
            self.db.execute("DELETE FROM events WHERE source=?", (key,))
            self.db.execute("DELETE FROM accounts WHERE key=?", (key,))
            status = "Account and local mail removed."
        else:
            if action == "connect":
                self.db.execute(
                    "INSERT OR REPLACE INTO accounts VALUES (?,?)", (key, json.dumps(account))
                )
            for item in items:
                self.add(key, item)
            status = "Sync complete · " + str(len(items)) + " checked"
        self.note(status)
        self.reload()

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

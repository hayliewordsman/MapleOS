"""One private local channel to the active Thunderbird profile."""

import json
import os
import re
from pathlib import Path

from PySide6.QtCore import QObject, QLockFile, QTimer, Signal
from PySide6.QtNetwork import QLocalServer


class Bridge(QObject):
    arrived = Signal(str, str, str)
    completed = Signal(str, str, bool)
    changed = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.UserAccessOption)
        self.server.newConnection.connect(self.accept)
        self.peer = None
        self.keys = {}
        self.pending = set()
        self.timer = QTimer(self, interval=30000, singleShot=True)
        self.timer.timeout.connect(self.expire)
        self.lock = None

    def start(self):
        directory = os.environ.get("XDG_RUNTIME_DIR")
        if not directory:
            return
        root = Path(directory)
        if (
            not root.is_absolute()
            or not root.is_dir()
            or root.stat().st_uid != os.getuid()
            or root.stat().st_mode & 0o077
        ):
            return
        path = str(root / "maplos-hub.sock")
        self.lock = QLockFile(path + ".lock")
        if self.lock.tryLock(0):
            QLocalServer.removeServer(path)
            self.server.listen(path)

    def stop(self):
        if self.peer:
            self.peer.abort()
        self.server.close()
        if self.lock and self.lock.isLocked():
            self.lock.unlock()

    def accept(self):
        while self.server.hasPendingConnections():
            peer = self.server.nextPendingConnection()
            if self.peer:
                peer.abort()
                peer.deleteLater()
                continue
            self.peer = peer
            peer.setReadBufferSize(32768)
            peer.disconnected.connect(self.disconnect_peer)
            peer.readyRead.connect(self.read)
            peer.write(b'{"type":"ready"}\n')
            self.changed.emit()

    def disconnect_peer(self):
        self.peer.deleteLater()
        self.peer = None
        self.reset()

    def expire(self):
        self.timer.stop()
        while self.pending:
            uid, action = self.pending.pop()
            self.completed.emit(uid, action, False)

    def reset(self):
        self.keys.clear()
        self.expire()
        self.changed.emit()

    def read(self):
        peer = self.peer
        try:
            while peer.canReadLine():
                packet = json.loads(bytes(peer.readLine()))
                if not isinstance(packet, dict):
                    raise ValueError
                if packet.get("type") == "reset":
                    self.reset()
                    continue
                uid = packet["uid"]
                if not re.fullmatch("[a-f0-9]{64}", uid):
                    raise ValueError
                if packet["type"] == "mail":
                    author, subject = packet["author"], packet["subject"]
                    if not isinstance(author, str) or not isinstance(subject, str) or not author.strip():
                        raise ValueError
                    self.keys[uid] = True
                    if len(self.keys) > 100:
                        del self.keys[next(iter(self.keys))]
                    self.arrived.emit(
                        uid, " ".join(author.split())[:256], " ".join(subject.split())[:512]
                    )
                elif packet["type"] == "result":
                    pair = (uid, packet["action"])
                    if pair in self.pending:
                        self.pending.remove(pair)
                        self.completed.emit(*pair, packet["ok"] is True)
            if peer.bytesAvailable() > 16384:
                raise ValueError
        except (ValueError, TypeError, KeyError, RecursionError):
            peer.abort()

    def request(self, uid, action, text=""):
        if not self.peer or uid not in self.keys or self.pending or len(text) > 16000:
            return False
        data = json.dumps(dict(uid=uid, type=action, text=text)).encode() + b"\n"
        if self.peer.write(data) != len(data):
            return False
        self.pending.add((uid, action))
        self.timer.start()
        return True

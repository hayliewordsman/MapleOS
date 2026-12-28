"""Unprivileged, single-session greetd client. PAM owns authentication."""
import json
import os
from pathlib import Path
import struct
import sys

from PySide6.QtCore import QObject, Slot, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtNetwork import QLocalSocket
from PySide6.QtQml import QQmlApplicationEngine
from PySide6 import QtQuick  # Register the window type.


class Login(QObject):
    prompt = Signal(str, str)

    def __init__(self):
        super().__init__()
        self.buffer = bytearray()
        self.pending = None
        self.mode = "busy"
        self.sock = QLocalSocket(self)
        self.sock.readyRead.connect(self.read)
        self.sock.connected.connect(lambda: self.show("user", ""))
        self.sock.errorOccurred.connect(self.failed)

    def show(self, mode, label):
        self.mode = mode
        self.prompt.emit(mode, label)

    def failed(self, *_):
        self.show("offline", "Sign-in unavailable. Use Ctrl+Alt+F3 for a text console.")
        self.sock.abort()

    def send(self, kind, **fields):
        self.pending = kind
        data = json.dumps(dict(type=kind, **fields)).encode()
        if self.sock.write(struct.pack("=I", len(data)) + data) < 0:
            self.failed()

    @Slot(str)
    def submit(self, value):
        mode = self.mode
        if mode == "user" and value.strip():
            self.show("busy", "")
            self.send("create_session", username=value.strip())
        elif mode in ("secret", "visible"):
            self.show("busy", "")
            self.send("post_auth_message_response", response=value)

    @Slot()
    def cancel(self):
        if self.mode in ("secret", "visible"):
            self.show("busy", "")
            self.send("cancel_session")

    def read(self):
        self.buffer.extend(bytes(self.sock.readAll()))
        while len(self.buffer) >= 4:
            size, = struct.unpack_from("=I", self.buffer)
            if size > 65536:
                return self.failed()
            if len(self.buffer) < 4 + size:
                return
            try:
                reply = json.loads(self.buffer[4:4 + size])
                del self.buffer[:4 + size]
                self.handle(reply)
            except (ValueError, KeyError, TypeError):
                return self.failed()

    def handle(self, reply):
        kind = reply["type"]
        if self.pending == "cancel_session":
            if kind != "success":
                return self.failed()
            self.show("user", self.notice)
        elif kind == "error":
            self.notice = "Could not sign in. Try again."
            self.send("cancel_session")
        elif kind == "auth_message":
            mode = reply["auth_message_type"]
            label = reply["auth_message"].strip()
            if mode in ("secret", "visible"):
                self.show(mode, label or ("Password" if mode == "secret" else "Response"))
            elif mode in ("info", "error"):
                self.send("post_auth_message_response", response=None)
            else:
                self.failed()
        elif kind == "success" and self.pending == "start_session":
            QGuiApplication.quit()
        elif kind == "success" and self.pending in ("create_session", "post_auth_message_response"):
            self.send("start_session", cmd=["/usr/share/mapleos/start-session"], env=[])
        else:
            self.failed()

    notice = ""


if __name__ == "__main__":
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    login = Login()
    engine.setInitialProperties({"login": login})
    engine.load(str(Path(__file__).with_name("Greeter.qml")))
    if not engine.rootObjects():
        sys.exit(1)
    login.sock.connectToServer(os.environ["GREETD_SOCK"])
    sys.exit(app.exec())

"""Exercise the graphical greeter against a disposable greetd socket."""
import json
from pathlib import Path
import socket
import struct
import sys
import tempfile
from PySide6.QtCore import QObject, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from PySide6 import QtQuick

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "image/atomic"))
from greeter import Login

app = QGuiApplication([])
engine = QQmlApplicationEngine()
login = Login()
engine.setInitialProperties({"login": login})
engine.load(str(ROOT / "shell/Greeter.qml"))
window, = engine.rootObjects()
entry = window.findChild(QObject, "loginEntry")


def expect(kind, **fields):
    QTest.qWait(50)
    size, = struct.unpack("=I", peer.recv(4))
    assert json.loads(peer.recv(size, socket.MSG_WAITALL)) == dict(type=kind, **fields)


def reply(kind, **fields):
    raw = json.dumps(dict(type=kind, **fields)).encode()
    peer.sendall(struct.pack("=I", len(raw)))
    QTest.qWait(25)
    peer.sendall(raw)
    QTest.qWait(40)


def submit(text):
    assert entry.property("activeFocus")
    entry.setProperty("text", text)
    QTest.keyClick(window, Qt.Key_Return)
    assert entry.property("text") == ""


with tempfile.TemporaryDirectory() as folder, socket.socket(socket.AF_UNIX) as server:
    path = folder + "/sock"
    server.bind(path)
    server.listen()
    login.sock.connectToServer(path)
    peer, _ = server.accept()
    peer.settimeout(1)
    QTest.qWait(100)
    assert login.mode == "user"
    for attempt in range(3):
        submit("guest")
        expect("create_session", username="guest")
        reply("auth_message", auth_message_type="secret", auth_message="Password:")
        assert login.mode == "secret" and entry.property("activeFocus")
        if attempt == 0:
            login.cancel()
        else:
            submit("test")
            expect("post_auth_message_response", response="test")
            if attempt == 2:
                reply("success")
                expect("start_session", cmd=["/usr/share/mapleos/start-session"], env=[])
                break
            reply("error", error_type="auth_error", description="denied")
        expect("cancel_session")
        reply("success")
        assert login.mode == "user"
    peer.close()
print("PASS graphical username, password, cancel, rejection, retry and session handoff")

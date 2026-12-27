"""Private session bus and local fixtures only. Never use the host account."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QUrl
from PySide6.QtTest import QTest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
import json
import struct
import select
from services import Services


def wait(check):
    for _ in range(200):
        QTest.qWait(20)
        if check():
            return
    raise AssertionError("Timed out")


def notify():
    subprocess.run(
        [
            "gdbus",
            "call",
            "--session",
            "--dest",
            "org.freedesktop.Notifications",
            "--object-path",
            "/org/freedesktop/Notifications",
            "--method",
            "org.freedesktop.Notifications.Notify",
            "Mapl Files",
            "0",
            "",
            "Copy finished",
            "One item",
            "[]",
            "{'category': <'email.arrived'>}",
            "0",
        ],
        check=True,
    )


def test(root):
    services = Services()
    assert not services.events
    services.start("test")
    try:
        wait(lambda: services.connected)
        notify()
        wait(lambda: len(services.events) == 1)
        (item,) = services.events
        assert item["type"] == "Email" and not item["recipient"] and item["body"] == "Copy finished"
        services.eventAction(item["id"], "dismiss")
        wait(lambda: not services.events)
        print("PASS isolated D-Bus notification, category, no spoofed reply destination and dismissal")
        sender = subprocess.Popen(
            ["/usr/bin/python3", str(Path(__file__).with_name("notification_sender.py"))]
        )
        try:
            wait(lambda: len(services.events) == 1 and services.events[0]["body"] == "Replaced")
            assert services.events[0]["actionable"]
            services.eventAction(services.events[0]["id"], "open")
            wait(lambda: sender.poll() is not None and not services.events)
            assert sender.returncode == 0
        finally:
            if sender.poll() is None:
                sender.terminate()
                sender.wait(timeout=3)
        print("PASS D-Bus replacement and action routed back to original sender")
        original = root / "Hello.txt"
        original.write_text("hello")
        target = root / "copies"
        target.mkdir()

        def perform(action, path, folder):
            services.fileAction(
                action, QUrl.fromLocalFile(str(path)), QUrl.fromLocalFile(str(folder)), ""
            )
            wait(lambda: not services.fileBusy)

        perform("copy", original, target)
        copied = target / original.name
        assert copied.read_text() == "hello"
        original.write_text("two")
        perform("move", original, target)
        assert original.read_text() == "two" and copied.read_text() == "hello"
        perform("trash", copied, target)
        assert not copied.exists()
        copied.write_text("collision")
        perform("restore", copied, target)
        assert copied.read_text() == "collision"
        copied.rename(target / "other")
        perform("restore", copied, target)
        assert copied.read_text() == "hello"
        copied.unlink()
        perform("move", original, target)
        assert not original.exists() and copied.read_text() == "two"
        print("PASS asynchronous Files copy, collision refusal, trash, recovery and move")
        host = subprocess.Popen(
            [
                sys.executable,
                str(Path(__file__).resolve().parents[1] / "image/atomic/thunderbird/host.py"),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )

        def transmit(**payload):
            data = json.dumps(payload).encode()
            host.stdin.write(struct.pack("=I", len(data)) + data)
            host.stdin.flush()

        def receive():
            wait(lambda: bool(select.select([host.stdout], [], [], 0)[0]))
            (size,) = struct.unpack("=I", host.stdout.read(4))
            return json.loads(host.stdout.read(size))

        try:
            assert receive() == {"type": "ready"}
            uid = "4" * 64
            for _ in range(2):
                transmit(type="mail", uid=uid, author="Lee", subject="Trip", recipient="untrusted")
            wait(lambda: len(services.events) == 1)
            (item,) = services.events
            assert item["recipient"] == "Lee" and item["actionable"]
            ident = item["id"]
            services.eventAction(ident, "open")
            assert receive()["type"] == "open"
            transmit(type="result", uid=uid, action="open", ok=True)
            wait(lambda: services.events[0]["read"])
            services.saveDraft(ident, "Can we meet at noon?")
            services.send(ident)
            assert receive() == dict(type="reply", uid=uid, text="Can we meet at noon?")
            transmit(type="result", uid=uid, action="reply", ok=True)
            wait(lambda: services.events[0]["delivery"] == "Review in Thunderbird")
            assert services.draft(ident)
            transmit(type="reset")
            wait(lambda: not services.events[0]["recipient"])
        finally:
            host.stdin.close()
            host.wait(timeout=3)
        wait(lambda: not services.thunderbirdConnected)
        assert services.draft(ident)
        services.saveDraft(ident, "")
        services.eventAction(ident, "dismiss")
        assert not services.events
        print("PASS Thunderbird host framing, deduplication, open, draft review and disconnect")
    finally:
        services.stop()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        sys.exit(subprocess.call(["dbus-run-session", "--", sys.executable, __file__, "private"]))
    with tempfile.TemporaryDirectory() as directory:
        os.environ.update(
            XDG_RUNTIME_DIR=directory, HOME=directory, XDG_DATA_HOME=directory, XDG_CONFIG_HOME=directory
        )
        app = QCoreApplication([])
        test(Path(directory))

"""Private session bus and local fixtures only. Never use the host account."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QCoreApplication, QUrl
from PySide6.QtTest import QTest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
import communications as mail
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
        message = mail.parse(
            b"From: Remy <remy@example.invalid>\r\nSubject: Lunch\r\nMessage-ID: <a@example.invalid>\r\n\r\nAt noon?",
            "uid1",
        )
        account = {
            "address": "me@example.invalid",
            "key": "sample",
            "protocol": "IMAP",
            "oauth": False,
            "incoming": "in.example.invalid",
            "outgoing": "out.example.invalid",
        }
        services.complete("connect", account, None, [message])
        services.complete("sync", account, None, [message])
        services.contact("Remy", message["recipient"])
        (item,) = services.events
        assert item["title"] == "Remy"
        ident = item["id"]
        services.saveDraft(ident, "Meet at noon")
        services.eventAction(ident, "flagged")
        services.eventAction(ident, "dismiss")
        services.complete("send", account, ident, None)
        restored = Services()
        assert restored.events[0]["flagged"] and restored.draft(ident) == "Meet at noon"
        assert "Check delivery" in restored.events[0]["delivery"]
        with patch.object(mail.smtplib, "SMTP_SSL") as smtp:
            mail.send_mail(account, "dummy", message, restored.draft(ident))
            sent = smtp.return_value.__enter__.return_value.send_message.call_args.args[0]
            assert sent["To"] == "remy@example.invalid" and sent["In-Reply-To"] == "<a@example.invalid>"
            assert sent.get_content().strip() == "Meet at noon"
        restored.complete("send", account, ident, [])
        assert not restored.draft(ident)
        restored.eventAction(ident, "dismiss")
        restored.complete("sync", account, None, [message])
        assert not restored.events
        restored.complete("remove", account, None, [])
        assert not restored.accounts
        restored.appointment("Trip", "2027-05-16 13:45")
        assert restored.events[0]["type"] == "Calendar"
        print(
            "PASS contact resolution, mail deduplication, offline drafts, mock SMTP envelope, retry, removal and calendar"
        )
    finally:
        services.stop()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        sys.exit(subprocess.call(["dbus-run-session", "--", sys.executable, __file__, "private"]))
    with tempfile.TemporaryDirectory() as directory:
        os.environ.update(HOME=directory, XDG_DATA_HOME=directory, XDG_CONFIG_HOME=directory)
        app = QCoreApplication([])
        test(Path(directory))

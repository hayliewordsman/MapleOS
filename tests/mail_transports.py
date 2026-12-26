"""All transports are replaced before exercising request logic."""

import os
import ssl
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
import communications as mail

user = {
    "address": "me@example.invalid",
    "incoming": "in.example.invalid",
    "outgoing": "out.example.invalid",
    "oauth": False,
    "protocol": "IMAP",
    "key": "demo",
}
raw = b"From: Jane <jane@example.invalid>\r\nReply-To: team@example.invalid\r\nSubject: Ferry\r\n\r\nToday?"
with patch.object(mail.imaplib, "IMAP4_SSL") as imap, patch.object(mail, "secret") as secret:
    client = imap.return_value.__enter__.return_value
    client.select.return_value = ("OK", [])
    client.response.return_value = ("UIDVALIDITY", [b"408"])
    client.uid.side_effect = [("OK", [b"31"]), ("OK", [(b"31", raw)])]
    (event,) = mail.work({"action": "connect", "account": user, "password": "dummy"})
    assert event["uid"] == "408/31" and event["recipient"] == "team@example.invalid"
    client.select.assert_called_once_with("INBOX", readonly=True)
    client.uid.assert_called_with("fetch", b"31", "(BODY.PEEK[])")
    secret.assert_called_once_with("demo", "store", "dummy")
    context = imap.call_args.kwargs["ssl_context"]
    assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED
with patch.object(mail.poplib, "POP3_SSL") as pop:
    client = pop.return_value
    client.uidl.return_value = (b"+OK", [b"4 pop-uid"], 0)
    client.list.return_value = b"+OK 4 130"
    client.retr.return_value = (b"+OK", raw.split(b"\r\n"), 0)
    (event,) = mail.receive(dict(user, protocol="POP3"), "dummy")
    assert event["uid"] == "pop-uid" and event["body"] == "Ferry"
    client.dele.assert_not_called()
with (
    patch.dict(sys.modules, msal=MagicMock()),
    patch.dict(os.environ, MAPL_MICROSOFT_CLIENT_ID="demo"),
    patch.object(mail, "secret") as secret,
    patch.object(mail, "receive", return_value=[event]),
    patch.object(mail.smtplib, "SMTP") as smtp,
):
    account = dict(
        user, microsoft=True, oauth=True, incoming="outlook.office365.com", outgoing="smtp.office365.com"
    )
    client = sys.modules["msal"].PublicClientApplication.return_value
    client.get_accounts.return_value = [{"username": user["address"]}]
    client.acquire_token_interactive.return_value = {"access_token": "dummy"}
    client.acquire_token_silent.return_value = {"access_token": "fresh"}
    cache = sys.modules["msal"].SerializableTokenCache.return_value
    cache.serialize.return_value = "cache"
    assert mail.work({"action": "connect", "account": account}) == [event]
    secret.assert_called_once_with("demo", "store", "cache")
    secret.return_value = "cache"
    mail.work({"action": "send", "account": account, "event": event, "text": "Yes"})
    transport = smtp.return_value.__enter__.return_value
    assert [c[0] for c in transport.method_calls] == ["starttls", "ehlo", "auth", "send_message"]
    client.acquire_token_silent.assert_called_once()
    assert transport.auth.call_args.args[1]() == mail.bearer(account["address"], "fresh").decode()
with patch.object(mail.subprocess, "run") as tool:
    mail.secret("abc", "store", "private-value")
    assert (
        "private-value" not in str(tool.call_args.args)
        and tool.call_args.kwargs["input"] == "private-value"
    )
print(
    "PASS isolated IMAP, POP3 UIDL, Reply-To, keyring pipe, Microsoft sign-in, refresh and SMTP STARTTLS fixtures"
)


def modem_fixture():
    # No connection to the system bus. All methods, including Send, terminate here.
    api = "org.freedesktop.ModemManager1"
    objects = {
        "/modem": {
            api + ".Modem.Messaging": {"Messages": ["/incoming"]},
            api + ".Modem": {"DeviceIdentifier": "unit1", "Sim": "/sim"},
        }
    }
    calls = []
    sim = {"SimIdentifier": "fixture"}

    def call(name, path, interface, method, *args):
        assert name == api
        calls.append((path, method))
        response = {
            "GetManagedObjects": (objects,),
            "GetAll": (
                sim
                if path == "/sim"
                else {"State": 3, "Text": "Test", "Number": "+15550100", "Timestamp": "today"},
            ),
            "Create": ("/outgoing",),
            "Send": (),
        }
        result = MagicMock()
        result.unpack.return_value = response[method]
        return result

    fake = MagicMock()
    fake.Gio.bus_get_sync.return_value.call_sync.side_effect = call
    with patch.dict(sys.modules, {"gi": MagicMock(), "gi.repository": fake}):
        (event,) = mail.sms()
        assert event["recipient"] == "+15550100" and event["body"] == "Test"
        mail.sms(event, "OK")
        assert calls[-2:] == [("/modem", "Create"), ("/outgoing", "Send")]
        sim["SimIdentifier"] = "changed"
        try:
            mail.sms(event, "No")
        except ValueError:
            pass
        else:
            raise AssertionError("A changed SIM must block sending")
        assert calls.count(("/outgoing", "Send")) == 1
    print("PASS mock ModemManager incoming text, reply route and SIM change protection")


modem_fixture()

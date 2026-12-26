"""One bounded worker per user request. Secrets travel only over private pipes."""

import hashlib
import imaplib
import json
import os
import poplib
import re
import smtplib
import ssl
import subprocess
import sys
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import make_msgid, parseaddr


def secret(key, action="lookup", value=None):
    args = ["secret-tool", action]
    if action == "store":
        args.append("--label=maplOS Mail")
    result = subprocess.run(
        [*args, "application", "maplos-mail", "account", key],
        input=value,
        capture_output=True,
        text=True,
        check=True,
        timeout=45,
    )
    return result.stdout


def address(value):
    return (
        bool(re.fullmatch(r"[^\s<>@,;\x00-\x1f]+@[^\s<>@,;\x00-\x1f]+", value, re.ASCII))
        and value.isascii()
    )


def parse(raw, uid):
    message = BytesParser(policy=policy.default).parsebytes(raw)
    _, sender = parseaddr(str(message.get("From", "")))
    if not address(sender):
        return None
    _, recipient = parseaddr(str(message.get("Reply-To", sender)))
    if not address(recipient):
        recipient = ""
    part = message.get_body(preferencelist=("plain",))
    try:
        content = part.get_content()[:12000] if part else "No plain text available."
    except (LookupError, UnicodeError):
        content = "Unsupported text encoding."
    return {
        "category": "Email",
        "uid": uid,
        "title": sender,
        "recipient": recipient,
        "body": " ".join(str(message.get("Subject", "(No subject)")).split())[:300],
        "detail": content,
        "reference": str(message.get("Message-ID", ""))[:512],
    }


def receive(account, password):
    context = ssl.create_default_context()
    user = account["address"]
    result = []
    if account["protocol"] == "POP3":
        client = poplib.POP3_SSL(account["incoming"], context=context, timeout=12)
        try:
            client.user(user)
            client.pass_(password)
            for line in client.uidl()[1][-30:]:
                index, uid = line.split()
                if int(client.list(int(index)).split()[2]) <= 1024 * 1024:
                    raw = b"\r\n".join(client.retr(int(index))[1])
                    result.append(parse(raw, uid.decode("ascii")))
        finally:
            client.close()
    else:
        with imaplib.IMAP4_SSL(account["incoming"], ssl_context=context, timeout=12) as client:
            if account["oauth"]:
                client.authenticate(
                    "XOAUTH2", lambda challenge: b"" if challenge else bearer(user, password)
                )
            else:
                client.login(user, password)
            if client.select("INBOX", readonly=True)[0] != "OK":
                raise ValueError
            validity = client.response("UIDVALIDITY")[1][0].decode("ascii")
            status, rows = client.uid("search", None, "SMALLER", "1048577")
            if status != "OK":
                raise ValueError
            for uid in rows[0].split()[-30:]:
                status, data = client.uid("fetch", uid, "(BODY.PEEK[])")
                if status == "OK" and isinstance(data[0], tuple):
                    result.append(parse(data[0][1], validity + "/" + uid.decode("ascii")))
    return [item for item in result if item]


def bearer(user, token):
    return f"user={user}\x01auth=Bearer {token}\x01\x01".encode()


def microsoft(account, interactive):
    """Let MSAL handle the browser, PKCE, tenant policies and token refresh."""
    import msal

    if account["incoming"] != "outlook.office365.com" or account["outgoing"] != "smtp.office365.com":
        raise ValueError
    scopes = ["https://outlook.office.com/IMAP.AccessAsUser.All", "https://outlook.office.com/SMTP.Send"]
    cache = msal.SerializableTokenCache()
    if not interactive:
        cache.deserialize(secret(account["key"]))
    client = msal.PublicClientApplication(
        os.environ["MAPL_MICROSOFT_CLIENT_ID"],
        authority="https://login.microsoftonline.com/common",
        token_cache=cache,
    )
    if interactive:
        result = client.acquire_token_interactive(
            scopes=scopes, login_hint=account["address"], timeout=140
        )
    else:
        (match,) = client.get_accounts(username=account["address"])
        result = client.acquire_token_silent(scopes, account=match)
    if (
        not result
        or not result.get("access_token")
        or not client.get_accounts(username=account["address"])
    ):
        raise ValueError
    return result["access_token"], cache.serialize() if cache.has_state_changed else None


def send_mail(account, password, event, text):
    if not address(event["recipient"]):
        raise ValueError
    message = EmailMessage()
    message["From"] = account["address"]
    message["To"] = event["recipient"]
    message["Subject"] = re.sub("^(?:re: *)*", "Re: ", event["body"], count=1, flags=re.IGNORECASE)
    message["Message-ID"] = make_msgid()
    if re.fullmatch(r"<[^<>\s]+@[^<>\s]+>", event["reference"]):
        message["In-Reply-To"] = event["reference"]
        message["References"] = event["reference"]
    message.set_content(text)
    context = ssl.create_default_context()
    starttls = account.get("microsoft")
    connection = (
        smtplib.SMTP(account["outgoing"], 587, timeout=15)
        if starttls
        else smtplib.SMTP_SSL(account["outgoing"], 465, context=context, timeout=15)
    )
    with connection as client:
        if starttls:
            client.starttls(context=context)
        if account["oauth"]:
            client.ehlo()
            client.auth(
                "XOAUTH2",
                lambda challenge=None: (
                    "" if challenge else bearer(account["address"], password).decode()
                ),
            )
        else:
            client.login(account["address"], password)
        client.send_message(message)


def sms(event=None, text=None):
    from gi.repository import Gio, GLib

    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
    name = "org.freedesktop.ModemManager1"
    interface = name + ".Modem.Messaging"

    def call(path, iface, method, params=None):
        return bus.call_sync(
            name, path, iface, method, params, None, Gio.DBusCallFlags.NONE, 30000, None
        ).unpack()

    (objects,) = call(
        "/org/freedesktop/ModemManager1", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects"
    )
    (modem,) = [path for path, obj in objects.items() if interface in obj]
    device = objects[modem][name + ".Modem"]["DeviceIdentifier"]
    sim = objects[modem][name + ".Modem"]["Sim"]
    (sim_info,) = call(
        sim, "org.freedesktop.DBus.Properties", "GetAll", GLib.Variant("(s)", (name + ".Sim",))
    )
    if not device or not sim_info["SimIdentifier"]:
        raise ValueError
    identity = hashlib.sha256((device + "/" + sim_info["SimIdentifier"]).encode()).hexdigest()
    if event is not None:
        if event["reference"] != identity or not re.fullmatch(r"\+?\d{3,15}", event["recipient"]):
            raise ValueError
        (path,) = call(
            modem,
            interface,
            "Create",
            GLib.Variant(
                "(a{sv})",
                ({"number": GLib.Variant("s", event["recipient"]), "text": GLib.Variant("s", text)},),
            ),
        )
        call(path, name + ".Sms", "Send")
        return []
    result = []
    for path in objects[modem][interface]["Messages"][-100:]:
        (props,) = call(
            path, "org.freedesktop.DBus.Properties", "GetAll", GLib.Variant("(s)", (name + ".Sms",))
        )
        if props["State"] != 3 or not props["Text"]:
            continue
        number = props["Number"]
        result.append(
            {
                "uid": hashlib.sha256(
                    json.dumps([identity, number, props["Timestamp"], props["Text"]]).encode()
                ).hexdigest(),
                "category": "Texts",
                "title": number,
                "recipient": number if re.fullmatch(r"\+?\d{3,15}", number) else "",
                "body": props["Text"],
                "reference": identity,
            }
        )
    return result


def work(data):
    action, account = data["action"], data["account"]
    if account["key"] == "sms":
        return sms(data.get("event"), data.get("text"))
    key = account["key"]
    if action == "remove":
        secret(key, "clear")
        return []
    cache = None
    if account.get("microsoft"):
        password, cache = microsoft(account, action == "connect")
        if cache and action != "connect":
            secret(key, "store", cache)
    else:
        password = data.get("password") or secret(key)
    if not password:
        raise ValueError
    if action == "send":
        send_mail(account, password, data["event"], data["text"])
        return []
    items = receive(account, password)
    if action == "connect":
        if account.get("microsoft") and not cache:
            raise ValueError
        secret(key, "store", cache or password)
    return items


if __name__ == "__main__":
    try:
        print(json.dumps(work(json.load(sys.stdin))))
    except Exception:  # noqa: BLE001 - worker boundary, redact all provider exceptions.
        # Remote error strings can include credentials or message contents.
        sys.exit(1)

"""Isolated ModemManager text message worker."""

import hashlib
import json
import re
import sys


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


if __name__ == "__main__":
    try:
        print(json.dumps(sms(**json.load(sys.stdin))))
    except Exception:
        sys.exit(1)

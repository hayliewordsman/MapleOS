"""Bridge the freedesktop notification protocol to the private shell process."""

import json
import os
import sys

from gi.repository import Gio, GLib

NAME = "org.freedesktop.Notifications"
PATH = "/org/freedesktop/Notifications"
INFO = Gio.DBusNodeInfo.new_for_xml(f"""
<node><interface name="{NAME}">
 <method name="GetCapabilities"><arg type="as" direction="out"/></method>
 <method name="GetServerInformation"><arg type="s" direction="out"/><arg type="s" direction="out"/>
 <arg type="s" direction="out"/><arg type="s" direction="out"/></method>
 <method name="Notify"><arg type="s"/><arg type="u"/><arg type="s"/><arg type="s"/>
 <arg type="s"/><arg type="as"/><arg type="a{{sv}}"/><arg type="i"/><arg type="u" direction="out"/></method>
 <method name="CloseNotification"><arg type="u"/></method>
 <signal name="NotificationClosed"><arg type="u"/><arg type="u"/></signal>
 <signal name="ActionInvoked"><arg type="u"/><arg type="s"/></signal>
</interface></node>""")
active = {}
counter = 0


def report(**data):
    print(json.dumps(data), flush=True)


def close(ident, reason):
    entry = active.pop(ident, None)
    if entry:
        if entry["timer"] and reason != 1:
            GLib.source_remove(entry["timer"])
        bus.emit_signal(
            entry["owner"], PATH, NAME, "NotificationClosed", GLib.Variant("(uu)", (ident, reason))
        )
        report(close=ident)
    return False


def method(connection, sender, path, interface, name, args, invocation):
    global counter
    if name == "GetCapabilities":
        result = GLib.Variant("(as)", (["actions", "body"],))
    elif name == "GetServerInformation":
        result = GLib.Variant("(ssss)", ("Hub", "mapl technologies", sys.argv[1], "1.2"))
    elif name == "CloseNotification":
        (ident,) = args.unpack()
        if active.get(ident, {}).get("owner") == sender:
            close(ident, 3)
        result = None
    else:
        app, ident, _icon, summary, body, actions, hints, timeout = args.unpack()
        if active.get(ident, {}).get("owner") != sender:
            counter += 1
            ident = counter
        elif active[ident]["timer"]:
            GLib.source_remove(active[ident]["timer"])
        keys = actions[: len(actions) // 2 * 2 : 2]
        action = "default" if "default" in keys else ""
        timer = GLib.timeout_add(timeout, close, ident, 1) if timeout > 0 else 0
        active[ident] = {"owner": sender, "timer": timer, "action": action}
        kind = str(hints.get("category", "")).split(".")[0]
        category = {"email": "Email", "im": "Texts", "call": "Calls", "calendar": "Calendar"}.get(
            kind, "Apps"
        )
        report(
            ident=ident,
            title=(app or "App")[:100],
            body=(summary or body)[:512],
            detail=body[:4096],
            category=category,
            actionable=bool(action),
        )
        result = GLib.Variant("(u)", (ident,))
    invocation.return_value(result)


pending = bytearray()


def command(stream, condition):
    chunk = os.read(stream.fileno(), 4096)
    if not chunk:
        loop.quit()
        return False
    pending.extend(chunk)
    while b"\n" in pending:
        line, _, rest = pending.partition(b"\n")
        pending[:] = rest
        dispatch(*json.loads(line))
    return True


def dispatch(verb, ident):
    entry = active.get(ident)
    if entry and verb == "open" and entry["action"]:
        bus.emit_signal(
            entry["owner"], PATH, NAME, "ActionInvoked", GLib.Variant("(us)", (ident, entry["action"]))
        )
    if verb in ("open", "dismiss"):
        close(ident, 2)


if __name__ == "__main__":
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    bus.register_object(PATH, INFO.interfaces[0], method)
    loop = GLib.MainLoop()
    Gio.bus_own_name_on_connection(
        bus,
        NAME,
        Gio.BusNameOwnerFlags.DO_NOT_QUEUE,
        lambda *_: report(ready=True),
        lambda *_: loop.quit(),
    )
    GLib.io_add_watch(sys.stdin, GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP, command)
    loop.run()

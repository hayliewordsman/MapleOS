"""A real sender on the test's private bus. Only the default action is expected."""

from gi.repository import Gio, GLib

bus = Gio.bus_get_sync(Gio.BusType.SESSION)
name = "org.freedesktop.Notifications"
path = "/org/freedesktop/Notifications"
loop = GLib.MainLoop()
received = []


def signal(connection, sender, object_path, interface_name, signal_name, parameters):
    received.append((signal_name, parameters.unpack()))
    if signal_name == "NotificationClosed":
        loop.quit()


def post(replaces, text):
    return bus.call_sync(
        name,
        path,
        name,
        "Notify",
        GLib.Variant("(susssasa{sv}i)", ("Events", replaces, "", text, "", ["default", "Open"], {}, 0)),
        None,
        Gio.DBusCallFlags.NONE,
        3500,
        None,
    ).unpack()[0]


bus.signal_subscribe(None, name, None, path, None, Gio.DBusSignalFlags.NONE, signal)
first = post(0, "Initial")
assert post(first, "Replaced") == first
GLib.timeout_add(5000, loop.quit)
loop.run()
assert received == [("ActionInvoked", (first, "default")), ("NotificationClosed", (first, 2))], received

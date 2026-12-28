"""Standalone GTK/VTE terminal. Each launch creates an independent PTY."""

import os
import pwd

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Vte", "2.91")
from gi.repository import Gdk, GLib, Gtk, Vte


def colour(value):
    rgba = Gdk.RGBA()
    rgba.parse(value)
    return rgba


def main():
    GLib.set_prgname("org.maplos.Terminal")
    GLib.set_application_name("Terminal")
    window = Gtk.Window(title="Terminal")
    window.set_default_size(730, 455)
    # A text control also works on minimal systems where the icon loader
    # cannot start. GTK otherwise aborts while drawing its stock close icon.
    header = Gtk.HeaderBar(title="Terminal", show_close_button=False)
    close = Gtk.Button(label="×")
    close.set_tooltip_text("Close Terminal")
    close.get_accessible().set_name("Close Terminal")
    close.connect("clicked", lambda *_: window.close())
    header.pack_end(close)
    window.set_titlebar(header)
    style = Gtk.CssProvider()
    style.load_from_data(b"""
        headerbar, headerbar button { background: #302826; color: #f7ede4; border: none;
            font-family: 'DM Sans', sans-serif; box-shadow: none; text-shadow: none; }
        headerbar button:hover { background: #513931; }
        vte-terminal { padding: 12px; }
    """)
    Gtk.StyleContext.add_provider_for_screen(window.get_screen(), style, 600)
    terminal = Vte.Terminal()
    terminal.set_colors(colour("#f7ede4"), colour("#191617"), [])
    terminal.set_color_cursor(colour("#dfa183"))
    terminal.set_scrollback_lines(10000)
    window.add(terminal)
    actions = {
        "Copy": lambda: terminal.copy_clipboard_format(Vte.Format.TEXT),
        "Paste": terminal.paste_clipboard,
    }
    for name, callback in actions.items():
        button = Gtk.Button(label=name)
        button.connect("clicked", lambda _, f=callback: f())
        header.pack_start(button)

    def key(_, event):
        mask = Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK
        if event.state & mask == mask and event.keyval in (Gdk.KEY_C, Gdk.KEY_V):
            actions["Copy" if event.keyval == Gdk.KEY_C else "Paste"]()
            return True
        return False

    def started(term, pid, error, *args):
        if error:
            header.set_subtitle("Could not start your shell")

    terminal.connect("key-press-event", key)
    terminal.connect("child-exited", lambda *_: window.destroy())
    window.connect("destroy", Gtk.main_quit)
    window.show_all()
    terminal.grab_focus()
    shell = pwd.getpwuid(os.getuid()).pw_shell or "/bin/sh"
    terminal.spawn_async(
        Vte.PtyFlags.DEFAULT,
        os.path.expanduser("~"),
        [shell],
        None,
        GLib.SpawnFlags.DEFAULT,
        None,
        None,
        -1,
        None,
        started,
        None,
    )
    Gtk.main()


if __name__ == "__main__":
    main()

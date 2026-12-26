"""Independent GTK 3 form for the isolated touch tests. Uses synthetic data only."""
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

GLib.set_prgname("org.mapl.TestForm")
app = Gtk.Window(title="Field test")
app.set_decorated(False)
app.set_default_size(390, 844)
app.connect("destroy", Gtk.main_quit)
css = Gtk.CssProvider()
css.load_from_data(b"""
window { background: #211d1e; color: #f5eae0; font: 16px 'DM Sans', sans-serif; }
#title { font-size: 26px; font-weight: 600; }
#caption { color: #e49b82; font-size: 14px; }
entry { background: #302829; border: 1px solid #574644; color: #fffaf4;
        font-size: 16px; border-radius: 12px; padding: 0 14px; box-shadow:none; }
entry:focus {border-color:#e49b82;}
button { background: #674239; border:0; color:#fffaf4; border-radius:12px; box-shadow:none; }
""")
Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 800)
layout = Gtk.Fixed()
app.add(layout)
for y, name, text in [(40, "caption", "GTK 3   /   WAYLAND TEST"), (69, "title", "Account details")]:
    label = Gtk.Label(label=text)
    label.set_name(name)
    layout.put(label, 24, y)

done = Gtk.Button(label="Done")
done.set_size_request(342, 48)
layout.put(done, 24, 485)
done.connect("clicked", lambda *_: done.grab_focus())
fields = []
for i, (placeholder, purpose) in enumerate([
    ("Full name", Gtk.InputPurpose.NAME),
    ("Email address", Gtk.InputPurpose.EMAIL),
    ("Phone number", Gtk.InputPurpose.PHONE),
    ("Password", Gtk.InputPurpose.PASSWORD),
    ("PIN", Gtk.InputPurpose.PIN),
    ("Message", Gtk.InputPurpose.FREE_FORM),
]):
    entry = Gtk.Entry()
    entry.set_placeholder_text(placeholder)
    entry.set_input_purpose(purpose)
    if i in (3, 4):
        entry.set_visibility(False)
    elif i in (0, 5):
        entry.set_input_hints(Gtk.InputHints.SPELLCHECK | Gtk.InputHints.UPPERCASE_SENTENCES)
    entry.set_size_request(342, 48)
    layout.put(entry, 24, 121 + 60*i)
    fields.append(entry)


def verify(*_):
    # Only report success, never echo entered data to process or window metadata.
    if fields[5].get_text() == "Hello. Wé":
        app.set_title("Prose OK")
    elif fields[1].get_text() == "q@w.ca" and fields[2].get_text() == "+15":
        app.set_title("Phone and email OK")


for field in fields:
    field.connect("changed", verify)
app.show_all()
done.grab_focus()
Gtk.main()

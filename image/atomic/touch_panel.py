"""Non-focusing Wayland layer surfaces for the maplOS touch session."""
import json
import subprocess
import sys

from typing_policy import Predictions

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell as Layer

LETTERS = ("qwertyuiop", "asdfghjkl", "zxcvbnm")
ACCENTS = ("éèêëàâçîïô", "ùûüÿœæ«»’", ".,?!'-:")
NUMBERS = ("1234567890", "-/:;()$&@", ",?!'#+%")
SYMBOLS = ("[]{}#%^*+=", "_\\|~<>€£¥", ",?!'\u0022@•")
EMOJI = (("😀😅😂😊😍🥰😎🥳🤔😴", "😭😱😡🙃😉🤗😇😬😢", "👍👎👏🙏👋💪🍁"),
         ("🌞🌙⭐🌈🌧🌲🌻🌊🍂🌱", "🍎🍕🍰🍺🎉🎶🚲🚀🏠", "💛💚💙💜🔥✅💯"))
# Eight columns and three rows keep the editor visible on a 358 × 360 screen.
SYMBOL_PAGES = (
    "@#$%&*+=!?.,:;…•()[]{}<>",
    "£€¥¢₹₩₽₿±×÷≈≠≤≥∞°©®™§¶†‡",
    "‘’“”«»\\|/—–_-~^`←↑→↓✓✕★♥",
)
EMOJI_PAGES = (
    "😀😅😂😊😍🥰😎🥳🤔😴😭😱😡🙃😉🤗😇😬😢👍👎👏🙏👋",
    "🍁🍂🌲🌻🌊🌈☀🌙🍎🍕🍰🍺🎉🎶🚲🚀💛💚💙💜🔥✅💯💪",
)
NAMED = {"⌫": "BackSpace", "↵": "Return"}


def send(action):
    print(action, flush=True)


def external_key(key):
    # Keep printable characters out of process arguments and shell history.
    args = ["-k", NAMED[key]] if key in NAMED else ["-"]
    try:
        subprocess.run(["wtype", "-s", "65", *args, "-s", "25"], input=None if key in NAMED else key.encode("utf-8"),
                       check=True, timeout=1)
    except (OSError, subprocess.SubprocessError):
        send("unavailable")


def layer(monitor, edge, name):
    win = Gtk.Window()
    Layer.init_for_window(win)
    Layer.set_namespace(win, "mapl-" + name)
    Layer.set_monitor(win, monitor)
    Layer.set_layer(win, Layer.Layer.OVERLAY)
    Layer.set_keyboard_mode(win, Layer.KeyboardMode.NONE)
    for anchor in (Layer.Edge.LEFT, Layer.Edge.RIGHT, edge):
        Layer.set_anchor(win, anchor, True)
    win.set_accept_focus(False)
    win.set_decorated(False)
    win.set_name(name)
    win.set_visual(win.get_screen().get_rgba_visual())
    return win


def install_theme(light, small, tablet):
    bg, key, ink, auxiliary, accent, pressed = (
        ("#f0e5db", "#fffaf4", "#30201c", "#eadace", "#973f29", "#f3d6c8")
        if light else ("#211d1e", "#403536", "#f5eae0", "#302829", "#e49b82", "#674239"))
    css = Gtk.CssProvider()
    css.load_from_data(f"""
        window {{background:{bg}; color:{ink};}}
        window#edge {{background:rgba(0,0,0,0.01);}}
        button {{font: 500 {16 if small else 22 if tablet else 19}px 'DM Sans', sans-serif;
          background:{key}; color:{ink}; border:0; padding:0; min-width:0; min-height:0;
          border-radius:{6 if small else 10}px; box-shadow:none; text-shadow:none;}}
        button.alt {{background:{auxiliary}; color:{ink}; font-size:{14 if small else 17}px;}}
        button.primary {{background:{accent}; color:{bg};}}
        button:active {{background:{pressed}; color:{ink};}}
        #sym button {{font-size:19px;}}
        #sym button.tab {{font-size:14px; background:transparent;}}
        #sym button.current {{color:{accent}; background:{auxiliary};}}
        #sym label.page {{font-size:13px;color:{ink};}}
        #strip button {{background:transparent;color:{ink};font-size:{13 if small else 15}px;}}
        #strip button:active {{background:{pressed};}}
        #strip button.lang {{background:{auxiliary};color:{accent};font-size:14px;}}
        #strip label.note {{color:{accent};font-size:14px;}}
        #tip {{font-size:13px;}}
        #progress {{background:{accent};border-radius:2px;}}
        #handle {{background:{ink};border-radius:3px;}}
        #bar button {{background:transparent;color:{ink};font-size:17px;}}
    """.encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 800)
    return css


class Panel:
    def __init__(self):
        self.windows = []
        self.shift = self.caps = False
        self.page = LETTERS
        self.repeat = self.provider = None
        self.state = None
        self.gestures = []
        self.language = "EN"
        self.predictions = None

    def clear(self):
        self.stop_repeat()
        self.predictions = None
        self.strip = None
        for window in self.windows:
            window.destroy()
        self.windows.clear()
        self.gestures.clear()
        if self.provider:
            Gtk.StyleContext.remove_provider_for_screen(Gdk.Screen.get_default(), self.provider)
            self.provider = None

    def apply(self, state):
        if state == self.state:
            return
        self.clear()
        self.state = state
        if not state.get("keyboard") and not state.get("edges"):
            return
        display = Gdk.Display.get_default()
        monitor = display.get_monitor_at_point(state["x"] + 1, state["y"] + 1)
        if monitor is None:
            return
        area = monitor.get_geometry()
        self.small = area.height < 500
        self.tablet = state["tablet"]
        self.provider = install_theme(state["light"], self.small, self.tablet)
        if state["edges"]:
            self.edges(monitor)
        if state["keyboard"]:
            if state["symbolsOnly"]:
                self.symbols(monitor, area.width)
                return
            self.caps = state["upper"]
            self.automatic = state["initial"] and state["capitalize"]
            self.shift = self.caps or self.automatic
            self.predictions = Predictions(self.language, state)
            self.page = LETTERS
            self.keyboard(monitor, area.width, area.height)

    def gesture(self, widget, top=False):
        drag = Gtk.GestureDrag.new(widget)
        self.gestures.append(drag)

        def release(_, dx, dy):
            if top:
                if dy > 42 and dy > abs(dx):
                    send("controls")
            elif dy < -38:
                send("hub" if dx > 70 else "overview")
            elif abs(dx) < 12 and abs(dy) < 12:
                send("overview")
        drag.connect("drag-end", release)

    def edges(self, monitor):
        top = layer(monitor, Layer.Edge.TOP, "edge")
        Layer.set_exclusive_zone(top, -1)
        top.set_size_request(-1, 12)
        self.gesture(top, True)
        top.show_all()
        self.windows.append(top)
        if self.state["keyboard"]:
            return
        bottom = layer(monitor, Layer.Edge.BOTTOM, "bar")
        bottom.set_size_request(-1, 36)
        row = Gtk.Box()
        bottom.add(row)
        for label, action, title in (("‹", "back", "Back"), ("", "overview", "Overview"),
                                     ("⌨", "show", "Show keyboard")):
            if action == "show" and self.state["symbolsOnly"]:
                # Balance the Back button without exposing a keyboard launcher.
                gap = Gtk.Box()
                gap.set_size_request(56, -1)
                row.pack_start(gap, False, False, 0)
            elif action == "overview":
                pad = Gtk.EventBox()
                handle = Gtk.Box()
                handle.set_name("handle")
                handle.set_size_request(100, 5)
                handle.set_halign(Gtk.Align.CENTER)
                handle.set_valign(Gtk.Align.CENTER)
                pad.add(handle)
                self.gesture(pad)
                row.pack_start(pad, True, True, 0)
            else:
                btn = Gtk.Button(label=label)
                btn.get_accessible().set_name(title)
                btn.set_size_request(56, -1)
                btn.connect("clicked", lambda _, a=action: send(a))
                row.pack_start(btn, False, True, 0)
        bottom.show_all()
        self.windows.append(bottom)

    def symbols(self, monitor, width):
        win = layer(monitor, Layer.Edge.BOTTOM, "sym")
        self.windows.append(win)
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        panel.set_halign(Gtk.Align.CENTER)
        panel.set_border_width(5)
        win.add(panel)

        def render(emoji=False, page=0):
            for child in panel.get_children():
                child.destroy()
            pages = EMOJI_PAGES if emoji else SYMBOL_PAGES
            page %= len(pages)
            tabs = Gtk.Box(spacing=3)
            panel.pack_start(tabs, False, False, 0)

            def tab(title, name, selected, callback, expand=False):
                button = Gtk.Button(label=title)
                button.get_accessible().set_name(name)
                button.set_size_request(35, 34)
                button.get_style_context().add_class("tab")
                if selected:
                    button.get_style_context().add_class("current")
                button.connect("clicked", lambda _: callback())
                tabs.pack_start(button, expand, True, 0)

            tab("Symbols", "Symbols", not emoji, lambda: render(), True)
            tab("Emoji", "Emoji", emoji, lambda: render(True), True)
            tab("‹", "Previous page", False, lambda: render(emoji, page - 1))
            count = Gtk.Label(label=f"{page + 1} / {len(pages)}")
            count.get_style_context().add_class("page")
            tabs.pack_start(count, False, False, 0)
            tab("›", "Next page", False, lambda: render(emoji, page + 1))
            tab("⌄", "Hide symbols", False, lambda: send("hide"))
            grid = Gtk.Grid(column_spacing=4, row_spacing=4, column_homogeneous=True)
            panel.pack_start(grid, False, False, 0)
            for index, character in enumerate(pages[page]):
                key = Gtk.Button(label=character)
                key.set_size_request((min(width, 520) - 38) // 8, 35)
                key.connect("clicked", lambda _, value=character: self.type_key(value))
                grid.attach(key, index % 8, index // 8, 1, 1)
            panel.show_all()

        render()
        Layer.auto_exclusive_zone_enable(win)
        win.show_all()

    def keyboard(self, monitor, width, height):
        win = layer(monitor, Layer.Edge.BOTTOM, "keyboard")
        self.windows.append(win)
        self.gap = 3 if self.small else 4 if width < 550 else 7
        self.key_height = min(60 if self.tablet else 52, max(30, int(height * .43 / 4) - self.gap))
        self.keypad = self.state["mode"] in ("digits", "number", "tel")
        self.strip_height = 29 if self.small else 44 if self.tablet else 38
        if self.small and not self.keypad:
            self.key_height = max(26, self.key_height - 7)
        self.span = min(width, 600 if self.keypad else 950) - self.gap * 2
        self.rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=self.gap)
        self.rows.set_halign(Gtk.Align.CENTER)
        win.add(self.rows)
        self.rows.set_border_width(self.gap)
        self.build()
        Layer.auto_exclusive_zone_enable(win)
        win.show_all()

    def change_language(self, *_):
        self.language = "FR" if self.language == "EN" else "EN"
        self.predictions = Predictions(self.language, self.state)
        self.page = LETTERS
        self.build()

    def update_strip(self):
        if self.keypad:
            return
        for child in self.strip.get_children():
            child.destroy()
        switch = Gtk.Button(label=self.language)
        switch.get_style_context().add_class("lang")
        switch.get_accessible().set_name("Switch to French" if self.language == "EN" else "Passer en anglais")
        switch.set_size_request(48, self.strip_height)
        switch.connect("clicked", self.change_language)
        self.strip.pack_start(switch, False, False, 0)
        if self.language == "FR":
            accents = Gtk.Button(label="ABC" if self.page is ACCENTS else "é")
            accents.set_size_request(44, self.strip_height)
            accents.get_style_context().add_class("lang")
            accents.connect("clicked", self.press, "ABC" if self.page is ACCENTS else "accents")
            self.strip.pack_start(accents, False, False, 0)
        choices = Gtk.Box(homogeneous=True)
        self.strip.pack_start(choices, True, True, 0)
        mode = self.state["mode"]
        words = self.predictions.candidates()
        if self.state["private"]:
            label = Gtk.Label(label="Privé" if self.language == "FR" else "Private")
            label.get_style_context().add_class("note")
            choices.add(label)
        elif mode in ("email", "url"):
            for key in (["@", ".com", ".ca", "_"] if mode == "email" else ["/", ":", ".com", ".ca"]):
                btn = Gtk.Button(label=key)
                btn.connect("clicked", self.press, key)
                choices.add(btn)
        elif words:
            for word in words:
                btn = Gtk.Button(label=word)
                btn.connect("clicked", self.complete, word)
                choices.add(btn)
        else:
            for key in [",", "?", "!", "’"]:
                btn = Gtk.Button(label=key)
                btn.connect("clicked", self.press, key)
                choices.add(btn)
        self.strip.show_all()

    def complete(self, _, word):
        self.press(None, word[len(self.predictions.prefix):] + " ")

    def build(self):
        for child in self.rows.get_children():
            child.destroy()
        if self.keypad:
            extra = {"tel": ("+", "*", "#"), "number": ("-", ",", "."),
                     "digits": ("", "", "")}[self.state["mode"]]
            for row in (["1", "2", "3", "⌫"], ["4", "5", "6", extra[0]],
                        ["7", "8", "9", "↵"], [extra[1], "0", extra[2], "⌄"]):
                self.line(row, [11.25 / 4] * 4)
            self.rows.show_all()
            return
        self.strip = Gtk.Box(spacing=self.gap)
        self.strip.set_name("strip")
        self.rows.pack_start(self.strip, False, True, 0)
        self.update_strip()
        emoji = self.page in EMOJI
        if self.page in (LETTERS, ACCENTS):
            side = "⇪" if self.caps else "⇧"
        elif emoji:
            side = "›" if self.page == EMOJI[0] else "‹"
        else:
            side = "#+=" if self.page is NUMBERS else "?123"
        first, second, third = self.page
        if self.shift:
            first, second, third = first.upper(), second.upper(), third.upper()
        self.line([*first, "⌫"], [1] * 10 + [1.25])
        self.line([*second, "↵"], [1] * 9 + [1.75], offset=.5)
        self.line([side, *third, side], [2.125] + [1] * 7 + [2.125])
        toggle = "ABC" if self.page in (NUMBERS, SYMBOLS) else "?123"
        self.line([toggle, "ABC" if emoji else "☺", "space", ".", "⌄"],
                  [1.65, 1.45, 5.1, 1.4, 1.65])
        self.rows.show_all()

    def line(self, keys, widths, offset=0):
        row = Gtk.Box(spacing=self.gap)
        self.rows.pack_start(row, True, True, 0)
        unit = (self.span + self.gap) / 11.25
        row.set_margin_start(round(offset * unit))
        total = offset
        for key, weight in zip(keys, widths):
            btn = Gtk.Button(label=key)
            width = round((total + weight)*unit) - round(total*unit) - self.gap
            btn.set_size_request(width, self.key_height)
            total += weight
            name = {"?123": "Numbers and symbols", "#+=": "More symbols",
                    "⌄": "Hold to hide keyboard", "☺": "Emoji", "⇧": "Shift", "⇪": "Caps lock",
                    "›": "More emoji", "‹": "Previous emoji"}.get(key, NAMED.get(key, key))
            btn.get_accessible().set_name(name)
            if key == "↵" or key in ("⇧", "⇪") and self.shift:
                btn.get_style_context().add_class("primary")
            elif key in NAMED or key in ("?123", "ABC", "#+=", "⌄", "⇧", "☺", "‹", "›"):
                btn.get_style_context().add_class("alt")
            if not key:
                btn.set_sensitive(False)
                btn.set_opacity(0)
            elif key == "⌫":
                btn.connect("pressed", self.backspace)
                btn.connect("released", self.stop_repeat)
            elif key == "⌄":
                self.guard_minimize(btn, width)
            else:
                btn.connect("clicked", self.press, key)
            row.pack_start(btn, False, True, 0)

    def guard_minimize(self, button, width):
        # A tap or slide off the key cancels. Only a deliberate hold and release hides it.
        overlay = Gtk.Overlay()
        button.remove(button.get_child())
        button.add(overlay)
        label = Gtk.Label(label="⌄")
        overlay.add(label)
        bar = Gtk.Box()
        bar.set_name("progress")
        bar.set_valign(Gtk.Align.END)
        bar.set_halign(Gtk.Align.START)
        bar.set_margin_bottom(5)
        bar.set_margin_start(6)
        overlay.add_overlay(bar)
        started = timer = hint = None
        duration = 350_000  # microseconds

        def tick():
            fraction = min(1, (GLib.get_monotonic_time() - started) / duration)
            bar.set_size_request(max(1, round((width - 12)*fraction)), 3)
            bar.set_opacity(1)
            return True

        def cancel(*_):
            nonlocal started, timer
            if timer:
                GLib.source_remove(timer)
            started = timer = None
            bar.set_opacity(0)

        def reset_label(*_):
            nonlocal hint
            if hint:
                GLib.source_remove(hint)
                hint = None
            label.set_name("minimize")
            label.set_text("⌄")
            return False

        def begin(*_):
            nonlocal started, timer
            reset_label()
            cancel()
            started = GLib.get_monotonic_time()
            timer = GLib.timeout_add(20, tick)

        def finish(*_):
            nonlocal hint
            if started:
                if GLib.get_monotonic_time() - started >= duration:
                    send("hide")
                else:
                    label.set_name("tip")
                    label.set_text("Hold")
                    hint = GLib.timeout_add(1250, reset_label)
            cancel()

        cancel()
        button.connect("pressed", begin)
        button.connect("leave-notify-event", cancel)
        button.connect("released", finish)
        button.connect("destroy", cancel)
        button.connect("destroy", reset_label)

    def type_key(self, key):
        if self.state["native"] or (self.state["protocol"] and (self.state["virtual"] or key not in NAMED)):
            send("key " + json.dumps([self.state["generation"], key]))
        else:
            external_key(key)

    def stop_repeat(self, *_):
        if self.repeat:
            GLib.source_remove(self.repeat)
            self.repeat = None

    def backspace(self, *_):
        self.stop_repeat()
        self.type_key("⌫")
        self.predictions.typed("⌫")
        self.update_strip()

        def again():
            self.type_key("⌫")
            self.predictions.typed("⌫")
            self.update_strip()
            self.repeat = GLib.timeout_add(85, again)
            return False
        self.repeat = GLib.timeout_add(450, again)

    def press(self, _, key):
        if key in ("?123", "ABC", "#+=", "☺", "›", "‹", "accents"):
            self.page = {"?123": NUMBERS, "ABC": LETTERS, "#+=": SYMBOLS,
                         "☺": EMOJI[0], "›": EMOJI[1], "‹": EMOJI[0], "accents": ACCENTS}[key]
            self.shift = self.caps = self.automatic = False
        elif key in ("⇧", "⇪"):
            if self.automatic:
                self.shift = self.automatic = False
            else:
                self.shift, self.caps = not self.caps, self.shift and not self.caps
        else:
            value = " " if key == "space" else key
            self.type_key(value)
            if self.keypad:
                return
            self.automatic = self.predictions.typed(value) and not self.caps
            new_shift = self.automatic or self.caps
            if self.page is ACCENTS or self.automatic:
                self.page = LETTERS
            elif self.shift == new_shift:
                self.update_strip()
                return
            self.shift = new_shift
        self.build()


def main():
    panel = Panel()
    channel = GLib.IOChannel.unix_new(sys.stdin.fileno())

    def update(source, condition):
        if condition & (GLib.IO_HUP | GLib.IO_ERR):
            Gtk.main_quit()
            return False
        line = source.readline()
        if not line:
            Gtk.main_quit()
            return False
        panel.apply(json.loads(line))
        return True

    GLib.io_add_watch(channel, GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, update)
    Gtk.main()


if __name__ == "__main__":
    main()

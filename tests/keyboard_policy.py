"""Offline tests for keyboard field restrictions, suggestions and device selection."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
from typing_policy import Predictions, hardware_keyboard, sym_binding, wayland_options

for purpose, hint in [(8, 7), (9, 7), (0, 64 | 7), (0, 128 | 7)]:
    opts = wayland_options(purpose, hint, True)
    assert opts["private"] and not opts["predict"] and not opts["capitalize"]
    suggestions = Predictions("EN", opts)
    for key in "hello. ":
        assert not suggestions.typed(key)
        assert not suggestions.prefix and not suggestions.candidates()
for purpose, mode in [(2, "digits"), (3, "number"), (4, "tel"), (5, "url"), (6, "email"), (9, "digits")]:
    opts = wayland_options(purpose, 7, True)
    assert opts["mode"] == mode and not opts["predict"] and not opts["capitalize"]
assert not wayland_options(0, 0, True)["predict"]
assert not wayland_options(0, 12, True)["capitalize"]
for language, prefix, choice in [("FR", "Bo", "Bonjour"), ("EN", "He", "Hello"), ("EN","Cen","Centre"), ("EN","Col","Colour"), ("EN","Fav","Favourite")]:
    model = Predictions(language, wayland_options(0, 7, True))
    for key in prefix:
        model.typed(key)
    assert choice in model.candidates()
    model.typed("⌫")
    assert model.prefix == prefix[:-1]
    model.typed(".")
    assert model.typed(" ") and not model.prefix
assert not hardware_keyboard([{"type": "keyboard", "name": "wlr_virtual_keyboard_v1"},
                              {"type": "keyboard", "name": "Power Button", "libinput": {}},
                              {"type": "pointer", "name": "Mouse", "libinput": {}}])
assert hardware_keyboard([{"type": "keyboard", "name": "Bluetooth keyboard", "libinput": {}}])
print("PASS private input, field hints, English/French suggestions and hardware classification")


typing_device = {"type": "keyboard", "name": "Maple Keys keyboard",
                 "identifier": "42:7:Maple_Keys_keyboard", "libinput": {}}
assert sym_binding([typing_device]) == "bindcode --no-repeat --input-device=42:7:Maple_Keys_keyboard 202 nop mapl-sym"
assert sym_binding([], "42:7:Maple_Keys_keyboard", "192").endswith(" 200 nop mapl-sym")
assert sym_binding([dict(typing_device, name="External keyboard")]) is None
assert sym_binding([dict(typing_device, name="Maple Keys navigation")]) is None
assert sym_binding([typing_device], "*") is None
assert sym_binding([typing_device], code="194; exit") is None
print("PASS device-scoped Sym binding, alternate codes and rejection of unsafe overrides")

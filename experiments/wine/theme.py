"""Generate a theme for the disposable Wine prefix in the lab instructions."""

import struct
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

colors = {
    "211d1e": "Window Background AppWorkSpace ButtonDkShadow",
    "272122": "Menu MenuBar ButtonFace ButtonAlternateFace InactiveTitle GradientInactiveTitle Scrollbar",
    "302728": "ActiveTitle GradientActiveTitle InfoWindow ButtonLight",
    "382d2c": "ButtonHilight WindowFrame ActiveBorder InactiveBorder",
    "302729": "ButtonShadow",
    "f5eae0": "WindowText MenuText ButtonText TitleText InfoText HilightText",
    "cfbdb2": "InactiveTitleText GrayText",
    "714338": "Hilight MenuHilight",
    "e49b82": "HotTrackingColor",
}
s = r"""REGEDIT4

[HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\ThemeManager]
"ThemeActive"="0"

[HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize]
"AppsUseLightTheme"=dword:00000000
"SystemUsesLightTheme"=dword:00000000

[HKEY_CURRENT_USER\Control Panel\Colors]
"""
for color, keys in colors.items():
    for key in keys.split():
        s += '"' + key + '"="' + " ".join(map(str, bytes.fromhex(color))) + '"\n'
s += r"""
[HKEY_CURRENT_USER\Control Panel\Desktop\WindowMetrics]
"CaptionHeight"="54"
"CaptionWidth"="44"
"MenuHeight"="29"
"MenuWidth"="25"
"BorderWidth"="1"
"ScrollWidth"="16"
"ScrollHeight"="16"
"""
for font in ["Caption", "SmCaption", "Menu", "Status", "Message", "Icon"]:
    b = struct.pack(
        "<5i8B64s",
        -16,
        0,
        0,
        0,
        600 if font == "Caption" else 400,
        0,
        0,
        0,
        1,
        0,
        0,
        4,
        0,
        "DM Sans".encode("utf-16le"),
    )
    s += '"' + font + 'Font"=hex:' + b.hex(",") + "\n"
s += r"""
[HKEY_CURRENT_USER\Software\Wine\Fonts\Replacements]
"MS Shell Dlg"="DM Sans"
"MS Shell Dlg 2"="DM Sans"
"Tahoma"="DM Sans"
"Segoe UI"="DM Sans"
"""
Path("maple.reg").write_bytes(s.replace("\n", "\r\n").encode())

for w, name in [(400, "Regular"), (600, "SemiBold")]:
    f = TTFont(
        str(Path(__file__).resolve().parents[2] / "shell/MapleUI/fonts/DMSans.ttf")
    )
    f = instantiateVariableFont(f, {"wght": w, "opsz": 14}, updateFontNames=False)
    n = f["name"]
    for i, text in [
        (1, "DM Sans"),
        (2, name),
        (4, "DM Sans " + name),
        (6, "DMSans-" + name),
        (16, "DM Sans"),
        (17, name),
    ]:
        n.setName(text, i, 3, 1, 1033)
    f.save("DMSans-" + name + ".ttf")

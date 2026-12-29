"""Apply the suite identity to the Fedora payload, never to personal documents."""
from functools import lru_cache
from pathlib import Path
import re
import shutil
import subprocess
import sys
from zipfile import ZipFile

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

MODULES = dict(odt="writer", odm="writer", ods="calc", odp="impress",
               odg="draw", odf="math", odb="base", mainapp="office",
               ott="writer", ots="calc", otp="impress", otg="draw")
NAMES = dict(text="writer", spreadsheet="calc", presentation="impress",
             graphics="draw", formula="math", database="base", startcenter="office")
ART = Path("/usr/share/mapleos/MapleUI/office")


@lru_cache(None)
def icon(module, size=0):
    source = ART / (module + ".svg")
    if not size:
        return source.read_bytes()
    renderer = QSvgRenderer(str(source))
    assert renderer.isValid()
    img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    painter = QPainter(img)
    renderer.render(painter)
    painter.end()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.WriteOnly)
    assert img.save(buffer, "PNG")
    return bytes(data)


def themed(path):
    match = re.fullmatch(r"res/([a-z]+)_(16|24|32|48|64|128)_8\.(png|svg)", path)
    if match and match[1] in MODULES:
        return icon(MODULES[match[1]], int(match[2]) if match[3] == "png" else 0)
    match = re.fullmatch(r"cmd/(32/|sc_|lc_)?(about|startcenter|newdoc|newwriter|newcalc|newimpress|newdraw|newmath|newbase)\.(svg|png)", path)
    if match:
        name = match[2].removeprefix("new")
        size = {"sc_":16, "lc_":24}.get(match[1], 32)
        return icon(name if name in MODULES.values() else "office", size if match[3] == "png" else 0)


def theme_archive(path):
    if path.is_symlink():
        return
    stage = path.with_suffix(".mapl")
    with ZipFile(path) as src, ZipFile(stage, "w") as dest:
        for entry in src.infolist():
            data = themed(entry.filename)
            dest.writestr(entry, data or src.read(entry))
    with ZipFile(stage) as result:
        assert result.testzip() is None
    stage.replace(path)


def install(root, artwork):
    program = root / "program"
    for name in ("intro.png", "intro-highres.png"):
        shutil.copyfile(artwork / name, program / name)
    for name in ("about", "logo", "logo_inverted", "logo-sc", "logo-sc_inverted"):
        shutil.copyfile(artwork / "logo.svg", program / "shell" / (name + ".svg"))
    config = program / "sofficerc"
    replacements = dict(ProgressBarColor="228,155,130", ProgressFrameColor="57,46,45",
                        ProgressSize="540,5", ProgressPosition="54,170",
                        ProgressTextColor="245,234,224", ProgressTextBaseline="161")
    config.write_text("".join(k + "=" + replacements[k] + "\n" if (k := line.split("=")[0]) in replacements
                              else line for line in config.read_text().splitlines(True)))
    for path in (root / "share/config").glob("images*.zip"):
        theme_archive(path)
    # GTK on Wayland reads the button layout from GSettings. Respect any user override.
    schemas = Path("/usr/share/glib-2.0/schemas")
    (schemas / "99-maplos.gschema.override").write_text(
        "[org.gnome.desktop.wm.preferences]\nbutton-layout=':minimize,maximize,close'\n")
    subprocess.run(["glib-compile-schemas", "--strict", str(schemas)], check=True)
    # GTK's standard draggable title bar also applies to file association launches.
    wrapper = program / "soffice"
    script = wrapper.read_text()
    assert script.startswith("#!")
    header, body = script.split("\n", 1)
    wrapper.write_text(header + "\nexport GTK_CSD=1 SAL_USE_VCLPLUGIN=gtk3\n" + body)
    for key in sorted(set(MODULES.values()) - {"office"} | {"startcenter"}):
        path = Path("/usr/share/applications/libreoffice-" + key + ".desktop")
        module = NAMES.get(key, key)
        title = "mapl office" + (" " + key.capitalize() if key != "startcenter" else "")
        desktop = re.sub(r"(?m)^Name(?:\[.*?\])?=.*$", lambda m: m[0].partition("=")[0] + "=" + title,
                         path.read_text().split("\n[Desktop Action", 1)[0])
        actions = path.read_text()[len(path.read_text().split("\n[Desktop Action", 1)[0]):]
        path.write_text(re.sub(r"(?m)^Icon=.*$", "Icon=mapl-office-" + module, desktop + actions))
        target = Path("/usr/share/icons/hicolor/scalable/apps/mapl-office-" + module + ".svg")
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(icon(module))
    for path in Path("/usr/share/icons").glob("*/*/*/*"):
        if path.suffix not in (".svg", ".png") or path.is_symlink():
            continue
        name = path.stem.lower()
        if not (name.startswith("libreoffice") or name.startswith("application-vnd.oasis.opendocument.")):
            continue
        module = next((v for k,v in NAMES.items() if k in name or v in name), "office")
        size = path.parents[1].name.partition("x")[0]
        path.write_bytes(icon(module, (int(size) if size.isdigit() else 64) if path.suffix == ".png" else 0))
    print("PASS applied mapl office splash, shell artwork, icon archives and desktop entries")


if __name__ == "__main__":
    app = QGuiApplication([])
    install(Path("/usr/lib64/libreoffice"), Path(sys.argv[1]))

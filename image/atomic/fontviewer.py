"""Preview one local desktop font. Only publish the bytes the user previewed."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

from PySide6.QtCore import QObject, Property, QUrl, Slot
from PySide6.QtGui import QFontDatabase, QGuiApplication, QRawFont
from PySide6.QtQml import QQmlApplicationEngine
from PySide6 import QtQuick  # Register the window type.

HERE = Path(__file__).resolve().parent
LIMIT = 64 * 1024 * 1024


def read_font(path):
    if not path.is_absolute() or path.suffix.lower() not in (".ttf", ".otf"):
        raise ValueError("Choose a local TrueType (.ttf) or OpenType (.otf) font.")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as src:
        meta = os.fstat(fd)
        if not stat.S_ISREG(meta.st_mode):
            raise ValueError("Choose a regular font file.")
        if meta.st_size > LIMIT:
            raise ValueError("This font exceeds the 64 MiB preview limit.")
        data = src.read(LIMIT + 1)
    if len(data) != meta.st_size or data[:4] not in (b"OTTO", b"\x00\x01\x00\x00", b"true"):
        raise ValueError("This file is not a readable TTF or OTF font.")
    return data


def font_directory():
    base = Path(os.getenv("XDG_DATA_HOME", ""))
    return (base if base.is_absolute() else Path.home() / ".local/share") / "fonts" / "mapl"


def installed(family, style):
    # A variable face can share its family name with many individual styles.
    # Compare both fields, without building a fontconfig pattern from input.
    fonts = subprocess.check_output(
        ["fc-list", "--format", "%{family[0]}\t%{style[0]}\n"],
        text=True, errors="replace", timeout=8)
    return (family + "\t" + style).casefold() in fonts.casefold().splitlines()


def publish(data, target):
    target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    # Atomically link a finished, private file. Never overwrite an existing font.
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".install-") as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
        os.link(tmp.name, target)


class FontViewer(QObject):
    def __init__(self, path):
        super().__init__()
        self.details = {"file": path.name, "ready": False, "message": "", "installed": False}
        try:
            self.data = read_font(path)
            raw = QRawFont(self.data, 48)
            if not raw.isValid() or not raw.familyName():
                raise ValueError("This font is damaged or unsupported.")
            self.font_id = QFontDatabase.addApplicationFontFromData(self.data)
            families = QFontDatabase.applicationFontFamilies(self.font_id)
            if not families:
                raise ValueError("Could not preview this font. Try a different file.")
            family, style = raw.familyName(), raw.styleName() or "Regular"
            self.key = (family, style)
            identity = hashlib.sha256((family + "\0" + style).casefold().encode()).hexdigest()
            self.target = font_directory() / (identity + path.suffix.lower())
            sample = "The quick brown fox jumps over the lazy dog.\nAa Bb Cc  •  0123456789"
            if not all(raw.supportsCharacter(c) for c in "The quick brown fox"):
                sample = "".join(c for c in "maplOSbcdefghijknqrtuvwxyzABCDEF0123456789"
                                 if raw.supportsCharacter(c)) or "Type your own text"
            self.details.update(sample=sample, family=family, preview=families[0], style=style,
                                kind="OpenType" if self.data[:4] == b"OTTO" else "TrueType",
                                variable=bool(raw.fontTable("fvar")), ready=True)
            self.details["installed"] = self.target.exists() or installed(*self.key)
        except ValueError as exc:
            self.details["message"] = str(exc)
        except (OSError, subprocess.SubprocessError):
            self.details.update(ready=False, message="Could not open this font or check the installed fonts.")

    info = Property("QVariantMap", lambda self: self.details, constant=True)

    @Slot(result="QVariantMap")
    def install(self):
        if not self.details["ready"]:
            return {"ok": False, "message": self.details["message"]}
        try:
            if self.target.exists() or installed(*self.key):
                raise FileExistsError
            publish(self.data, self.target)
        except FileExistsError:
            return {"ok": True, "message": "This family and style are already installed."}
        except (OSError, subprocess.SubprocessError):
            return {"ok": False, "message": "Could not install. Check free space and access to your fonts folder."}
        return {"ok": True, "message": "Installed for your account. Reopen apps that were already running."}


def window(viewer):
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"viewer": viewer})
    qml = HERE / "FontViewer.qml"
    if not qml.exists():
        qml = HERE.parents[1] / "shell/FontViewer.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    return engine


if __name__ == "__main__":
    app = QGuiApplication([sys.argv[0]])
    app.setApplicationName("mapl Fonts")
    app.setDesktopFileName("org.mapl.Fonts")
    viewer = FontViewer(Path(sys.argv[1]) if len(sys.argv) == 2 else Path())
    engine = window(viewer)
    sys.exit(app.exec() if engine.rootObjects() else 1)

"""Copy text between Notes and local documents. Never edit source files."""
import os
from pathlib import Path
import re
import stat
import tempfile
from xml.parsers import expat
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile
from zlib import error as CompressionError

from PySide6.QtCore import QBuffer, QIODevice, QObject, QStandardPaths, Slot
from PySide6.QtGui import QFont, QTextCharFormat, QTextCursor, QTextDocument, QTextDocumentWriter


MAX_TEXT = 128 * 1024
TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0 "
OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0 "


STYLE = "urn:oasis:names:tc:opendocument:xmlns:style:1.0 "
FO = "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0 "
BOLD, ITALIC, UNDERLINE = 1, 2, 4


def paragraphs(source, styled=False):
    """Read text and optional inline emphasis, with no external resources or DTDs."""
    styles = {}
    style_name = None
    emphasis = [0]
    parts = []
    stack = []
    length = 0
    in_text = False
    in_paragraph = False

    def reject(*args):
        raise ValueError("Unsupported document content")

    def append(value):
        nonlocal length
        length += len(value)
        if length > MAX_TEXT:
            reject()
        parts.append((value, emphasis[-1]))

    def start(name, attrs):
        nonlocal in_text, in_paragraph
        nonlocal style_name
        if len(stack) >= 64:
            reject()
        flags = emphasis[-1]
        if styled and name == STYLE + "style":
            style_name = attrs.get(STYLE + "name")
        elif styled and name == STYLE + "text-properties" and style_name:
            styles[style_name] = (
                (BOLD if attrs.get(FO + "font-weight") == "bold" else 0)
                | (ITALIC if attrs.get(FO + "font-style") == "italic" else 0)
                | (UNDERLINE if attrs.get(STYLE + "text-underline-style", "none") != "none" else 0)
            )
        if in_text:
            flags |= styles.get(attrs.get(TEXT + "style-name"), 0)
        emphasis.append(flags)
        if name == OFFICE + "text" and stack == [OFFICE + "document-content", OFFICE + "body"]:
            in_text = True
        elif in_text:
            if name in (TEXT + "p", TEXT + "h") and not in_paragraph:
                in_paragraph = True
            elif not in_paragraph:
                if name not in (TEXT + "sequence-decls", TEXT + "sequence-decl"):
                    reject()
            elif name == TEXT + "s":
                count = int(attrs.get(TEXT + "c", "1"))
                if not 1 <= count <= MAX_TEXT:
                    reject()
                append(" " * count)
            elif name == TEXT + "tab":
                append("\t")
            elif name == TEXT + "line-break":
                append("\n")
            elif name not in (TEXT + "span", TEXT + "a"):
                reject()
        stack.append(name)

    def end(name):
        nonlocal in_text, in_paragraph
        nonlocal style_name
        if name == STYLE + "style":
            style_name = None
        if in_text and name in (TEXT + "p", TEXT + "h"):
            append("\n")
            in_paragraph = False
        elif name == OFFICE + "text":
            in_text = False
        stack.pop()
        emphasis.pop()

    def characters(value):
        if in_paragraph and not ("\n" in value and value.isspace()):
            append(value)

    parser = expat.ParserCreate(namespace_separator=" ")
    parser.StartDoctypeDeclHandler = reject
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = characters
    parser.Parse(source, True)
    if not parts:
        reject()
    parts.pop()  # Synthetic final paragraph separator.
    return parts if styled else "".join(value for value, flags in parts)


def read_copy(path, styled=False):
    # Read a bounded regular file only. Do not extract archive paths or follow links.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 2 * 1024**2:
            raise ValueError
        if path.suffix.lower() == ".txt":
            data = stream.read(MAX_TEXT + 1)
            if len(data) > MAX_TEXT or b"\0" in data:
                raise ValueError
            text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
            return [(text, 0)] if styled else text
        with ZipFile(stream) as archive:
            content = archive.getinfo("content.xml")
            if (content.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                    or content.flag_bits & 1 or content.file_size > 1024**2):
                raise ValueError
            return paragraphs(archive.read(content), styled)


def render(title, body):
    # Insert literal strings, including pasted markup. Never resolve embedded URLs.
    doc = QTextDocument()
    cursor = QTextCursor(doc)
    heading = QTextCharFormat()
    heading.setFontPointSize(22)
    heading.setFontWeight(QFont.Weight.Bold)
    cursor.insertText(title, heading)
    cursor.insertBlock()
    cursor.insertText(body, QTextCharFormat())
    return render_document(doc)


def render_document(doc):
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    if not QTextDocumentWriter(buf, b"ODF").write(doc):
        raise OSError("OpenDocument writer unavailable")
    return bytes(buf.data())


def save_copy(folder, title, body):
    return save_odt(folder, title, render(title, body))


def save_odt(folder, title, data):
    stem = re.sub(r'[^\w .()-]', '_', title).strip(". ")[:48] or "Untitled"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    if folder.is_symlink():
        raise OSError("Choose a local folder")
    # Publish only a complete file. Linking fails if the candidate exists,
    # including when a second export races us or a dangling symlink is present.
    with tempfile.NamedTemporaryFile(dir=folder) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
        for number in range(1, 1001):
            suffix = "" if number == 1 else f" ({number})"
            result = folder / f"{stem}{suffix}.odt"
            try:
                os.link(tmp.name, result)
            except FileExistsError:
                continue
            return result
    raise FileExistsError("Too many copies")


INVALID_DOCUMENT = (ValueError, OSError, RuntimeError, BadZipFile, KeyError, expat.ExpatError, CompressionError)


class Documents(QObject):
    folders = ("mapl Notes", "")
    def __init__(self, parent=None):
        super().__init__(parent)
        self.paths = []

    @Slot(result="QStringList")
    def listCopies(self):
        self.paths = []
        location = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        if not location:
            return []
        root = Path(location)
        for part in self.folders:
            folder = root / part
            if folder.is_symlink():
                continue
            try:
                self.paths.extend(sorted(p for p in folder.iterdir()
                                         if not p.name.startswith(".") and p.suffix.lower() in (".odt", ".txt")
                                         and not p.is_symlink() and p.is_file()))
            except OSError:
                continue
        return [str(p.relative_to(root)) for p in self.paths]

    @Slot(int, result="QVariantMap")
    def importText(self, index):
        if 0 <= index < len(self.paths):
            path = self.paths[index]
            try:
                body = read_copy(path)
                if path.suffix.lower() == ".odt" and path.parent.name == "mapl Notes":
                    heading, sep, rest = body.partition("\n")
                    if sep and 0 < len(heading) <= 256:
                        return {"title": heading, "body": rest}
                return {"title": path.stem, "body": body}
            except INVALID_DOCUMENT:
                pass
        return {"error": "Could not import this file. Choose a small UTF-8 text file or a simple ODT."}

    @Slot(str, str, result=str)
    def writeCopy(self, title, body):
        location = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        if not location:
            return "Documents folder unavailable. No copy saved."
        try:
            copy = save_copy(Path(location) / "mapl Notes", title, body)
        except OSError:
            return "Export failed. Check free space and write access in Documents."
        return f"Saved a copy in {copy}"

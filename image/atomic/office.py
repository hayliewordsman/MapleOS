"""One live document shared between the handset and its desktop output."""
import json
import os
from pathlib import Path
import tempfile

from PySide6.QtCore import QProcess, QProcessEnvironment, Property, QStandardPaths, QTimer, Signal, Slot
from PySide6.QtGui import QFont, QTextCharFormat, QTextCursor
from PySide6.QtQuick import QQuickItem

from suite import command
from documents import (BOLD, ITALIC, UNDERLINE, INVALID_DOCUMENT, Documents,
                       read_copy, render_document, save_odt)


def fragments(document):
    """Keep text and editable emphasis only, never arbitrary rich clipboard markup."""
    block = document.begin()
    while block.isValid():
        if block.position():
            yield "\n", 0
        it = block.begin()
        while not it.atEnd():
            fragment = it.fragment()
            fmt = fragment.charFormat()
            yield fragment.text(), (
                (BOLD if fmt.fontWeight() >= QFont.Weight.Bold else 0)
                | (ITALIC if fmt.fontItalic() else 0)
                | (UNDERLINE if fmt.fontUnderline() else 0)
            )
            it += 1
        block = block.next()


def replace_contents(document, runs):
    # Build with native cursors so surrogate pairs do not offset style boundaries.
    document.setUndoRedoEnabled(False)
    try:
        document.clear()
        cursor = QTextCursor(document)
        cursor.beginEditBlock()
        for text, flags in runs:
            fmt = QTextCharFormat()
            if flags & BOLD:
                fmt.setFontWeight(QFont.Weight.Bold)
            if flags & ITALIC:
                fmt.setFontItalic(True)
            if flags & UNDERLINE:
                fmt.setFontUnderline(True)
            cursor.insertText(text, fmt)
        cursor.endEditBlock()
    finally:
        document.setUndoRedoEnabled(True)


class Office(Documents):
    folders = ("mapl office", "mapl Notes", "")
    changed = Signal()

    def __init__(self, root):
        super().__init__(root)
        self.editor = root.findChild(QQuickItem, "officeBody")
        self.title = root.findChild(QQuickItem, "officeTitle")
        # Keep the QQuickTextDocument wrapper alive while using the underlying editor.
        self.bridge = self.editor.property("textDocument")
        self.document = self.bridge.textDocument()
        self.dirty = False
        self.problem = ""
        self.loading = False
        self.recovery = Path(QStandardPaths.writableLocation(QStandardPaths.GenericConfigLocation)) / "MapleOS/office.json"
        self.timer = QTimer(self, singleShot=True, interval=400)
        self.timer.timeout.connect(self.flush)
        self.restore()
        self.document.contentsChanged.connect(self.edited)
        self.title.textChanged.connect(self.edited)
        self.editor.cursorPositionChanged.connect(self.schedule)

    modified = Property(bool, lambda self: self.dirty, notify=changed)
    warning = Property(str, lambda self: self.problem, notify=changed)

    @Slot(str, bool, bool, result=str)
    def launch(self, module, compact, light):
        try:
            args, env = command(module, compact, light)
        except FileNotFoundError:
            return "Install LibreOffice to use the full suite. Quick draft is available offline."
        except (OSError, ValueError):
            return "Could not prepare the office profile."
        process = QProcess()
        environment = QProcessEnvironment()
        for name, value in env.items():
            environment.insert(name, value)
        process.setProcessEnvironment(environment)
        process.setProgram(args[0])
        process.setArguments(args[1:])
        started = process.startDetached()
        return "" if started else "Could not start " + module.capitalize()

    def schedule(self):
        if not self.loading and not self.problem:
            self.timer.start()

    def edited(self):
        if not self.loading:
            self.dirty = True
            self.schedule()
            self.changed.emit()

    def load(self, title, runs, position=0):
        self.loading = True
        try:
            self.title.setProperty("text", title)
            replace_contents(self.document, runs)
            self.editor.setProperty("cursorPosition", min(position, self.document.characterCount() - 1))
            self.dirty = False
        finally:
            self.loading = False
        self.changed.emit()

    def restore(self):
        try:
            data = json.loads(self.recovery.read_text(encoding="utf-8"))
            title, runs, pos = data["title"], data["runs"], data["cursor"]
            if (not isinstance(title, str) or not isinstance(pos, int) or pos < 0
                    or not isinstance(runs, list) or not isinstance(data["modified"], bool)
                    or not all(isinstance(t, str) and type(f) is int and 0 <= f <= 7 for t, f in runs)):
                raise ValueError
            self.load(title, runs, pos)
            self.dirty = data["modified"]
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError):
            self.problem = "Draft recovery failed. Autosave is off. Save a copy to keep changes."

    @Slot()
    def flush(self):
        self.timer.stop()
        if self.problem or self.loading:
            return
        data = dict(title=self.title.property("text"), cursor=self.editor.property("cursorPosition"),
                    modified=self.dirty, runs=list(fragments(self.document)))
        path = None
        try:
            self.recovery.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with tempfile.NamedTemporaryFile(dir=self.recovery.parent, mode="w", delete=False) as tmp:
                path = Path(tmp.name)
                json.dump(data, tmp)
                tmp.flush()
                os.fsync(tmp.fileno())
            path.replace(self.recovery)
        except OSError:
            self.problem = "Could not save the draft. Check storage and save a copy."
            self.changed.emit()
            if path:
                path.unlink(missing_ok=True)

    @Slot(str, bool, result=bool)
    def findText(self, needle, backwards):
        if not needle:
            return False
        flags = self.document.FindFlag.FindBackward if backwards else self.document.FindFlag(0)
        edge = "selectionStart" if backwards else "selectionEnd"
        match = self.document.find(needle, self.editor.property(edge), flags)
        if match.isNull():
            match = self.document.find(needle, self.document.characterCount()-1 if backwards else 0, flags)
        if match.isNull():
            return False
        self.editor.select(match.selectionStart(), match.selectionEnd())
        return True

    @Slot(str, str, result=bool)
    def replaceSelection(self, needle, replacement):
        if not needle or self.editor.property("selectedText").casefold() != needle.casefold():
            return False
        cursor = QTextCursor(self.document)
        cursor.setPosition(self.editor.property("selectionStart"))
        cursor.setPosition(self.editor.property("selectionEnd"), QTextCursor.KeepAnchor)
        cursor.insertText(replacement)
        self.editor.setProperty("cursorPosition", cursor.position())
        return True

    @Slot(int, result=str)
    def openCopy(self, index):
        if index == -1:
            self.load("", [])
        elif 0 <= index < len(self.paths):
            path = self.paths[index]
            try:
                runs = read_copy(path, styled=True)
            except INVALID_DOCUMENT:
                return "Cannot open this document. Choose simple ODT or UTF-8 text."
            self.load(path.stem, runs)
        else:
            return "Document unavailable."
        self.flush()
        return ""

    @Slot(result=str)
    def saveCopy(self):
        location = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        if not location:
            return ""
        try:
            dest = save_odt(Path(location) / "mapl office", self.title.property("text"),
                            render_document(self.document))
        except OSError:
            return ""
        self.dirty = False
        self.changed.emit()
        self.flush()
        return dest.name

"""Local Files actions. Run outside the shell so a slow disk cannot stall input."""

import json
import os
import shutil
import stat
import sys
import tempfile
import uuid
from pathlib import Path


def transfer(source, target, move):
    if not stat.S_ISREG(source.lstat().st_mode):
        raise ValueError("Choose a regular file.")
    if move:
        # No replacement, even for a dangling symlink. A failed unlink preserves both copies.
        os.link(source, target, follow_symlinks=False)
        source.unlink()
    else:
        with tempfile.NamedTemporaryFile(dir=target.parent) as stage:
            with source.open("rb") as stream:
                shutil.copyfileobj(stream, stage)
            stage.flush()
            os.fsync(stage.fileno())
            os.link(stage.name, target)


def run(action, source, folder, choice=""):
    trash = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share") / "maplos/recovery"
    if action == "restore":
        for item in sorted(trash.glob("*.json"), key=lambda p: p.stat().st_mtime_ns, reverse=True):
            payload = item.with_suffix(".file")
            if payload.exists():
                original = Path(json.loads(item.read_text()))
                transfer(payload, original, True)
                item.unlink()
                return "Restored " + original.name
        return "Nothing to restore"
    if not source.is_absolute() or not stat.S_ISREG(source.lstat().st_mode):
        raise ValueError("Select a regular file first.")
    if action == "trash":
        trash.mkdir(mode=0o700, parents=True, exist_ok=True)
        item = trash / (uuid.uuid4().hex + ".json")
        item.write_text(json.dumps(str(source)))
        transfer(source, item.with_suffix(".file"), True)
        return "Moved to mapl Trash"
    if action in ("copy", "move") and folder.is_absolute():
        transfer(source, folder / source.name, action == "move")
        return ("Copied " if action == "copy" else "Moved ") + source.name
    if action in ("handlers", "open"):
        from gi.repository import Gio

        mime = Gio.content_type_guess(str(source), None)[0]
        handlers = {
            a.get_id(): a
            for a in Gio.AppInfo.get_all_for_type(mime)
            if a.get_id() and a.supports_files()
        }
        if action == "handlers":
            return [{"key": k, "name": a.get_display_name()} for k, a in handlers.items()]
        if choice in handlers and handlers[choice].launch([Gio.File.new_for_path(str(source))], None):
            return "Opened " + source.name
    raise ValueError("No suitable application found.")


if __name__ == "__main__":
    try:
        action, source, folder, choice = sys.argv[1:]
        result = run(action, Path(source), Path(folder), choice)
    except FileExistsError:
        result = "A file with this name already exists."
    except (ValueError, OSError) as exc:
        result = exc.strerror if isinstance(exc, OSError) else str(exc)
    print(json.dumps(result))

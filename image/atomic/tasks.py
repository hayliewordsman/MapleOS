"""Sway window discovery. Treat all client strings as untrusted display data."""

import configparser
import shutil
import re
from pathlib import Path

KNOWN = {
    "org.maplos.terminal": ("Terminal", "square-terminal", 4),
    "libreoffice-startcenter": ("mapl office", "file", 1),
    "libreoffice-writer": ("Writer", "file", 3),
    "libreoffice-calc": ("Calc", "layout-grid", 2),
    "libreoffice-impress": ("Impress", "panels-top-left", 0),
    "libreoffice-draw": ("Draw", "pencil", 1),
    "libreoffice-math": ("Math", "calculator", 4),
    "libreoffice-base": ("Base", "archive", 5),
    "7zfm.exe": ("7-Zip", "archive", 1),
    "org.mapleos.music": ("Music", "headphones", 2),
    "org.gnome.calculator": ("Calculator", "calculator", 4),
    "org.gnome.nautilus": ("Files", "folder", 1),
    "org.gnome.loupe": ("Image Viewer", "photo", 2),
    "org.gnome.snapshot": ("Camera", "photo", 4),
    "thunderbird": ("Thunderbird", "mail", 3),
    "org.mozilla.thunderbird": ("Thunderbird", "mail", 3),
    "firefox": ("mapl Browser", "globe", 3),
}


MAIL_IDS = {"thunderbird", "org.mozilla.thunderbird", "net.thunderbird.thunderbird"}


def app_key(app, title):
    key = app.lower()
    if key in ("org.mozilla.firefox", "org.mapl.browser", "firefox"):
        return "firefox"
    if key in MAIL_IDS:
        return "thunderbird"
    if re.fullmatch(r"(org\.)?libreoffice[.a-z-]*|soffice(?:\.bin)?", key):
        if title == "Select database":
            return "libreoffice-base"
        module = re.search(r"(?:^|[. -])(writer|calc|impress|draw|base|math)$", key)
        if not module:
            module = re.search(r"(?:libreoffice|mapl office) (writer|calc|impress|draw|base|math)$", title.lower())
        return "libreoffice-" + module[1] if module else "libreoffice-startcenter"
    return app


def display_title(key, title, label):
    if key != "firefox":
        return title or label
    # Keep page names and private-window indicators. Only strip browser
    # chrome from the task subtitle, never from the document or other apps.
    suffix = re.compile(r"(?:^|\s+[—–-]\s+)(?:Mozilla )?Firefox"
                        r"(?P<private> (?:Private Browsing|\(Private Browsing\)))?$", re.I)
    text = (title or "").strip()
    match = suffix.search(text)
    if match:
        page = text[:match.start()].strip()
        if match["private"]:
            return (page + " · " if page else "") + "Private Browsing"
        return page or "New Tab"
    return text or "New Tab"


def records(node, owner, hidden=False, output="", workspace=""):
    """Walk tiled, floating and scratchpad branches, including Wayland clients with PID 0."""
    if node.get("type") == "output":
        output = node["name"]
    if node.get("type") == "workspace":
        workspace = node["name"]
        hidden = workspace == "__i3_scratch"
    if node.get("shell") and node.get("pid") != owner:
        ident = node["id"]
        app = node.get("app_id") or (node.get("window_properties") or {}).get("class")
        key = app_key(app, node.get("name") or "") if app else f"window-{ident}"
        label = (
            key.removeprefix("waydroid.").removeprefix("waydroid-").removesuffix(".exe")
        )
        label = label.split(".")[-1].replace("_", " ").strip() or "Application"
        label = label[0].upper() + label[1:40]
        label, icon, tone = KNOWN.get(key.lower(), (label, "panels-top-left", 3))
        yield dict(
            id=ident,
            pid=node.get("pid"),
            key=key,
            label=label,
            icon=icon,
            tone=tone,
            title=display_title(key, node.get("name"), label)[:180],
            hidden=hidden,
            focused=bool(node.get("focused")),
            visible=bool(node.get("visible")),
            output=output,
            workspace=workspace,
        )
    for child in node.get("nodes", []) + node.get("floating_nodes", []):
        yield from records(child, owner, hidden, output, workspace)


def action(row, verb):
    ident = row["id"]
    if type(ident) is not int or ident <= 0:
        raise ValueError("Invalid Sway window")
    target = f"[con_id={ident}] "
    if verb == "close":
        return target + "kill"
    if verb == "hide":
        return None if row["hidden"] else target + "move scratchpad"
    if verb == "focus":
        return target + ("scratchpad show, focus" if row["hidden"] else "focus")
    raise ValueError("Unknown window action")


def launcher(key, directories):
    # A client may supply an app ID, never a command or a path to execute.
    if key == "firefox":
        key = "org.mapl.Browser"
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,127}", key):
        return None
    for folder in directories:
        path = Path(folder, key + ".desktop")
        if path.is_file() and not path.is_symlink():
            return str(path)
    return None


def groups(rows, pins, directories):
    grouped = {}
    for row in rows:
        key = row["key"]
        if key not in grouped:
            grouped[key] = dict(
                key=key,
                label=row["label"],
                icon=row["icon"],
                tone=row["tone"],
                windows=[],
                pinned=key in pins,
                pinnable=bool(launcher(key, directories)),
            )
        grouped[key]["windows"].append(row)
    for key in pins:
        if key not in grouped and launcher(key, directories):
            label, icon, tone = KNOWN.get(
                key.lower(), (key.split(".")[-1], "panels-top-left", 3)
            )
            grouped[key] = dict(
                key=key,
                label=label,
                icon=icon,
                tone=tone,
                windows=[],
                pinned=True,
                pinnable=True,
            )
    return sorted(
        grouped.values(), key=lambda group: (not group["pinned"], group["key"])
    )


CATEGORIES = {
    "Network": ("Internet", "globe", 3),
    "Office": ("Office", "notebook-pen", 0),
    "AudioVideo": ("Media", "headphones", 2),
    "Audio": ("Media", "headphones", 2),
    "Video": ("Media", "headphones", 2),
    "Graphics": ("Graphics", "pencil", 4),
    "Development": ("Development", "code-xml", 3),
    "Game": ("Games", "layout-grid", 1),
    "Education": ("Education", "book-open", 3),
    "Science": ("Science", "calculator", 5),
    "System": ("System", "settings-2", 1),
    "Settings": ("System", "settings", 5),
    "Utility": ("Utilities", "panels-top-left", 2),
}


def applications(directories):
    """Read visible desktop entries in XDG order. Keep commands out of QML."""
    seen = set()
    for folder in directories:
        for path in Path(folder).glob("*.desktop"):
            key = path.stem
            if key in seen:
                continue
            seen.add(key)
            if not launcher(key, [folder]):
                continue
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                parser.read(path, encoding="utf-8")
                entry = parser["Desktop Entry"]
                name = entry["Name"].strip()
                if not name or entry.get("Type") != "Application":
                    continue
                if any(entry.getboolean(flag, False) for flag in ("Hidden", "NoDisplay")):
                    continue
                desktops = {"MapleOS", "sway"}
                only = entry.get("OnlyShowIn")
                if only and desktops.isdisjoint(only.split(";")):
                    continue
                if desktops.intersection(entry.get("NotShowIn", "").split(";")):
                    continue
                if entry.get("TryExec") and not shutil.which(entry["TryExec"]):
                    continue
                if not entry.get("Exec") and not entry.getboolean("DBusActivatable", False):
                    continue
                tags = entry.get("Categories", "").split(";")
            except (OSError, ValueError, KeyError, configparser.Error):
                continue
            group, icon, tone = next(
                (CATEGORIES[tag] for tag in tags if tag in CATEGORIES),
                ("Other", "layout-grid", 5),
            )
            _, icon, tone = KNOWN.get(key.lower(), (name, icon, tone))
            theme_icon = entry.get("Icon", "")
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,127}", theme_icon):
                theme_icon = ""
            yield dict(key=key, name=name, group=group, icon=icon, tone=tone, themeIcon=theme_icon)


def snap_commands(tree, owner, mode):
    """Use logical coordinates on the window's output. Leave room for shell bars."""
    frames = {n["name"]: n["rect"] for n in tree["nodes"]
              if n.get("type") == "output" and n["name"] != "__i3"}
    targets = []
    if mode in ("pair", "settings-pair"):
        second = "mapl Settings" if mode == "settings-pair" else "mapl files"
        owned = {r["title"]: r for r in records(tree, -1)
                 if r["visible"] and r["pid"] == owner}
        if not {"Maple Notes", second} <= owned.keys():
            return []
        if owned["Maple Notes"]["output"] != owned[second]["output"]:
            return []
        targets = [(owned["Maple Notes"], "left"), (owned[second], "right")]
    elif mode in ("left", "right", "center"):
        targets = [(r, mode) for r in records(tree, -1) if r["focused"]
                   and not (r["pid"] == owner and r["title"] in ("Maple Desktop", "Maple Handset"))]
    commands = []
    for row, side in targets:
        rect = frames.get(row["output"])
        if not rect:
            continue
        stack = len(targets) == 2 and rect["height"] >= 856 and rect["width"] < rect["height"]
        if not stack and (rect["width"] < 800 or rect["height"] < 500):
            continue
        w, h = (rect["width"] - 36) // 2, rect["height"] - 154
        x, y = 12 if side == "left" else rect["width"] - 12 - w, 52
        if stack:
            w, h = rect["width"] - 24, (rect["height"] - 172) // 2
            x, y = 12, 56 if side == "left" else 68 + h
        elif side == "center":
            w, h = min(760, rect["width"] - 80), min(h, 540)
            x, y = (rect["width"] - w) // 2, max(52, (rect["height"] - h - 36) // 2)
        commands.append(
            f'[con_id={row["id"]}] fullscreen disable, floating enable, '
            f'resize set {w} {h}, move absolute position {rect["x"] + x} {rect["y"] + y}'
        )
    return commands

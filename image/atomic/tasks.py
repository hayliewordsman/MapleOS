"""Sway window discovery. Treat all client strings as untrusted display data."""

import re
from pathlib import Path

KNOWN = {
    "7zfm.exe": ("7-Zip", "archive", 1),
    "org.mapleos.music": ("Music", "headphones", 2),
    "org.gnome.calculator": ("Calculator", "calculator", 4),
    "org.gnome.nautilus": ("Files", "folder", 1),
    "firefox": ("Firefox", "globe", 0),
}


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
        key = app or f"window-{ident}"
        label = (
            key.removeprefix("waydroid.").removeprefix("waydroid-").removesuffix(".exe")
        )
        label = label.split(".")[-1].replace("_", " ").strip() or "Application"
        label = label[0].upper() + label[1:40]
        label, icon, tone = KNOWN.get(key.lower(), (label, "panels-top-left", 3))
        yield dict(
            id=ident,
            key=key,
            label=label,
            icon=icon,
            tone=tone,
            title=(node.get("name") or label)[:180],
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

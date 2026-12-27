"""User actions only. No privileged package management or remote commands."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

FLATPAKS = {
    "org.gimp.GIMP": "GIMP",
    "org.videolan.VLC": "VLC",
    "org.inkscape.Inkscape": "Inkscape",
    "org.gnome.Calculator": "Calculator",
}
FEED = "https://api.github.com/repos/hayliewordsman/MapleOS/releases?per_page=100"


def version(tag):
    match = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.(\d+))?(?:-(alpha|beta|dev)(?:[.-]?(\d+))?)?", tag)
    if not match:
        return None
    major, minor, patch, kind, number = match.groups()
    return (
        int(major),
        int(minor),
        int(patch or 0),
        {"dev": -1, "alpha": 0, "beta": 1, None: 2}[kind],
        int(number or 0),
    )


def latest(releases, channel, current):
    if channel not in (0, 1, 2):
        raise ValueError
    candidates = []
    for entry in releases:
        tag = entry["tag_name"]
        v = version(tag)
        if not v or entry.get("draft") or v[3] < 0 or v <= version(current):
            continue
        required = 2 if v[0] == 0 or v[3] == 0 else 1 if v[3] == 1 else 0
        if entry.get("prerelease") and required == 0:
            continue
        if required <= channel:
            candidates.append((v, tag))
    return max(candidates)[1] if candidates else None


def browser():
    profile = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "maplos/browser"
    chrome = profile / "chrome"
    chrome.mkdir(parents=True, exist_ok=True, mode=0o700)
    (chrome / "userChrome.css").write_text((Path(__file__).parent / "themes/compact.css").read_text())
    (profile / "user.js").write_text(
        'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);\nuser_pref("browser.startup.page", 3);\n'
    )
    os.execvp("firefox", ["firefox", "--profile", str(profile)])


def flatpak_ids():
    # Flatpak exports symlinks. Never follow arbitrary desktop links or parse their Exec fields.
    root = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "flatpak/app"
    return {key for key in FLATPAKS if (root / key / "current/active/metadata").is_file()}


def work(action, key):
    if action == "restart" and not key:
        subprocess.run(["/usr/bin/systemctl", "reboot"], check=True, timeout=30)
        return "Restart requested."
    if action == "stage":
        from updates import TAG

        channel, tag, token = key.split("/")
        if channel not in ("0", "1", "2") or not re.fullmatch(TAG, tag) or not re.fullmatch(r"[0-9a-f]{64}", token):
            raise ValueError
        try:
            subprocess.run(
                ["/usr/bin/pkexec", "/usr/libexec/maplos-admin", "stage", channel, tag, token],
                check=True, timeout=7300,
            )
        except (OSError, subprocess.SubprocessError):
            return "Update cancelled or failed. Check free space, connection and deployment status before trying again."
        return "Update staged. Save your work and restart when ready."
    if action == "rollback":
        kind, expected = key.split("/", 1)
        if kind not in ("previous", "stable") or not re.fullmatch("sha256:[0-9a-f]{64}", expected):
            raise ValueError
        try:
            subprocess.run(
                ["/usr/bin/pkexec", "/usr/libexec/maplos-admin", "rollback", kind, expected],
                check=True,
                timeout=180,
            )
        except (OSError, subprocess.SubprocessError):
            return "Recovery cancelled or unavailable. Check the next boot before retrying."
        return "Rollback queued. Save your work and restart when ready."
    if action == "android":
        from android import launch

        return launch(key)
    if action == "check":
        from urllib.request import urlopen
        from updates import COSIGN, PUBLIC_KEY, offer

        channel, current = key.split("/", 1)
        with urlopen(FEED, timeout=15) as response:
            releases = json.loads(response.read(4 * 1024 * 1024))
        result = latest(releases, int(channel), current)
        if not result:
            return "No newer matching release found on GitHub."
        if not (PUBLIC_KEY.is_file() or COSIGN.is_file()) or not Path("/run/ostree-booted").exists():
            return f"GitHub lists {result}. This system has no configured update trust or active deployment."
        try:
            return json.dumps(offer(result, int(channel), current))
        except (OSError, ValueError, TypeError, subprocess.SubprocessError):
            return f"GitHub lists {result}. A signed update could not be verified for this device."
    if key in FLATPAKS and action in ("install", "uninstall", "reset-permissions"):
        if action == "reset-permissions":
            subprocess.run(["flatpak", "permission-reset", key], check=True)
            return "Portal permissions reset."
        args = ["flatpak", "--user", action, "--noninteractive"]
        if action == "install":
            subprocess.run(
                [
                    "flatpak",
                    "--user",
                    "remote-add",
                    "--if-not-exists",
                    "flathub",
                    "https://flathub.org/repo/flathub.flatpakrepo",
                ],
                check=True,
                timeout=45,
            )
            args.append("flathub")
        subprocess.run([*args, key], check=True, timeout=900)
        return FLATPAKS[key] + (" installed." if action == "install" else " removed.")
    raise ValueError


if __name__ == "__main__":
    try:
        print(work(*sys.argv[1:]))
    except Exception:
        sys.exit(1)

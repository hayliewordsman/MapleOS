"""User actions only. No privileged package management or remote commands."""

import json
import os
import re
import socket
import ssl
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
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


def managed_block(path, contents):
    # Preserve user preferences, CSS and any unrelated profile files.
    old = path.read_text() if path.exists() else ""
    start, end = "/* maplOS begin */", "/* maplOS end */"
    block = start + "\n" + contents.rstrip() + "\n" + end + "\n"
    if start in old and end in old:
        old = old.split(start, 1)[0] + old.split(end, 1)[1].lstrip("\n")
    path.write_text(old.rstrip() + ("\n" if old.strip() else "") + block)


def browser(light=False, url=None):
    from base64 import b64encode
    from urllib.parse import urlsplit
    if url and url.startswith("/"):
        url = Path(url).as_uri()
    if url and urlsplit(url).scheme == "file":
        link = urlsplit(url)
        if link.netloc or not link.path.lower().endswith((".html", ".htm", ".xhtml")):
            raise ValueError("Unsupported local file")
    elif url and urlsplit(url).scheme not in ("https", "http"):
        raise ValueError("Unsupported link")
    profile = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "maplos/browser"
    chrome = profile / "chrome"
    chrome.mkdir(parents=True, exist_ok=True, mode=0o700)
    here = Path(__file__).resolve().parent
    theme = here / "themes"
    leaf = here / "maple.svg"
    if not leaf.is_file():
        leaf = here.parents[1] / "shell/maple.svg"
    palette = (["#f0e5db", "#fffaf4", "#f5ece4", "#30201c", "#f3d6c8", "#973f29"] if light else
               ["#191617", "#211d1e", "#302829", "#f5eae0", "#5b3a34", "#e49b82"])
    names = ("bg", "surface", "field", "ink", "selected", "accent")
    variables = ":root {\n" + "".join(f"  --mapl-{k}: {v};\n" for k,v in zip(names, palette)) + "}\n"
    compact = (theme / "compact.css").read_text()
    user = chrome / "userChrome.css"
    if user.exists() and user.read_text() == compact:
        user.write_text("")
    logo = b64encode(leaf.read_bytes()).decode("ascii")
    tab = ('#tabbrowser-tabs .tab-icon-image[src^="chrome://branding/content/"] { '
           f'content: url(data:image/svg+xml;base64,{logo}) !important; }}\n')
    managed_block(user, variables + (theme / "browser.css").read_text() + compact + "\n" + tab)
    home = (theme / "newtab.css").read_text().replace("var(--mapl-leaf)", f"url(data:image/svg+xml;base64,{logo})")
    managed_block(chrome / "userContent.css", home.replace("{\n", "{\n" + variables, 1))
    # Earlier releases always forced session restore, even for a blank new tab.
    # Only retire the exact old file we wrote. Keep unrelated user preferences.
    prefs = profile / "user.js"
    legacy = ('user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);\n'
              'user_pref("browser.startup.page", 3);\n')
    if prefs.exists() and prefs.read_text() == legacy:
        prefs.write_text("")
    # Set the new-tab shortcut preference once. Firefox saves it to
    # prefs.js and the user can turn shortcuts on again in Home settings.
    first = ('user_pref("browser.newtabpage.activity-stream.feeds.topsites", false);\n'
             if not (profile / "prefs.js").exists() else "")
    managed_block(prefs, first +
        'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);\n'
        'user_pref("browser.aboutwelcome.enabled", false);\n'
        # Mark only the one-time branded restore tip as seen. Keep History and crash recovery.
        'user_pref("browser.startup.couldRestoreSession.count", 2);\n'
        'user_pref("browser.newtabpage.activity-stream.showSponsoredTopSites", false);\n'
        'user_pref("browser.shell.checkDefaultBrowser", false);\n'
        'user_pref("browser.startup.page", 1);\n'
        'user_pref("browser.startup.homepage", "about:home");\n')
    os.execvp("firefox", ["firefox", "--profile", str(profile)] + ([url] if url else []))


def flatpak_ids():
    # Flatpak exports symlinks. Never follow arbitrary desktop links or parse their Exec fields.
    root = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "flatpak/app"
    return {key for key in FLATPAKS if (root / key / "current/active/metadata").is_file()}


def release_feed():
    request = Request(FEED, headers={"User-Agent": "maplOS-System-Update",
                                     "Accept": "application/vnd.github+json"})
    with urlopen(request, timeout=15) as response:
        data = response.read(4 * 1024**2 + 1)
        if len(data) > 4 * 1024**2 or not response.geturl().startswith("https://"):
            raise ValueError
        entries = json.loads(data)
    if not isinstance(entries, list) or not all(
        isinstance(item, dict) and isinstance(item.get("tag_name"), str) for item in entries
    ):
        raise ValueError
    return entries


def check_updates(channel, current):
    from updates import COSIGN, PUBLIC_KEY, offer

    tag = None
    try:
        releases = release_feed()
        tag = latest(releases, channel, current)
        if not tag:
            return "No newer matching release found on GitHub."
        release = next(item for item in releases if item["tag_name"] == tag)
        manifest = f"maplOS-update-{os.uname().machine}.json"
        assets = {asset["name"] for asset in release["assets"]}
        signature = manifest + (".sig" if PUBLIC_KEY.is_file() else ".sigstore.json")
        if not {manifest, signature} <= assets:
            return f"GitHub lists {tag}. No signed update is published for this device. See the release notes for manual upgrade options."
        if not (PUBLIC_KEY.is_file() or COSIGN.is_file()) or not Path("/run/ostree-booted").exists():
            return f"GitHub lists {tag}. This system has no configured update trust or active deployment."
        return json.dumps(offer(tag, channel, current))
    except HTTPError as error:
        if error.code == 429 or (error.code == 403 and error.headers.get("X-RateLimit-Remaining") == "0"):
            return "GitHub’s request limit was reached. Try again later."
        return f"GitHub returned HTTP {error.code}. Try again later."
    except (OSError, HTTPException) as error:
        reason = error.reason if isinstance(error, URLError) else error
        if isinstance(reason, socket.gaierror):
            return "Could not resolve GitHub’s address. Check DNS and your connection."
        if isinstance(reason, ssl.SSLError):
            return "Could not verify GitHub’s secure connection. Check the system date and time."
        if isinstance(reason, TimeoutError):
            return "GitHub did not respond in time. Check your connection and try again."
        return "Could not reach GitHub. Check your network connection and try again."
    except (KeyError, ValueError, TypeError, subprocess.SubprocessError):
        if tag:
            return f"GitHub lists {tag}. A signed update could not be verified for this device."
        return "GitHub returned an unreadable release list. Try again later."


def work(action, key):
    if action in ("restart", "poweroff") and not key:
        if os.getenv("MAPL_REMOTE_SESSION") == "1":
            raise PermissionError("Use the local desktop for host power controls.")
        # Let logind check inhibitors, other sessions and polkit authorization.
        method = "Reboot" if action == "restart" else "PowerOff"
        subprocess.run(
            ["/usr/bin/busctl", "--system", "--allow-interactive-authorization=yes",
             "--timeout=90s", "call", "org.freedesktop.login1", "/org/freedesktop/login1",
             "org.freedesktop.login1.Manager", method, "b", "true"],
            check=True, timeout=95,
        )
        return "Restart requested." if action == "restart" else "Power off requested."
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
    if action == "android-desktop":
        from android import desktop
        return desktop(key)
    if action == "android":
        from android import launch

        return launch(key, lambda message: print(message, flush=True))
    if action == "check":
        channel, current = key.split("/", 1)
        return check_updates(int(channel), current)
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
        if sys.argv[1] == "browser":
            import configparser
            prefs = configparser.ConfigParser(interpolation=None)
            prefs.read(Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "MapleOS/shell.ini")
            browser(prefs.getboolean("Hub", "light", fallback=False), sys.argv[2] if len(sys.argv) == 3 else None)
        else:
            print(work(*sys.argv[1:]))
    except Exception:
        sys.exit(1)

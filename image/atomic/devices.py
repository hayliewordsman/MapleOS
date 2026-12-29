"""Probe only the live session. Commands run off the UI thread without elevation."""

import json
import os
import platform
import pwd
import shutil
from pathlib import Path
import re
import subprocess
import sys


def run(*args):
    try:
        return subprocess.run(
            args, check=True, capture_output=True, text=True, timeout=2,
            env=dict(os.environ, LC_ALL="C")
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def compute_board(path=Path("/sys/firmware/devicetree/base/compatible")):
    """Match the upstream Max board specifically, including on a touch display."""
    try:
        ids = path.read_bytes().split(b"\0")
    except OSError:
        return False
    return b"xunlong,orangepi-5-max" in ids and b"rockchip,rk3588" in ids


def system_info():
    """Read only local facts. Detecting a launcher must never run it."""
    info = {
        "atomic": Path("/run/ostree-booted").exists(),
        "waydroid": bool(shutil.which("waydroid")),
        "wine": bool(shutil.which("wine") or shutil.which("wine64")),
    }
    if compute_board():
        info["board"] = "Orange Pi 5 Max · RK3588"
    try:
        info["account"] = pwd.getpwuid(os.getuid()).pw_name
        usage = shutil.disk_usage(Path.home())
        info.update(free=usage.free, total=usage.total)
    except (OSError, KeyError, RuntimeError):
        pass
    try:
        release = platform.freedesktop_os_release()
        base = release.get("PRETTY_NAME", "Linux")
        if release.get("ID") == "fedora" and release.get("VERSION_ID"):
            base = f"Fedora Linux {release['VERSION_ID']}"
    except OSError:
        base = "Linux"
    return {"baseOS": base, "system": info}


def deployments(raw):
    """Return display labels only. Never infer trust or upgrade eligibility from a tag."""
    try:
        status = json.loads(raw)["status"]
        result = {}
        for slot in ("booted", "staged", "rollback"):
            image = (status.get(slot) or {}).get("image") or {}
            digest = image.get("imageDigest", "")
            version = image.get("version") or ""
            if re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
                result[slot] = (str(version)[:50] + " · " if version else "") + digest[7:19]
        return result
    except (ValueError, TypeError, KeyError, AttributeError):
        return {}


def snapshot():
    result = {}
    wifi = run("nmcli", "radio", "wifi")
    if wifi in ("enabled", "disabled"):
        result["wifi"] = wifi == "enabled"
    devices = run("nmcli", "-t", "-f", "TYPE,STATE", "device")
    if devices:
        connected = set(devices.splitlines())
        result["network"] = next((kind for kind in ("wifi","ethernet")
                                  if kind + ":connected" in connected), "offline")
    if result.get("network") == "offline":
        from ethernet import offline_link
        link = offline_link()
        if link:
            result["offlineEthernet"] = link
    power = re.search(r"Powered: (yes|no)", run("bluetoothctl", "show") or "")
    if power:
        result["bluetooth"] = power[1] == "yes"
    sound = run("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@") or ""
    level = re.search(r"Volume: (\d+(?:\.\d+)?)", sound)
    if level:
        result["volume"] = round(100 * float(level[1]))
        result["muted"] = "[MUTED]" in sound
    value = run("brightnessctl", "-c", "backlight", "get")
    maximum = run("brightnessctl", "-c", "backlight", "max")
    if value and value.isdigit() and maximum and maximum.isdigit() and int(maximum):
        result["brightness"] = round(100 * int(value) / int(maximum))
    for path in Path("/sys/class/power_supply").glob("*/capacity"):
        try:
            if (path.parent / "type").read_text().strip() != "Battery":
                continue
            scope = path.parent / "scope"
            if scope.is_file() and scope.read_text().strip() == "Device":
                continue
            present = path.parent / "present"
            if present.is_file() and present.read_text().strip() != "1":
                continue
            capacity = int(path.read_text())
            if 0 <= capacity <= 100:
                result["battery"] = capacity
                break
        except (OSError, ValueError):
            continue
    return result


def apply(key, value):
    if key in ("wifi", "bluetooth"):
        base = ("nmcli", "radio", "wifi") if key == "wifi" else ("bluetoothctl", "power")
        return run(*base, "on" if value else "off")
    if key == "volume":
        return run("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{max(0, min(value, 100))}%")
    if key == "muted":
        return run("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if value else "0")
    if key == "brightness":
        return run("brightnessctl", "-c", "backlight", "set", f"{max(5, min(value, 100))}%")
    return None


if __name__ == "__main__":
    failed = len(sys.argv) == 3 and apply(sys.argv[1], int(sys.argv[2])) is None
    data = {**system_info(), **snapshot()}
    if data["system"]["atomic"]:
        raw = run("bootc","status","--json")
        data["deployments"] = deployments(raw)
        try:
            state = json.loads(raw)["status"] if raw else {}
            if not state.get("staged") and not state.get("rollbackQueued"):
                data["recovery"] = json.loads(Path("/run/maplos-recovery.json").read_text())
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            pass
    if failed:
        data["error"] = "Change failed. Check device permissions."
    print(json.dumps(data))

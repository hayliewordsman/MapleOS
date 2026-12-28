#!/usr/bin/python3 -I
"""Administrator-only operations. No caller-supplied command, file or image reference."""

import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys

STABLE = Path("/var/lib/maplos-recovery/stable.json")
REPORT = Path("/run/maplos-recovery.json")
QUEUED = Path("/run/maplos-rollback-queued")
BOOTC = "/usr/bin/bootc"
OSTREE = "/usr/bin/ostree"
STYLE = Path("/usr/share/mapleos/MapleUI/Style.qml")


def run(*args):
    return subprocess.check_output(
        args, timeout=90, text=True, env={"PATH": "/usr/sbin:/usr/bin", "LC_ALL": "C"}
    )


def current():
    return json.loads(run(BOOTC, "status", "--json"))["status"]


def digest(entry):
    if not entry or entry.get("incompatible"):
        return None
    value = (entry.get("image") or {}).get("imageDigest", "")
    return value if isinstance(value, str) and re.fullmatch("sha256:[0-9a-f]{64}", value) else None


def stable_version(version):
    return bool(isinstance(version, str) and re.fullmatch(r"[1-9][0-9]*\.[0-9]+\.[0-9]+", version))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".new")
    tmp.write_text(json.dumps(data))
    tmp.chmod(0o644)
    tmp.replace(path)


def locate(saved):
    import gi

    gi.require_version("OSTree", "1.0")
    from gi.repository import OSTree

    root = OSTree.Sysroot.new_default()
    root.load(None)
    for index, deployment in enumerate(root.get_deployments()):
        if (
            deployment.get_osname() == saved["stateroot"]
            and deployment.get_csum() == saved["checksum"]
            and deployment.get_deployserial() == saved["deploySerial"]
            and deployment.is_pinned()
        ):
            return index
    return None


def remember(status, version):
    running = status["booted"]
    slot = running.get("ostree")
    if (
        not stable_version(version)
        or not slot
        or not digest(running)
        or status.get("staged")
        or status.get("rollbackQueued")
    ):
        return
    if not running.get("pinned"):
        run(OSTREE, "admin", "pin", "booted")
    if locate(slot) is None:
        raise ValueError
    write(STABLE, dict(version=version, digest=digest(running), slot=slot))


def targets(status):
    running = digest(status.get("booted"))
    if not running or status.get("staged") or status.get("rollbackQueued") or QUEUED.exists():
        return {}
    result = {}
    previous = digest(status.get("rollback"))
    if previous and previous != running:
        result["previous"] = dict(digest=previous)
    if STABLE.exists():
        record = json.loads(STABLE.read_text())
        slot = record["slot"]
        live = status["booted"].get("ostree") or {}
        if (
            stable_version(record["version"])
            and record["digest"] != running
            and slot["stateroot"] == live.get("stateroot")
            and locate(slot) is not None
        ):
            result["stable"] = dict(digest=record["digest"], version=record["version"])
    return result


def rollback(kind, expected):
    status = current()
    options = targets(status)
    if kind not in options or options[kind]["digest"] != expected:
        raise ValueError("Recovery target changed")
    if kind == "previous" or digest(status.get("rollback")) == expected:
        run(BOOTC, "rollback")
    elif kind == "stable":
        record = json.loads(STABLE.read_text())
        index = locate(record["slot"])
        if index is None or record["digest"] != expected:
            raise ValueError
        run(OSTREE, "admin", "set-default", str(index))
    else:
        raise ValueError
    QUEUED.touch()
    write(REPORT, {})


def android():
    if not all(
        Path("/usr/share/waydroid-extra/images", name).is_file() for name in ("system.img", "vendor.img")
    ):
        raise ValueError
    state = Path("/var/lib/waydroid")
    # Waydroid writes the config before it creates the rootfs. Retry an
    # interrupted setup without forcing a reset or removing Android data.
    if not (state / "waydroid.cfg").is_file() or not (state / "rootfs").is_dir():
        try:
            run("/usr/bin/waydroid", "init")
        except (OSError, subprocess.SubprocessError) as error:
            raise SystemExit(20) from error
        if not (state / "rootfs").is_dir():
            raise SystemExit(20)
    try:
        run("/usr/bin/systemctl", "start", "waydroid-container.service")
    except (OSError, subprocess.SubprocessError) as error:
        raise SystemExit(21) from error


if __name__ == "__main__":
    if os.geteuid() != 0:
        raise SystemExit(1)
    with open("/run/maplos-admin.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        args = sys.argv[1:]
        if args == ["android"]:
            android()
        elif len(args) == 4 and args[0] == "stage" and args[1] in ("0", "1", "2"):
            sys.path.insert(0, "/usr/share/mapleos")
            from updates import stage

            running = re.search(r'property string version: "([^"]+)"', STYLE.read_text())[1]
            stage(*args[1:], running, current, QUEUED)
            write(REPORT, {})
        elif args == ["record"]:
            status = current()
            version = re.search(r'property string version: "([^"]+)"', STYLE.read_text())[1]
            remember(status, version)
            write(REPORT, targets(status))
        elif len(args) == 3 and args[0] == "rollback":
            rollback(args[1], args[2])
        else:
            raise SystemExit(2)

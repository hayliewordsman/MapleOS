"""Live Waydroid test. Requires two installed apps and a dedicated test session."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
from tasks import records


def run(*args):
    return subprocess.run(
        args, text=True, capture_output=True, timeout=25, check=True
    ).stdout.strip()


def prerequisites():
    errors = []
    for tool in ("waydroid", "swaymsg"):
        if not shutil.which(tool):
            errors.append(f"missing {tool}")
    if not (
        list(Path("/dev").glob("*binder*"))
        or Path("/sys/module/binder_linux").exists()
        or "binder" in Path("/proc/filesystems").read_text()
    ):
        errors.append("no Android Binder devices, module or BinderFS")
    if errors:
        raise RuntimeError(", ".join(errors))
    if not re.search(r"Session:\s*RUNNING", run("waydroid", "status")):
        raise RuntimeError("start a Waydroid session first")
    if run("waydroid", "prop", "get", "persist.waydroid.multi_windows").lower() not in (
        "true",
        "1",
    ):
        raise RuntimeError("enable Waydroid multi-window mode and restart the session")


def clients():
    tree = json.loads(run("swaymsg", "-r", "-t", "get_tree"))
    return list(records(tree, -1))


def match(row, package):
    return row["key"] in {package, "waydroid." + package, "waydroid-" + package}


def wait_window(package, previous, focus=False):
    for _ in range(100):
        for row in clients():
            if (
                match(row, package)
                and row["id"] not in previous
                and row["visible"]
                and (not focus or row["focused"])
            ):
                return row["id"]
        time.sleep(0.15)
    raise RuntimeError(
        f"No distinct visible window for {package}. Check the app ID and ABI."
    )


def test(packages):
    before = clients()
    if not any(row["title"] == "Maple Notes" and row["visible"] for row in before):
        raise RuntimeError("open Notes on the Maple desktop first")
    if any(match(row, pkg) for pkg in packages for row in before):
        raise RuntimeError("close both test apps before the run")
    existing = {row["id"] for row in before}
    opened = {}
    for package in packages:
        run("waydroid", "app", "launch", package)
        ident = wait_window(package, existing)
        opened[package] = ident
        existing.add(ident)
    for package, ident in opened.items():
        run("swaymsg", "-q", f"[con_id={ident}] focus")
        if wait_window(package, set(), True) != ident:
            raise RuntimeError("focus changed the window identity")
    visible = [r for r in clients() if r["visible"]]
    if not (
        set(opened.values()) <= {r["id"] for r in visible}
        and any(r["title"] == "Maple Notes" for r in visible)
    ):
        raise RuntimeError("Notes and both Android apps must remain visible together")
    print("PASS two Android windows alongside Notes, independent focus", opened)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packages", nargs="*")
    args = parser.parse_args()
    try:
        prerequisites()
        if (
            len(set(args.packages)) != 2
            or len(args.packages) != 2
            or not all(
                re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(?:[.][A-Za-z0-9_]+)+", p)
                for p in args.packages
            )
        ):
            parser.error("specify two different installed Android package names")
        test(args.packages)
    except (RuntimeError, subprocess.SubprocessError, OSError) as exc:
        sys.exit(f"Android test incomplete: {exc}")

"""Start the bundled runtime only when the user chooses a store in App Market."""

from pathlib import Path
import subprocess
import time

STORES = {"org.fdroid.fdroid": "F-Droid", "com.aurora.store": "Aurora Store"}
BASE = Path("/usr/share/mapleos/android")
WAYDROID = "/usr/bin/waydroid"
ADMIN = "/usr/libexec/maplos-admin"


def bundle_issue(package):
    """Check local installation files only. Binder and graphics need a running session."""
    if package not in STORES:
        raise ValueError
    if not Path(WAYDROID).is_file():
        return "Waydroid isn’t installed"
    if not Path(ADMIN).is_file():
        return "Android setup helper is missing"
    for name in ("system", "vendor"):
        if not Path(f"/usr/share/waydroid-extra/images/{name}.img").is_file():
            return f"Android {name} image is missing"
    if not (BASE / f"{package}.apk").is_file():
        return f"{STORES[package]} installer is missing"
    return ""


def run(*args):
    return subprocess.check_output([WAYDROID, *args], text=True, stderr=subprocess.STDOUT, timeout=30)


def wait_for_apps(target=None):
    for _ in range(45):
        try:
            listing = run("app", "list")
            packages = {
                line.removeprefix("packageName: ").strip()
                for line in listing.splitlines()
                if line.startswith("packageName: ")
            }
            if packages and (not target or target in packages):
                return packages
        except subprocess.CalledProcessError:
            pass
        time.sleep(1)
    raise TimeoutError


def launch(package):
    issue = bundle_issue(package)
    if issue:
        return issue
    try:
        if subprocess.run(
            ["/usr/bin/systemctl", "is-active", "--quiet", "waydroid-container.service"]
        ).returncode:
            subprocess.run(["/usr/bin/pkexec", ADMIN, "android"], check=True, timeout=180)
        status = run("status")
        if not any(line.split() == ["Session:", "RUNNING"] for line in status.splitlines()):
            subprocess.Popen(
                [WAYDROID, "session", "start"],
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        packages = wait_for_apps()
        if package not in packages:
            run("app", "install", str(BASE / f"{package}.apk"))
            wait_for_apps(package)
        run("app", "launch", package)
        return f"Requested {STORES[package]} in Waydroid."
    except (OSError, subprocess.SubprocessError):
        return "Android could not start. Check administrator access, Binder and graphics support."

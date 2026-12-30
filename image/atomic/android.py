"""Start the bundled runtime only when the user chooses a store in App Market."""

from pathlib import Path
import os
import subprocess
import time

STORES = {"org.fdroid.fdroid": "F-Droid", "com.aurora.store": "Aurora Store"}
BASE = Path("/usr/share/mapleos/android")
WAYDROID = "/usr/bin/waydroid"
ADMIN = "/usr/libexec/maplos-admin"


def bundle_issue(package):
    """Check local installation files only. Binder and graphics need a running session."""
    if os.getenv("MAPL_REMOTE_SESSION") == "1":
        return "Android stores are available on the local desktop only."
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


def binder_available():
    # Do not reject a VM just because it lacks hardware graphics. Waydroid
    # selects SwiftShader when there is no usable render node.
    if Path("/dev/binder").exists() or Path("/dev/anbox-binder").exists():
        return True
    try:
        if "binder" in Path("/proc/filesystems").read_text().split():
            return True
        modules = Path("/usr/lib/modules") / os.uname().release
        listing = (modules / "modules.dep").read_text() + (modules / "modules.builtin").read_text()
        return any(driver in listing for driver in ("binder_linux.ko", "rust_binder.ko"))
    except OSError:
        return True  # Inconclusive. Let Waydroid probe its drivers.


def wait_for_apps(target=None, process=None):
    for _ in range(45):
        if process is not None and process.poll() not in (None, 0):
            raise ChildProcessError
        try:
            listing = run("app", "list")
            packages = {
                line.strip().partition(":")[2].strip()
                for line in listing.splitlines()
                if line.strip().startswith("packageName:")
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
    stage = "check the Android service"
    try:
        if subprocess.run(
            ["/usr/bin/systemctl", "is-active", "--quiet", "waydroid-container.service"]
        ).returncode:
            if not binder_available():
                return "This kernel lacks Android Binder support. Sign-in cannot fix this. Check the installed kernel modules."
            stage = "authorise Android setup"
            approval = subprocess.run(["/usr/bin/pkexec", ADMIN, "android"], timeout=240)
            if approval.returncode:
                return {
                    126: "Android setup cancelled.",
                    127: "Administrator approval was denied or unavailable. Use an administrator account.",
                    20: "Waydroid could not initialise Android. Check free space and the Waydroid log.",
                    21: "The Android container service failed to start. Check the system journal for waydroid-container.",
                }.get(approval.returncode, "Android setup failed. Check the Waydroid log and try again.")
        stage = "read the Android session status"
        status = run("status")
        process = None
        if not any(line.split() == ["Session:", "RUNNING"] for line in status.splitlines()):
            stage = "start the Android session"
            process = subprocess.Popen(
                [WAYDROID, "session", "start"],
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        stage = "connect to Android apps"
        packages = wait_for_apps(process=process)
        if package not in packages:
            stage = "install " + STORES[package]
            run("app", "install", str(BASE / f"{package}.apk"))
            wait_for_apps(package)
        stage = "launch " + STORES[package]
        run("app", "launch", package)
        return f"Requested {STORES[package]} in Waydroid."
    except ChildProcessError:
        return "Waydroid exited during session startup. Check the Waydroid log for display or container errors."
    except (TimeoutError, subprocess.TimeoutExpired):
        return f"Timed out trying to {stage}. Check the Waydroid log before retrying."
    except (OSError, subprocess.SubprocessError):
        return f"Could not {stage}. Check the Waydroid log."

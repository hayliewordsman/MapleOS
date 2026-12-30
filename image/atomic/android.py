"""Start the bundled runtime only when the user chooses a store in App Market."""

import json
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


def run(*args, timeout=30):
    return subprocess.check_output([WAYDROID, *args], text=True, stderr=subprocess.STDOUT, timeout=timeout)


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
    # Even the first app-list call can time out during a software-rendered boot.
    # Bound the whole wait instead of starting a new 30-second timeout per poll.
    deadline = time.monotonic() + (150 if process is not None else 60)
    while (remaining := deadline - time.monotonic()) > 0:
        if process is not None and process.poll() not in (None, 0):
            raise ChildProcessError
        try:
            listing = run("app", "list", timeout=min(10, remaining))
            packages = {
                line.strip().partition(":")[2].strip()
                for line in listing.splitlines()
                if line.partition(":")[0].strip() == "packageName" and line.partition(":")[2].strip()
            }
            if packages and (not target or target in packages):
                return packages
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass
        time.sleep(2)
    raise TimeoutError


def session_state(status):
    # Status also contains the user's name, UID and IP. Only surface known states.
    fields = {}
    for line in status.splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields.get("Session"), fields.get("Container")


def stalled():
    try:
        session, container = session_state(run("status", timeout=8))
    except (OSError, subprocess.SubprocessError):
        return "Waydroid did not respond. Run waydroid status in Terminal."
    if session == "RUNNING" and container in ("FROZEN", "RUNNING"):
        state = "idle" if container == "FROZEN" else "running"
        return f"Android is {state}, but its app list took too long. Try Open again. If it repeats, run waydroid app list in Terminal."
    if session == "STOPPED":
        return "The Android session stopped. Run waydroid session start in a desktop Terminal to see the error."
    if container == "STOPPED":
        return "The Android container stopped. Check the waydroid-container service journal."
    return "Android did not finish starting. Run waydroid status in Terminal."


def window_result(package):
    from tasks import records

    name = STORES[package]
    if os.getenv("SWAYSOCK"):
        for _ in range(20):
            try:
                tree = json.loads(subprocess.check_output(
                    ["/usr/bin/swaymsg", "-rt", "get_tree"], timeout=2))
            except (OSError, subprocess.SubprocessError, ValueError):
                break
            keys = {package, "waydroid." + package, "waydroid-" + package}
            for row in records(tree, -1):
                if row["key"].lower() in keys:
                    if row["visible"] and not row["hidden"]:
                        return name + " opened."
                    return name + " is open. Select it in Overview."
            time.sleep(.5)
    return f"Requested {name}, but no separate window was detected. Check Overview or retry inside Android."


def desktop(package):
    # Only offer the fallback for a local, already-running Android session.
    if package not in STORES:
        raise ValueError
    if os.getenv("MAPL_REMOTE_SESSION") == "1":
        return "Use the local desktop for Android."
    try:
        if session_state(run("status"))[0] != "RUNNING":
            return "Open a store to start Android first."
        run("show-full-ui")
        # A cold VM may only expose the Android home surface. Repeat the
        # selected launch there without resetting the session or reinstalling.
        time.sleep(2)
        result = run("app", "launch", package)
        if "Failed to access IPlatform" in result or "session is stopped" in result:
            return "Android is still starting. Try Open again."
        return f"Check the Waydroid window in Overview for {STORES[package]}."

    except (OSError, subprocess.SubprocessError):
        return "Could not open Android. Run waydroid show-full-ui in Terminal for details."


def launch(package, progress=lambda message: None):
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
            approval = subprocess.run(["/usr/bin/pkexec", ADMIN, "android"], timeout=240, stdout=subprocess.DEVNULL)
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
        session, container = session_state(status)
        if session != "RUNNING":
            progress("Waiting for Android to start. First launch can take up to 2½ minutes…")
            stage = "start the Android session"
            process = subprocess.Popen(
                [WAYDROID, "session", "start"],
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            # Waydroid app list automatically unfreezes an idle container.
            progress("Waking Android…" if container == "FROZEN" else "Checking Android apps…")
        try:
            packages = wait_for_apps(process=process)
        except TimeoutError:
            return stalled()
        if package not in packages:
            stage = "install " + STORES[package]
            progress("Installing " + STORES[package] + "…")
            run("app", "install", str(BASE / f"{package}.apk"))
            wait_for_apps(package)
        stage = "launch " + STORES[package]
        progress("Opening " + STORES[package] + "…")
        output = run("app", "launch", package)
        if "Failed to access IPlatform" in output or "session is stopped" in output:
            return "Android is still starting. Try Open again."
        return window_result(package)
    except ChildProcessError:
        return "Waydroid exited during session startup. Check the Waydroid log for display or container errors."
    except (TimeoutError, subprocess.TimeoutExpired):
        return f"Timed out trying to {stage}. Check the Waydroid log before retrying."
    except (OSError, subprocess.SubprocessError):
        return f"Could not {stage}. Check the Waydroid log."

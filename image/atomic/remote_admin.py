#!/usr/bin/python3 -I
"""Fixed operations for local administrator approval. No shell or custom unit names."""
import fcntl
import grp
import json
import os
from pathlib import Path
import pwd
import re
import subprocess
import sys

LIMIT = 3
SIZES = ("1280x720", "1600x900", "1920x1080")
CPU = (50, 100, 150, 200)
MEMORY = (1024, 1536, 2048, 3072, 4096)
NAME = re.compile(r"[a-z][a-z0-9_-]{0,30}")
SESSION = "/usr/share/mapleos/remote_session.py"
CONTROL = "/usr/bin/systemctl"


def command(*args, data=None):
    return subprocess.run(args, input=data, text=True, capture_output=True, timeout=60,
        check=True, env={"PATH": "/usr/sbin:/usr/bin", "LANG": "C.UTF-8"}).stdout


def local_users():
    # Restrict management to regular local login accounts with unique UIDs.
    accounts = {}
    for entry in Path("/etc/passwd").read_text().splitlines():
        name, _, uid, gid, _, home, shell = entry.split(":")
        if not (NAME.fullmatch(name) and 1000 <= int(uid) < 60000
                and home in ("/home/"+name, "/var/home/"+name)
                and shell not in ("", "/bin/false", "/usr/bin/false")
                and not shell.endswith("/nologin")):
            continue
        user = pwd.getpwnam(name)
        if user.pw_uid == int(uid) and pwd.getpwuid(int(uid)).pw_name == name:
            accounts[name] = user
    return accounts


def units():
    output = command(CONTROL, "list-units", "--plain", "--no-legend", "--no-pager",
                     "--state=active,activating,deactivating,reloading", "mapl-remote-*.service")
    return {int(uid) for uid in re.findall(r"^\s*mapl-remote-(\d+)\.service\s", output, re.M)}


def administrator(user):
    groups = os.getgrouplist(user.pw_name, user.pw_gid)
    return 0 in groups or grp.getgrnam("wheel").gr_gid in groups


def snapshot():
    active = units()
    return {"running": len(active), "limit": LIMIT,
            "ssh": bool(command(CONTROL, "show", "sshd.service", "-p", "ActiveState", "--value").strip() == "active"),
            "users": [dict(name=name, uid=user.pw_uid, admin=administrator(user),
                           web=user.pw_uid in active and command(CONTROL, "show",
                               f"mapl-remote-{user.pw_uid}.service", "-p", "Description",
                               "--value").strip().endswith(" with browser"),
                           running=user.pw_uid in active) for name, user in local_users().items()]}


def launch_args(user, size, cpu, memory, web):
    if (size not in SIZES or type(cpu) is not int or cpu not in CPU
            or type(memory) is not int or memory not in MEMORY or type(web) is not bool):
        raise ValueError("Choose a listed resolution and resource limits.")
    unit = "mapl-remote-" + str(user.pw_uid)
    return ["/usr/bin/systemd-run", "--quiet", "--collect", "--unit=" + unit,
            "--description=maplOS remote desktop" + (" with browser" if web else ""),
            "--uid=" + str(user.pw_uid), "--gid=" + str(user.pw_gid),
            "--service-type=notify", "--property=TimeoutStartSec=45",
            "--property=TimeoutStopSec=12", "--property=KillMode=control-group",
            "--property=RuntimeDirectory=" + unit, "--property=RuntimeDirectoryMode=0700",
            "--property=PrivateTmp=yes", "--property=NoNewPrivileges=yes",
            "--property=UMask=0077", "--property=TasksMax=768",
            f"--property=CPUQuota={cpu}%", f"--property=MemoryMax={memory}M",
            "--setenv=XDG_RUNTIME_DIR=/run/" + unit, "--working-directory=" + user.pw_dir,
            "/usr/bin/python3", "-I", SESSION, size, "web" if web else "viewer"]


def create(name, secret):
    if (not isinstance(secret, str) or not 12 <= len(secret) <= 128 or
            any(ch in secret for ch in "\r\n\x00:") or not secret.strip()):
        raise ValueError("Use 12–128 characters without colons or line breaks.")
    try:
        pwd.getpwnam(name)
    except KeyError:
        pass
    else:
        raise ValueError("That username is already taken.")
    if os.path.lexists("/home/" + name) or os.path.lexists("/var/home/" + name):
        raise ValueError("An existing home folder has that name.")
    command("/usr/sbin/useradd", "-m", "-U", "-s", "/bin/bash", name)
    try:
        command("/usr/sbin/chpasswd", data=name + ":" + secret + "\n")
    except (OSError, subprocess.SubprocessError):
        raise ValueError("Account created but password setup failed. Use sudo passwd for this user.") from None
    return "Standard account created. Desktop stopped. SSH follows your server settings."


def change(action, name, values):
    if not isinstance(name, str) or not NAME.fullmatch(name) or not isinstance(values, list):
        raise ValueError("Use a lowercase username beginning with a letter.")
    if action == "create" and len(values) == 1:
        return create(name, values[0])
    user = local_users().get(name)
    if not user:
        raise ValueError("Choose a local account.")
    uid = user.pw_uid
    active = units()
    if action == "stop" and not values and uid in active:
        command(CONTROL, "stop", f"mapl-remote-{uid}.service")
        return "Remote desktop stopped."
    if action != "start" or len(values) != 4 or uid in active:
        raise ValueError("Check the session status and try again.")
    if len(active) >= LIMIT:
        raise ValueError("Three desktops are already running. Stop one before starting another.")
    if administrator(user):
        raise ValueError("Use a separate standard account for remote testing.")
    sessions = command("/usr/bin/loginctl", "show-user", str(uid), "--property=Display", "--value") if Path(f"/run/systemd/users/{uid}").exists() else ""
    if sessions.strip():
        raise ValueError("Sign this user out of the local desktop first.")
    command(*launch_args(user, *values))
    return "Desktop ready. Connect through the user’s private SSH tunnel."


def main():
    if sys.argv[1:] == ["status"]:
        print(json.dumps(snapshot()))
        return
    if os.geteuid() != 0 or len(sys.argv) != 3:
        raise SystemExit(1)
    with open("/run/mapl-remote.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            values = json.loads(sys.stdin.buffer.read(2048))
        except (ValueError, UnicodeError):
            raise SystemExit(2)
        print(change(sys.argv[1], sys.argv[2], values))


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        print(str(exc))
        raise SystemExit(2)
    except (OSError, KeyError, subprocess.SubprocessError):
        print("Could not complete the operation. Check the system journal.")
        raise SystemExit(3)

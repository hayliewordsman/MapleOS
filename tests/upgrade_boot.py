"""Test remote desktops on a disposable x86-64 Beta 6 VM with no network."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from installed_boot import EVIDENCE, greeter_text, install, password_prompt, shot, type_line, vm


CHECK = r"""#!/bin/bash
set -euo pipefail
exec >/dev/ttyS0 2>&1
trap 'echo FAIL at line $LINENO; journalctl -b --no-pager -u "mapl-remote-*" -n 100; journalctl -b --no-pager -g "avc:.*denied" -n 20 || true' ERR
style=/usr/share/mapleos/MapleUI/Style.qml
grep 'property string version:' "$style"
grep -qF '1.0.0-beta.6"' "$style"
systemctl status systemd-vconsole-setup --no-pager || true
getenforce
command -v dbus-run-session || echo missing-dbus-run-session
rpm -q dbus-daemon dbus-broker dbus-tools wayvnc || true
ls -lZ /usr/share/mapleos/start-session /usr/libexec/mapl-sway || true
admin=/usr/libexec/mapl-remote-admin
runuser -u maplqa -- "$admin" status
python3 -c 'import json, secrets; print(json.dumps([secrets.token_hex(16)]))' | "$admin" create birch
echo '["1280x720",100,1536,true]' | "$admin" start birch
sleep 5
runuser -u maplqa -- "$admin" status
dir=/run/mapl-remote-$(id -u birch)
runuser -u birch -- python3 /mnt/probe.py "$dir"
echo '[]' | "$admin" stop birch
test ! -e "$dir"
echo PASSED-LOCAL
systemctl poweroff
"""


def command(send, line):
    for c in line:
        key = {' ': 'spc', '/': 'slash', '-': 'minus'}.get(c, c)
        send("sendkey " + key)
        time.sleep(.14)
    send("sendkey ret")


def console(base, name, password):
    options = ["-boot", "c", "-drive", f"file={base}/qa.iso,format=raw,if=virtio,readonly=on"]
    with vm(base, name, options, network=name == "stage") as (guest, send):
        for _ in range(60):
            time.sleep(3)
            screen = shot(send, base, name)
            if "username" in greeter_text(name):
                print("PASS graphical sign-in during", name, flush=True)
                break

        else:
            raise AssertionError("No greeter")
        send("sendkey ctrl-alt-f3")
        for _ in range(12):
            time.sleep(2)
            if "login:" in shot(send, base, name+"-console"):
                break
        else:
            raise AssertionError("No console")
        type_line(send, "maplqa")
        time.sleep(2)
        shot(send, base, name+"-prompt")
        assert password_prompt(EVIDENCE / (name+"-prompt.png"))
        type_line(send, password)
        time.sleep(4)
        command(send, "sudo mount /dev/vdb /mnt")
        time.sleep(2)
        text = shot(send, base, name+"-admin")
        if not re.search(r"pass[wu]ord for map", text):
            raise AssertionError("No administrator prompt")
        type_line(send, password)
        time.sleep(2)
        command(send, "sudo bash /mnt/check")
        for _ in range(90):
            time.sleep(3)
            log = (base / (name + ".log")).read_text(errors="replace")
            if "FAIL at" in log or guest.poll() is not None:
                break
            if _ in (3, 15, 60):
                shot(send, base, name+"-running")
            if _ == 15 and "property string version" not in log:
                break
        print(log[-18000:], flush=True)
        assert "PASSED-"+name.upper() in log and guest.returncode == 0


def upgrade(base, old):
    EVIDENCE.mkdir(exist_ok=True)
    password = install(old, base)
    check = base / "check"
    check.write_text(CHECK)
    probe = Path(__file__).with_name("remote_wire.py")
    subprocess.run(["xorriso", "-as", "mkisofs", "-R", "-o",
                    base / "qa.iso", "-graft-points", "check="+str(check), "probe.py="+str(probe)], check=True)
    console(base, "local", password)
    print("PASS private remote desktop lifecycle on installed media")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        upgrade(Path(folder), Path(sys.argv[1]).resolve())

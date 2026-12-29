"""Check console setup on a disposable Beta 4 installation."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from installed_boot import EVIDENCE, greeter_text, install, password_prompt, shot, type_line, vm


CHECK = r"""#!/bin/bash
exec > >(sudo -n tee /dev/ttyS0) 2>&1
set -euo pipefail
trap 'echo FAIL at line $LINENO' ERR
grep 'property string version' /usr/share/mapleos/MapleUI/Style.qml
cd /mnt
nmcli device
nmcli general permissions
ip route
if test -f ~/tested; then
    nmcli -t -f NAME connection show --active | grep '^mapl Ethernet '
    ip route | grep 'default via 10.0.2.2'
    getent ahostsv4 api.github.com
    echo PASSED-REBOOT
    sudo -n systemctl poweroff
else
    dev=$(ip route show default | awk 'NR==1 {print $5}')
    test -n "$dev"
    nmcli device disconnect "$dev"
    sleep 3
    nmcli device
    python3 -B - <<'GUEST'
import ethernet
name = ethernet.offline_link()
print("Detected", name, flush=True)
assert name
message = ethernet.connect(name, "10.0.2.15", "255.255.248.0", "10.0.2.2", "10.0.2.3")
print(message)
assert "Ethernet saved" in message
GUEST
    nmcli device
    touch ~/tested
    echo PASSED-STAGE
    sudo -n systemctl reboot
fi
"""

def command(send, line):
    for c in line:
        key = {' ': 'spc', '/': 'slash', '-': 'minus'}.get(c, c)
        send("sendkey " + key)
        time.sleep(.14)
    send("sendkey ret")


def console(base, name, password):
    options = ["-boot", "c", "-drive", f"file={base}/qa.iso,format=raw,if=virtio,readonly=on"]
    with vm(base, name, options, network=True) as (guest, send):
        for _ in range(60):
            time.sleep(3)
            screen = shot(send, base, name)
            if "username" in greeter_text(name):
                print("PASS graphical sign-in after update", flush=True)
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
        command(send, "bash /mnt/check")
        for _ in range(1150):
            time.sleep(3)
            log = (base / (name + ".log")).read_text(errors="replace")
            if "FAIL at" in log or guest.poll() is not None:
                break
            if _ in (3, 15, 60):
                shot(send, base, name+"-running")
            if _ == 15 and "property string version" not in log:
                break
        print(log[-5200:], flush=True)
        assert "PASSED-"+name.upper() in log and guest.returncode == 0


def upgrade(base, old):
    EVIDENCE.mkdir(exist_ok=True)
    password = install(old, base)
    check = base / "check"
    check.write_text(CHECK)
    subprocess.run(["xorriso", "-as", "mkisofs", "-R", "-o",
                    base / "qa.iso", str(check), "image/atomic/ethernet.py"], check=True)
    console(base, "stage", password)
    console(base, "reboot", password)
    print("PASS unprivileged network configuration, resolution and persistence")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        upgrade(Path(folder), Path(sys.argv[1]).resolve())

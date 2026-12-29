"""Check console setup on a disposable Beta 4 installation."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from installed_boot import EVIDENCE, greeter_text, install, password_prompt, shot, type_line, vm


CHECK = r"""#!/bin/bash
exec >/dev/ttyS0 2>&1
grep 'property string version' /usr/share/mapleos/MapleUI/Style.qml
cat /etc/vconsole.conf
cat /proc/cmdline
rpm -q kbd kbd-misc kbd-legacy
find /usr/lib/kbd /usr/share/kbd -iname '*lat*term*' -o -name 'us.map*'
journalctl -b -u systemd-vconsole-setup --no-pager -n 18
systemctl restart systemd-vconsole-setup
systemctl is-active systemd-vconsole-setup
echo PASSED-REBOOT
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
    with vm(base, name, options) as (guest, send):
        for _ in range(60):
            time.sleep(3)
            screen = shot(send, base, name)
            if name == "reboot" and "username" in greeter_text(name):
                print("PASS graphical sign-in after update", flush=True)
                break
            if name == "stage" and "login:" in screen:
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
                    base / "qa.iso", str(check)], check=True)
    console(base, "reboot", password)
    print("PASS console diagnostic")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        upgrade(Path(folder), Path(sys.argv[1]).resolve())

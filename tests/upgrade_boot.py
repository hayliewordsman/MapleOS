"""Test Beta 6 to Beta 7 OTA with a disposable account, virtual disk and NAT."""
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
trap 'echo FAIL at line $LINENO' ERR
cd /mnt
bootc status
style=/usr/share/mapleos/MapleUI/Style.qml
grep 'property string version:' "$style"
if [[ -f /var/home/maplqa/persist ]]; then
    grep -qF '1.0.0-beta.7"' "$style"
    test -x /usr/bin/busctl
    test -s /usr/share/mapleos/MapleUI/icons/power.svg
    grep -q confirmPower /usr/share/mapleos/Preview.qml
    test -x /usr/libexec/mapl-remote-admin
    test -s /usr/share/mapleos/RemoteSettings.qml
    test -s /usr/share/mapleos/ethernet.py
    test -s /usr/share/mapleos/themes/browser.css
    systemctl status systemd-vconsole-setup --no-pager || true
    test -s /usr/share/mapleos/fontviewer.py
    test -s /usr/share/applications/org.mapl.Fonts.desktop
    grep -qx 'keep this' /var/home/maplqa/persist
    test "$(stat -c %U /var/home/maplqa/persist)" = maplqa
    bootc status --json | python3 -c 'import json,sys; s=json.load(sys.stdin)["status"]; assert s["booted"]["image"]["imageDigest"] == "sha256:890c318cf275c1a1e7a6859a5e650d09dc2a52e807fec9d723c72ff70bfcf08f" and s["rollback"] and not s["staged"]'
    echo PASSED-REBOOT
    systemctl poweroff
else
    grep -qF '1.0.0-beta.6"' "$style"
    runuser -u maplqa -- sh -c 'echo "keep this" > /var/home/maplqa/persist'
    df -h /var/tmp /sysroot
    # The unprivileged Settings check and privileged staging helper are both
    # the original versions installed from the public Beta 6 ISO.
    cd /usr/share/mapleos
    runuser -u maplqa -- python3 - <<'PYTHON' >/run/offer-token
import json, sys, time, urllib.request
from software import work
from updates import ASSETS, offer
tag = "v1.0.0-beta.7"
for _ in range(45):
    try:
        with urllib.request.urlopen(ASSETS + "/" + tag + "/maplOS-update-x86_64.json", timeout=10):
            break
    except OSError:
        time.sleep(45)
else:
    raise RuntimeError("No public update yet")
result = work("check", "1/1.0.0-beta.6")
print(result, file=sys.stderr)
data = json.loads(result)
assert data == offer(tag, 1, "1.0.0-beta.6")
assert data["digest"] == "sha256:890c318cf275c1a1e7a6859a5e650d09dc2a52e807fec9d723c72ff70bfcf08f"
print(data["token"])
PYTHON
    /usr/libexec/maplos-admin stage 1 v1.0.0-beta.7 "$(cat /run/offer-token)"
    bootc status
    echo PASSED-STAGE
    systemctl reboot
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
        for _ in range(1150):
            time.sleep(3)
            log = (base / (name + ".log")).read_text(errors="replace")
            if "FAIL at" in log or guest.poll() is not None:
                break
            if _ in (3, 15, 60):
                shot(send, base, name+"-running")
            if _ == 15 and "property string version" not in log:
                break
        print(log[-3500:], flush=True)
        assert "PASSED-"+name.upper() in log and guest.returncode == 0


def upgrade(base, old):
    EVIDENCE.mkdir(exist_ok=True)
    password = install(old, base)
    check = base / "check"
    check.write_text(CHECK)
    subprocess.run(["xorriso", "-as", "mkisofs", "-R", "-o",
                    base / "qa.iso", str(check)], check=True)
    console(base, "stage", password)
    console(base, "reboot", password)
    print("PASS upgrade preserves account, user file and rollback deployment")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        upgrade(Path(folder), Path(sys.argv[1]).resolve())

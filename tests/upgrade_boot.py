"""Test Beta 2 to Beta 3 with a disposable account, virtual disk and no network."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from installed_boot import EVIDENCE, install, password_prompt, shot, type_line, vm

ROOT = Path(__file__).resolve().parents[1]
CHECK = r"""#!/bin/bash
set -euo pipefail
exec >/dev/ttyS0 2>&1
trap 'echo FAIL at line $LINENO' ERR
cd /mnt
bootc status
style=/usr/share/mapleos/MapleUI/Style.qml
grep 'property string version:' "$style"
if [[ -f /var/home/maplqa/persist ]]; then
    grep -qF '1.0.0-beta.3"' "$style"
    test -s /usr/share/mapleos/fontviewer.py
    test -s /usr/share/applications/org.mapl.Fonts.desktop
    grep -qx 'keep this' /var/home/maplqa/persist
    test "$(stat -c %U /var/home/maplqa/persist)" = maplqa
    bootc status --json | python3 -c 'import json,sys; s=json.load(sys.stdin)["status"]; assert s["booted"] and s["rollback"] and not s["staged"]'
    echo PASSED-REBOOT
    systemctl poweroff
else
    grep -qF '1.0.0-beta.2"' "$style"
    runuser -u maplqa -- sh -c 'echo "keep this" > /var/home/maplqa/persist'
    df -h /var/tmp /sysroot
    if [[ -f /mnt/beta3.iso ]]; then
        python3 -I /mnt/upgrade-beta3.py "$(cat /mnt/digest)" --iso /mnt/beta3.iso
        bootc status
    else
        python3 -I -c 'import runpy; runpy.run_path("/mnt/upgrade-beta3.py")["available"]()'
    fi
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
    with vm(base, name, options) as (guest, send):
        for _ in range(60):
            time.sleep(3)
            if "login:" in shot(send, base, name):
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
        for _ in range(240):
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


def upgrade(base, old, new):
    EVIDENCE.mkdir(exist_ok=True)
    password = install(old, base)
    folder = base / "media"
    folder.mkdir()
    check = folder / "check"
    check.write_text(CHECK)
    helper = ROOT / "image/testing/upgrade-beta3.py"
    files = [str(check), str(helper)]
    if new:
        with new.open("rb") as data:
            digest = hashlib.file_digest(data, "sha256").hexdigest()
        (folder / "digest").write_text(digest)
        print("Upgrade ISO SHA-256", digest, flush=True)
        files.extend([str(folder / "digest"), "-graft-points", "beta3.iso=" + str(new)])
    subprocess.run(["xorriso", "-as", "mkisofs", "-iso-level", "3", "-R", "-o",
                    base / "qa.iso", *files], check=True)
    console(base, "stage", password)
    if new:
        console(base, "reboot", password)
        print("PASS upgrade preserves sign-in, user file and rollback deployment")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        upgrade(Path(folder), Path(sys.argv[1]).resolve(),
                Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None)

"""Disposable x86-64 VM only. Never pass physical devices or publish the test seed."""
import re
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from installer_ui import EVIDENCE, blank, run, shot, vm


def type_line(send, line):
    for key in line:
        send("sendkey " + key)
        time.sleep(.14)
    send("sendkey ret")


def password_prompt(png):
    # The 8px console font is easily misread at native resolution.
    enlarged = subprocess.check_output(["convert", png, "-negate", "-resize", "250%",
                                        "-bordercolor", "white", "-border", "20", "png:-"])
    text = subprocess.check_output(["tesseract", "stdin", "stdout", "--psm", "6"],
                                   input=enlarged, stderr=subprocess.DEVNULL).decode()
    return re.search(r"(?im)^\s*password\s*:\s*\Z", text) is not None


def install(iso, base, *, rehearsal=False):
    blank(base)
    # Test-only automatic answers are on a separate, temporary OEMDRV disk.
    # The real ISO must first pass the independent interactive VM test.
    password = secrets.token_hex(12)
    encrypted = subprocess.check_output(["openssl", "passwd", "-6", "-stdin"], input=password+"\n", text=True).strip()
    answers = base / "ks.cfg"
    answers.write_text(f"""graphical
lang en_US.UTF-8
keyboard us
timezone UTC
ostreecontainer --url=/run/install/repo/container --transport=oci
rootpw --lock
user --name=maplqa --groups=wheel --password={encrypted} --iscrypted
ignoredisk --only-use=vda
zerombr
clearpart --all --drives=vda
autopart --nohome --type=plain --fstype=ext4
poweroff
""")
    seed = base / "seed.iso"
    run("xorriso", "-as", "mkisofs", "-V", "OEMDRV", "-o", seed, answers)
    options = ["-cdrom", str(iso), "-boot", "d", "-drive",
               f"file={seed},format=raw,if=virtio,readonly=on"]
    with vm(base, "progress", options) as (guest, send):
        for _ in range(25):
            time.sleep(2)
            if "install" in shot(send, base, "seed-menu"):
                break
        send("sendkey ret")
        progress = False
        for _ in range(175):
            time.sleep(4)
            if guest.poll() is not None:
                break
            screen = shot(send, base, "installer")
            if "installation progress" in screen or "deploying" in screen:
                assert "fedora" not in screen, "Wrong product on progress screen"
                (EVIDENCE / "progress.png").write_bytes((EVIDENCE / "installer.png").read_bytes())
                progress = True
        if guest.poll() != 0 or not progress:
            raise AssertionError("Expected installation progress and power-off")
    with vm(base, "login", ["-boot", "c"]) as (_, send):
        for _ in range(65):
            time.sleep(3)
            screen = shot(send, base, "login")
            if "login:" in screen:
                break
        assert "login:" in screen and "mapl" in screen, screen[:180]
        if not rehearsal:
            assert "fedora login" not in screen, screen[:180]
        type_line(send, "maplqa")
        time.sleep(2)
        # Only type the disposable password when the console actually prompts for it.
        for _ in range(5):
            shot(send, base, "prompt")
            if password_prompt(EVIDENCE / "prompt.png"):
                break
            time.sleep(1)
        else:
            raise AssertionError("No password prompt")
        type_line(send, password)
        for _ in range(35):
            time.sleep(3)
            text = shot(send, base, "desktop")
            if "overview" in text and "hub" in text:
                print("PASS signed in to the desktop after offline installation")
                return
        raise AssertionError("No desktop after sign-in")


if __name__ == "__main__":
    iso = Path(sys.argv[1]).resolve()
    assert iso.is_file() and "," not in str(iso)
    EVIDENCE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        install(iso, Path(tmp), rehearsal="--beta1-payload" in sys.argv)

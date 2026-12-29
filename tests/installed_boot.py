"""Disposable x86-64 VM only. No seed disk or automatic answers."""
import re
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from installer_ui import EVIDENCE, check, shot, vm


def type_text(send, line):
    for key in line:
        send("sendkey " + key)
        time.sleep(.14)


def type_line(send, line):
    type_text(send, line)
    send("sendkey ret")


def password_prompt(png):
    # The 8px console font is easily misread at native resolution.
    # Older systems can log audit events beside the prompt. Isolate the
    # first nine 8px columns and a small margin before recognising the text.
    enlarged = subprocess.check_output([
        "convert", png, "-crop", "76x+0+0", "-negate", "-resize", "250%",
        "-bordercolor", "white", "-border", "20", "png:-"])
    text = subprocess.check_output(["tesseract", "stdin", "stdout", "--psm", "6"],
                                   input=enlarged, stderr=subprocess.DEVNULL).decode()
    return re.search(r"(?im)^\s*pass[wu]ord\s*:\s*$", text) is not None


def greeter_text(name):
    # Restrict OCR to the centred form. Dark text on a white background
    # separates the field label from the cursor, logo and input outline.
    data = subprocess.check_output([
        "convert", EVIDENCE / (name + ".png"), "-gravity", "center",
        "-crop", "520x420+0+0", "+repage", "-negate", "-resize", "200%",
        "-colorspace", "Gray", "-threshold", "53%", "png:-"])
    return subprocess.check_output(["tesseract", "stdin", "stdout", "--psm", "6"],
                                   input=data, stderr=subprocess.DEVNULL).decode().lower()


def desktop_checks(send, base):
    def expect(name, *words, missing=()):
        def matches(text):
            # OCR sometimes joins adjacent words, e.g. "All apps" → "Allapps".
            compact = "".join(text.split())
            return (all(word.replace(" ", "") in compact for word in words)
                    and not any(word.replace(" ", "") in compact for word in missing))

        for _ in range(12):
            time.sleep(1)
            text = shot(send, base, name)
            text += subprocess.check_output([
                "tesseract", EVIDENCE / (name + ".png"), "stdout", "--psm", "11"
            ], stderr=subprocess.DEVNULL, text=True).lower()
            if not matches(text):
                enlarged = subprocess.check_output([
                    "convert", EVIDENCE / (name + ".png"), "-negate", "-resize", "200%",
                    "-colorspace", "Gray", "-threshold", "53%", "png:-"])
                text += subprocess.check_output([
                    "tesseract", "stdin", "stdout", "--psm", "11"
                ], input=enlarged, stderr=subprocess.DEVNULL).decode().lower()
            if matches(text):
                print("PASS desktop", name, flush=True)
                return
        raise AssertionError("Missing " + name)

    send("sendkey alt-f3")
    expect("apps", "all apps", "app market")
    type_line(send, "market")
    expect("market", "app market", "aurora")
    type_text(send, "aurora")
    expect("market-search", "aurora", missing=("f-droid", "calculator", "inkscape"))
    send("sendkey ctrl-w")
    time.sleep(1)
    send("sendkey meta_l-ret")
    expect("terminal", "copy", "paste")
    type_line(send, "uname")
    expect("terminal-output", "linux")
    def run_line(command):
        for c in command:
            key = {' ': 'spc', '/': 'slash', '-': 'minus', '.': 'dot', "'": 'apostrophe',
                   ';': 'semicolon', '(': 'shift-9', ')': 'shift-0'}.get(c, c)
            send("sendkey " + key)
            time.sleep(.15)
        send("sendkey ret")
        time.sleep(1)
    run_line("cd /usr/share/mapleos")
    failed = []
    for label, cmd in [("dark", "mapl-browser"), ("light", "python3 -c 'import software;software.browser(1)'"), ("restored", "mapl-browser")]:
        run_line(cmd)
        time.sleep(17)
        result = shot(send, base, label)
        print(label, result[:390], flush=True)
        if any(word in result for word in ("crash", "gah.", "command not found", "administrator@", "maplqa@")):
            failed.append(label)
        send("sendkey ctrl-t")
        time.sleep(4)
        shot(send, base, label+"-newtab")
        send("sendkey ctrl-q")
        time.sleep(2)
        send("sendkey ret")
        time.sleep(5)
        shot(send, base, label+"-closed")
        expect(label+"-shell", "copy", "paste")
    assert not failed, failed
    print("PASS installed browser restart checks", flush=True)


def install(iso, base, *, rehearsal=False):
    password = secrets.token_hex(12)

    def proceed(guest, send):
        def key(name):
            send("sendkey " + name)
            time.sleep(.35)

        def expect(name, *labels):
            for _ in range(12):
                time.sleep(1)
                text = shot(send, base, name)
                if any(label not in text for label in labels):
                    text += subprocess.check_output([
                        "tesseract", EVIDENCE / (name + ".png"), "stdout", "--psm", "11"
                    ], stderr=subprocess.DEVNULL, text=True).lower()
                if all(label in text for label in labels):
                    assert "fedora" not in text, "Wrong product on " + name
                    return
            raise AssertionError("Missing " + name)

        # Exercise the same GTK controls as a tester at a VNC console.
        key("alt-u")
        key("ret")
        expect("account", "create user", "password")
        key("alt-u")
        type_text(send, "maplqa")
        key("alt-p")
        type_text(send, password)
        key("alt-c")
        type_text(send, password)
        time.sleep(2)
        key("alt-d")
        expect("account-saved", "installation summary", "user creation")
        key("alt-d")
        key("ret")
        expect("destination", "installation destination", "storage")
        key("alt-d")
        expect("ready", "begin installation", "user creation")
        time.sleep(8)
        assert (base / "test.raw").stat().st_blocks == 0, "Early disk write"
        key("alt-b")
        expect("progress", "installation progress")
        for _ in range(160):
            time.sleep(4)
            screen = shot(send, base, "installer")
            if "successfully installed" in screen or "go ahead and reboot" in screen:
                assert "fedora" not in screen
                key("alt-r")
                assert guest.wait(timeout=90) == 0
                print("PASS interactive installation and restart", flush=True)
                return
        raise AssertionError("No successful installation")

    check(iso, base, proceed)
    with vm(base, "login", ["-boot", "c"]) as (_, send):
        for _ in range(65):
            time.sleep(3)
            screen = shot(send, base, "login")
            if rehearsal and "login:" in screen:
                break
            if not rehearsal:
                screen = greeter_text("login").replace("signin", "sign in")
            if "username" in screen and "sign in" in screen:
                break
        if rehearsal:
            assert "login:" in screen and "mapl" in screen, screen[:180]
        else:
            assert "username" in screen and "sign in" in screen, screen[:180]
            assert "login:" not in screen and "fedora" not in screen, screen[:180]
        type_line(send, "maplqa")
        # Only type a disposable password once PAM has requested a secret.
        for _ in range(12):
            time.sleep(1)
            prompt = shot(send, base, "prompt")
            if rehearsal and password_prompt(EVIDENCE / "prompt.png"):
                break
            if not rehearsal:
                prompt = greeter_text("prompt")
            if not rehearsal and "password" in prompt and "username" not in prompt:
                break
        else:
            raise AssertionError("No password prompt")
        type_line(send, password)
        for _ in range(35):
            time.sleep(3)
            text = shot(send, base, "desktop")
            if "overview" not in text or "hub" not in text:
                text += subprocess.check_output([
                    "tesseract", EVIDENCE / "desktop.png", "stdout", "--psm", "11"
                ], stderr=subprocess.DEVNULL, text=True).lower()
            if "overview" in text and "hub" in text:
                print("PASS signed in to the desktop after offline installation", flush=True)
                if not rehearsal:
                    assert "footbridge" not in text and "field notes" not in text
                    desktop_checks(send, base)
                return
        raise AssertionError("No desktop after sign-in")


if __name__ == "__main__":
    iso = Path(sys.argv[1]).resolve()
    assert iso.is_file() and "," not in str(iso)
    EVIDENCE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        install(iso, Path(tmp), rehearsal="--beta1-payload" in sys.argv)

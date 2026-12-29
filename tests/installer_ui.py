"""Exercise the installer with a single new sparse virtual disk and no network."""
from contextlib import contextmanager
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time

EVIDENCE = Path("evidence").resolve()


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


@contextmanager
def vm(base, name, options, *, network=False):
    monitor = base / "monitor"
    monitor.unlink(missing_ok=True)
    args = ["qemu-system-x86_64", "-machine", "q35", "-m", "4096", "-smp", "2",
            "-accel", "kvm" if Path("/dev/kvm").exists() else "tcg",
            "-cpu", "host" if Path("/dev/kvm").exists() else "max",
            "-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
            "-drive", f"if=pflash,format=raw,file={base}/vars.fd",
            "-drive", f"file={base}/test.raw,format=raw,if=virtio",
            "-device", "virtio-gpu-pci", "-vga", "none",
            "-display", "none", "-nic", "user,model=virtio-net-pci" if network else "none", "-no-reboot",
            "-monitor", f"unix:{monitor},server,nowait",
            "-serial", f"file:{base}/{name}.log", *options]
    guest = subprocess.Popen(args)
    try:
        time.sleep(2)
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(12)
            client.connect(str(monitor))
            def command(text=None):
                if text:
                    client.sendall(text.encode() + b"\n")
                data = b""
                while b"(qemu)" not in data:
                    piece = client.recv(8192)
                    if not piece:
                        raise RuntimeError("Lost monitor")
                    data += piece
            command()
            yield guest, command
    finally:
        if guest.poll() is None:
            guest.terminate()
            guest.wait(timeout=15)


def shot(command, base, name):
    path = base / "screen.ppm"
    command(f"screendump {path}")
    png = EVIDENCE / (name + ".png")
    run("convert", path, png)
    words = subprocess.check_output(["tesseract", png, "stdout", "--psm", "6"], stderr=subprocess.DEVNULL, text=True)
    return words.lower()


def blank(base):
    shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd", base / "vars.fd")
    with (base / "test.raw").open("wb") as disk:
        disk.truncate(40 * 1024**3)


def check(iso, base, proceed=None):
    blank(base)
    cd = ["-cdrom", str(iso), "-boot", "d"]
    with vm(base, "interactive", cd) as (guest, send):
        for _ in range(25):
            time.sleep(2)
            text = shot(send, base, "menu")
            if "install" in text and "mapl" in text:
                break
        else:
            raise AssertionError("No maplOS menu: " + text[:250])
        send("sendkey ret")
        continued = False
        for _ in range(42):
            time.sleep(4)
            text = shot(send, base, "summary")
            if "installation progress" in text:
                raise AssertionError("Installation started without confirmation")
            if "installation destination" in text and "user creation" in text:
                if "begin installation" in text:
                    break
            if "welcome" in text and "english" in text and not continued:
                send("sendkey alt-c")
                continued = True
        else:
            raise AssertionError("Expected interactive disk and account setup: " + text[:350])
        print("Summary", text[:400], flush=True)
        time.sleep(12)
        text = shot(send, base, "summary")
        assert "mapl" in text and "fedora" not in text
        assert (base / "test.raw").stat().st_blocks == 0, "Installer wrote to a disk before confirmation"
        print("PASS no automatic disk changes", flush=True)
        assert "fedora" not in text
        assert "user creation" in text and "installation destination" in text
        if proceed:
            proceed(guest, send)


if __name__ == "__main__":
    EVIDENCE.mkdir(exist_ok=True)
    iso = Path(sys.argv[1]).resolve()
    assert iso.is_file() and "," not in str(iso)
    with tempfile.TemporaryDirectory() as folder:
        check(iso, Path(folder))

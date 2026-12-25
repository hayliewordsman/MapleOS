"""Reach the installer menu on real ISO media without a writable disk or NIC."""
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time


def boot(arch, iso, require_mapl=False):
    # The separate download test also covers previously published Fedora menus.
    style = (Path(__file__).resolve().parents[1] / "shell/MapleUI/Style.qml").read_text()
    version = re.search(r'property string version: "([0-9a-z.-]+)"', style)[1]
    label = re.escape(version).replace(r"\.", "[.,]").replace("0", "[0o]")
    menu = r"install.{0,12}[mn]ap[l1i|!]\s*[o0]s[ _]*" + label + r"(?=\s|$)"
    if not require_mapl:
        menu += r"|install.{0,24}(?:fedora|map[l1i|!]\s*[o0]s)|test this media"
    if arch == "aarch64":
        code, nvram = "/usr/share/AAVMF/AAVMF_CODE.fd", "/usr/share/AAVMF/AAVMF_VARS.fd"
        machine = ["-machine", "virt", "-device", "virtio-gpu-pci"]
    elif arch == "x86_64":
        code, nvram = "/usr/share/OVMF/OVMF_CODE_4M.fd", "/usr/share/OVMF/OVMF_VARS_4M.fd"
        machine = ["-machine", "q35"]
    else:
        raise ValueError("Unsupported UEFI architecture")
    if not iso.is_file() or "," in str(iso):
        raise ValueError("Expected one regular ISO file")
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copyfile(nvram, f"{tmp}/vars.fd")
        monitor = f"{tmp}/monitor"
        capture = Path(tmp) / "screen.ppm"
        command = [
            f"qemu-system-{arch}", *machine, "-accel", "tcg", "-cpu", "max",
            "-smp", "2", "-m", "3072", "-display", "none", "-nic", "none",
            "-drive", f"if=pflash,readonly=on,format=raw,file={code}",
            "-drive", f"if=pflash,format=raw,file={tmp}/vars.fd",
            "-device", "virtio-scsi-pci,id=scsi,romfile=",
            "-drive", f"file={iso},media=cdrom,readonly=on,if=none,format=raw,id=media",
            "-device", "scsi-cd,bus=scsi.0,drive=media,bootindex=1",
            "-monitor", f"unix:{monitor},server,nowait",
        ]
        vm = subprocess.Popen(command)
        try:
            deadline = time.monotonic() + 210
            last = ""
            while time.monotonic() < deadline:
                time.sleep(2)
                if vm.poll() is not None:
                    raise RuntimeError(f"QEMU exited with {vm.returncode}")
                if not Path(monitor).exists():
                    continue
                capture.unlink(missing_ok=True)
                with socket.socket(socket.AF_UNIX) as client:
                    client.settimeout(8)
                    client.connect(monitor)
                    client.recv(4096)
                    client.sendall(f"screendump {capture}\n".encode())
                    while not capture.is_file():
                        if not client.recv(4096):
                            break
                time.sleep(0.3)
                if not capture.is_file():
                    continue
                subprocess.run(["convert", capture, "boot-screen.png"], check=True)
                last = subprocess.check_output(
                    ["tesseract", "boot-screen.png", "stdout", "--psm", "6"],
                    text=True, stderr=subprocess.DEVNULL)
                if re.search(menu, last, re.I):
                    print(last[:500])
                    print(f"PASS {arch} reached the installer boot menu")
                    return
            raise AssertionError("No installer menu detected: " + last[:500])
        finally:
            vm.terminate()
            vm.wait(timeout=10)


if __name__ == "__main__":
    boot(sys.argv[1], Path(sys.argv[2]).resolve(), "--require-mapl" in sys.argv[3:])

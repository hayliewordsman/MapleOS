"""Local, offline QEMU sessions. Only use release bundles from trusted builds."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

OUT = Path(__file__).resolve().parents[2] / "out"
MACHINES = {"aarch64": ("virt", "ttyAMA0"), "x86_64": ("q35", "ttyS0")}
FILES = ("architecture", "release", "kernel", "initrd", "system.sqfs")


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify(base, arch, version, expected=None):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", version):
        raise ValueError("Invalid version")
    bundle = base / "releases" / arch / version
    for name in (*FILES, "SHA256SUMS"):
        if (bundle / name).is_symlink() or not (bundle / name).is_file():
            raise ValueError(f"Missing or invalid {bundle / name}")
    manifest = bundle / "SHA256SUMS"
    digest = checksum(manifest)
    if expected is not None and digest != expected:
        raise ValueError("Release manifest changed since activation")
    sums = "".join(f"{checksum(bundle / name)}  {name}\n" for name in FILES)
    if sums != manifest.read_text():
        raise ValueError("Release checksum mismatch")
    if (bundle / "architecture").read_text().strip() != arch or (
        bundle / "release").read_text().strip() != version:
        raise ValueError("Release label or architecture mismatch")
    return {"version": version, "expected": digest}


def data_disk(state):
    disk = state / "home.img"
    if disk.is_symlink():
        raise ValueError("Refusing a linked data disk")
    if disk.exists():
        if not disk.is_file() or not disk.stat().st_size:
            raise ValueError("Invalid data disk")
        return disk
    # Only format an unpublished, brand new file. link() cannot overwrite.
    with tempfile.TemporaryDirectory(dir=state) as temp:
        seed = Path(temp) / "seed"
        seed.mkdir()
        (seed / ".maple-volume-v1").touch()
        image = Path(temp) / "new.img"
        with image.open("xb") as stream:
            stream.truncate(128 * 1024**2)
        subprocess.run(["mkfs.ext4", "-q", "-F", "-d", seed, image], check=True)
        os.link(image, disk)
    return disk


def launch(args, state, bundle):
    machine, console = MACHINES[args.arch]
    width, height = (716, 720) if args.profile == "keys" else (1280, 800)
    command = [f"qemu-system-{args.arch}", "-machine", machine, "-cpu", "max",
               "-smp", "2", "-m", "1100", "-accel", "tcg", "-nic", "none",
               "-no-reboot", "-vga", "none", "-device",
               f"virtio-gpu-pci,xres={width},yres={height}", "-device",
               "virtio-keyboard-pci", "-device", "virtio-mouse-pci",
               "-kernel", bundle / "kernel", "-initrd", bundle / "initrd",
               "-serial", "stdio"]
    if args.headless:
        command += ["-display", "none", "-monitor", "unix:monitor.sock,server,nowait"]
    cmdline = f"console={console} panic=1 maple.profile={args.profile}"

    def attach(path, name, options=""):
        filename = str(path).replace(",", ",,")
        command.extend(["-drive", f"file={filename},id={name},if=none,format=raw{options}",
                        "-device", f"virtio-blk-pci,drive={name},serial=maple-{name}"])

    attach(bundle / "system.sqfs", "system", ",readonly=on")
    if not args.recovery:
        attach(data_disk(state), "data")
        cmdline += " maple.data=on"
    subprocess.run(command + ["-append", cmdline], cwd=state, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arch", required=True, choices=MACHINES)
    parser.add_argument("--out", type=Path, default=OUT)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("activate").add_argument("version")
    actions.add_parser("rollback")
    run = actions.add_parser("run")
    run.add_argument("--profile", default="desktop", choices=["keys", "desktop"])
    run.add_argument("--recovery", action="store_true", help="Do not attach any data disk")
    run.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    base = args.out.resolve()
    state = base / "state" / args.arch
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    index = state / "deployments.json"
    with (state / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        slots = json.loads(index.read_text()) if index.exists() else {}
        current = slots.get("current")
        if args.action == "run":
            if not current:
                raise ValueError("Activate a release first")
            verify(base, args.arch, **current)
            launch(args, state, base / "releases" / args.arch / current["version"])
            return
        if args.action == "rollback":
            if not slots.get("previous"):
                raise ValueError("No previous deployment")
            target = verify(base, args.arch, **slots["previous"])
        else:
            target = verify(base, args.arch, args.version)
        if current != target:
            with tempfile.NamedTemporaryFile(dir=state, mode="w", delete=False) as change:
                json.dump({"current": target, "previous": current}, change)
                change.flush()
                os.fsync(change.fileno())
            os.replace(change.name, index)
            os.fsync(lock_dir := os.open(state, os.O_DIRECTORY))
            os.close(lock_dir)
        print(f"Active {args.arch} release {target['version']}")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except BlockingIOError:
        raise SystemExit("VM state is locked by another process")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error))

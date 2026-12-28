"""Stage the verified Beta 3 ISO on an existing Beta 2 bootc host. No reboot."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import tempfile
from urllib.request import urlopen

URL = "https://github.com/hayliewordsman/MapleOS/releases/download/v1.0.0-beta.3"
STYLE = Path("/usr/share/mapleos/MapleUI/Style.qml")
CPU = {"x86_64": ("x86_64", "amd64"), "aarch64": ("arm64", "arm64")}
GIB = 1024**3


def require(ok, message):
    if not ok:
        raise ValueError(message)


def status():
    return json.loads(subprocess.check_output(["bootc", "status", "--json"]))["status"]


def available():
    state = status()
    current = state.get("booted") or {}
    require(current and not current.get("incompatible") and not state.get("staged")
            and not state.get("rollbackQueued") and not Path("/run/maplos-rollback-queued").exists(),
            "A clean, compatible bootc deployment with no pending changes is required.")
    require('property string version: "1.0.0-beta.2"' in STYLE.read_text(),
            "This helper is for maplOS 1.0 Beta 2 only.")
    return current


def copy_iso(target, filename, expected, source):
    digest = hashlib.sha256()
    with target.open("xb") as out:
        for i in range(1 if source else 3):
            if source:
                require(stat.S_ISREG(source.lstat().st_mode), "Specify a regular ISO file.")
                stream = source.open("rb")
            else:
                part = f"{filename}.part{i:02d}"
                print("Downloading", part, flush=True)
                stream = urlopen(f"{URL}/{part}", timeout=120)
            with stream:
                if not source:
                    require(stream.status == 200 and stream.geturl().startswith("https://"), "Download failed.")
                while chunk := stream.read(1024 * 1024):
                    require(out.tell() + len(chunk) <= 6 * GIB, "ISO larger than expected.")
                    digest.update(chunk)
                    out.write(chunk)
    require(digest.hexdigest() == expected, "ISO checksum mismatch. No update staged.")


def metadata(layout, arch):
    def blob(descriptor):
        value = descriptor["digest"]
        require(re.fullmatch("sha256:[0-9a-f]{64}", value), "Invalid OCI reference.")
        data = (layout / "blobs/sha256" / value[7:]).read_bytes()
        require(hashlib.sha256(data).hexdigest() == value[7:], "Invalid OCI metadata.")
        return json.loads(data)
    record, = json.loads((layout / "index.json").read_text())["manifests"]
    image = blob(record)
    config = blob(image["config"])
    require(config["architecture"] == arch and config["os"] == "linux", "Wrong ISO architecture.")
    return record["digest"]


def stage(expected, source):
    require(os.geteuid() == 0, "Run with sudo.")
    os.environ["PATH"] = "/usr/sbin:/usr/bin"
    require(re.fullmatch("[0-9a-f]{64}", expected), "Provide the full ISO SHA-256 from the release.")
    name, arch = CPU[platform.machine()]
    current = available()
    require(shutil.disk_usage("/var/tmp").free >= 20 * GIB and
            shutil.disk_usage("/sysroot").free >= 12 * GIB,
            "Allow at least 20 GiB free in /var/tmp and 12 GiB on the system drive.")
    with tempfile.TemporaryDirectory(dir="/var/tmp", prefix="maplos-upgrade-") as temp:
        root = Path(temp)
        iso = root / "beta3.iso"
        copy_iso(iso, f"maplOS_v1.0.0_beta3_{name}.iso", expected, source)
        mount = root / "media"
        mount.mkdir()
        subprocess.run(["mount", "-t", "iso9660", "-o", "loop,ro,nosuid,nodev,noexec", iso, mount], check=True)
        try:
            layout = mount / "container"
            digest = metadata(layout, arch)
            require(available() == current, "The active deployment changed.")
            print("Staging verified image", digest, flush=True)
            subprocess.run(["bootc", "switch", "--retain", "--transport", "oci", layout], check=True)
            state = status()
            pending = state.get("staged") or {}
            require((pending.get("image") or {}).get("imageDigest") == digest,
                    "Unexpected staged digest. Check sudo bootc status before restarting.")
        finally:
            subprocess.run(["umount", mount], check=True)
    print("Beta 3 staged. Review sudo bootc status. Restart separately when ready.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha256", help="Trusted SHA-256 of the complete Beta 3 ISO")
    parser.add_argument("--iso", type=Path, help="Use a local ISO instead of downloading the parts")
    args = parser.parse_args()
    try:
        stage(args.sha256, args.iso)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Stopped: {exc}. Review sudo bootc status before restarting.")

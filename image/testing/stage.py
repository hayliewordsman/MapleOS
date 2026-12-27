"""Stage a specific test build on a bootc machine. Never install to disk or reboot."""

import argparse
import hashlib
import json
import platform
import re
import subprocess
from pathlib import Path


def validate(path, expected):
    match = re.fullmatch(r"maplOS-test-(x86_64|aarch64)-([0-9a-f]{40})\.oci\.tar", path.name)
    if not match or match[1] != platform.machine():
        raise ValueError("Choose an archive built for this machine")
    if not re.fullmatch("[0-9a-f]{64}", expected):
        raise ValueError("Provide the SHA-256 value from the trusted build log")
    return match[2]


def inspect(*args):
    return subprocess.check_output(["sudo", *args], text=True).strip()


def stage(path, expected):
    revision = validate(path, expected)
    image = f"localhost/maplos-test:{revision}"
    if not path.is_file():
        raise ValueError("Expected a regular OCI archive")
    status = json.loads(inspect("bootc", "status", "--json"))["status"]
    if not status.get("booted") or status.get("staged"):
        raise ValueError("Expected a running bootc deployment with no pending update")
    with path.open("rb") as archive:
        if hashlib.file_digest(archive, "sha256").hexdigest() != expected:
            raise ValueError("Checksum mismatch")
        archive.seek(0)
        subprocess.run(["sudo", "podman", "load"], stdin=archive, check=True)
    (info,) = json.loads(inspect("podman", "image", "inspect", image))
    arch = {"x86_64": "amd64", "aarch64": "arm64"}[platform.machine()]
    if (
        info["Architecture"] != arch
        or info["Labels"].get("org.opencontainers.image.revision") != revision
    ):
        raise ValueError("Image identity mismatch")
    subprocess.run(
        ["sudo", "bootc", "switch", "--transport", "containers-storage", "--retain", image], check=True
    )
    print(inspect("bootc", "status"))
    print("Review the staged deployment. Restart separately with console access available.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("sha256", help="Expected checksum from a trusted build")
    args = parser.parse_args()
    try:
        stage(args.archive, args.sha256)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error))

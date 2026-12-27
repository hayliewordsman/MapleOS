"""Name verified media from the shell version and prepare GitHub release assets."""

import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Release assets must be smaller than 2 GiB each.
LIMIT = 2 * 1024**3
PART_SIZE = 1900 * 1024**2


def filename(version, arch):
    match = re.fullmatch(r"(\d+\.\d+\.\d+)(?:-(alpha|beta)(?:\.([1-9][0-9]*))?)?", version)
    if not match or arch not in ("x86_64", "aarch64"):
        raise ValueError("Expected a release version and a supported architecture")
    number, channel, sequence = match.groups()
    if number.startswith("0.") and channel != "alpha":
        raise ValueError("Pre-1.0 media is alpha")
    architecture = "arm64" if arch == "aarch64" else "x86_64"
    return f"maplOS_v{number}_{channel or 'stable'}{sequence or ''}_{architecture}.iso"


def checksum(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return f"{digest}  {path.name}\n"


def assets(source, dest):
    size = source.stat().st_size
    if not size:
        raise ValueError("Empty ISO")
    manifest = checksum(source)
    if size < LIMIT:
        source.rename(dest / source.name)
    else:
        reconstructed = hashlib.sha256()
        with source.open("rb") as stream:
            for index in range((size + PART_SIZE - 1) // PART_SIZE):
                part = dest / f"{source.name}.part{index:02d}"
                with part.open("xb") as out:
                    left = min(PART_SIZE, size - stream.tell())
                    while left:
                        chunk = stream.read(min(left, 1024 * 1024))
                        if not chunk:
                            raise EOFError
                        out.write(chunk)
                        left -= len(chunk)
                manifest += checksum(part)
                with part.open("rb") as written:
                    while data := written.read(1024 * 1024):
                        reconstructed.update(data)
        if reconstructed.hexdigest() != manifest.split()[0]:
            raise ValueError("Release parts do not reconstruct the tested ISO")
    (dest / (source.name + ".sha256")).write_text(manifest)


if __name__ == "__main__":
    style = (ROOT / "shell/MapleUI/Style.qml").read_text()
    version = re.search(r'property string version: "([0-9a-z.-]+)"', style)[1]
    name = filename(version, sys.argv[1])
    if len(sys.argv) > 2:
        assets(Path(sys.argv[2]) / name, Path(sys.argv[3]))
    else:
        print(name)

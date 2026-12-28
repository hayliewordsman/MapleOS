"""Generate a signed offer from an already reviewed, single-platform OCI manifest."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
from updates import IMAGE, TAG


def write_offer(tag, arch, manifest, dest):
    if not re.fullmatch(TAG, tag) or arch not in ("x86_64", "aarch64"):
        raise ValueError("Expected a release tag and Linux architecture")
    raw = manifest.read_bytes()
    data = json.loads(raw)
    if data.get("schemaVersion") != 2 or not data.get("layers") or "manifests" in data:
        raise ValueError("Use the single-platform image manifest, not an index")
    size = sum(layer["size"] for layer in data["layers"]) + data["config"]["size"]
    record = dict(format="maplos-update-v1", tag=tag, arch=arch, image=IMAGE,
                  digest="sha256:" + hashlib.sha256(raw).hexdigest(), size=size)
    path = dest / f"maplOS-update-{arch}.json"
    with path.open("x") as out:
        json.dump(record, out, sort_keys=True)
    return path


def sign(tag, arch, manifest, key, dest):
    path = write_offer(tag, arch, manifest, dest)
    with Path(str(path) + ".sig").open("xb") as signature:
        subprocess.run(
            ["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", str(key), "-in", str(path)],
            stdout=signature, check=True,
        )
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("arch", choices=("x86_64", "aarch64"))
    parser.add_argument("manifest", type=Path, help="Exact registry manifest bytes for a tested digest")
    parser.add_argument("key", type=Path, help="Offline Ed25519 private key outside the repository")
    parser.add_argument("dest", type=Path, help="Fresh output directory")
    args = parser.parse_args()
    print(sign(args.tag, args.arch, args.manifest, args.key, args.dest))

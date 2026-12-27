"""Signed beta update offers. Only a fixed repository and digest may reach bootc."""

import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from software import latest

PUBLIC_KEY = Path("/usr/share/mapleos/trust/release.pem")
COSIGN = Path("/usr/libexec/maplos-cosign")
WORKFLOW = "https://github.com/hayliewordsman/MapleOS/.github/workflows/sign-update.yml@refs/tags/"
ASSETS = "https://github.com/hayliewordsman/MapleOS/releases/download"
IMAGE = "ghcr.io/hayliewordsman/maplos"
TAG = r"v[1-9][0-9]{0,4}\.\d{1,5}\.\d{1,5}(?:-(?:alpha|beta)(?:\.\d{1,5})?)?"
DIGEST = r"sha256:[a-f0-9]{64}"


def fetch(url):
    with urlopen(url, timeout=20) as response:
        payload = response.read(131073)
        if response.status != 200 or len(payload) > 131072 or not response.geturl().startswith("https://"):
            raise ValueError("Invalid update data")
        return payload


def verify_bundle(tag, payload, bundle):
    # Pin both the project's signing workflow and the exact release tag.
    with TemporaryDirectory() as tmp:
        msg = Path(tmp, "update.json")
        sig = Path(tmp, "update.sigstore.json")
        msg.write_bytes(payload)
        sig.write_bytes(bundle)
        subprocess.run(
            [str(COSIGN), "verify-blob", "--bundle", str(sig),
             "--certificate-identity", WORKFLOW + tag,
             "--certificate-oidc-issuer", "https://token.actions.githubusercontent.com", str(msg)],
            check=True, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )


def verify(payload, signature):
    if len(signature) != 64 or not PUBLIC_KEY.is_file():
        raise ValueError("Missing release signature or key")
    with TemporaryDirectory() as tmp:
        msg = Path(tmp, "update.json")
        sig = Path(tmp, "update.sig")
        msg.write_bytes(payload)
        sig.write_bytes(signature)
        subprocess.run(
            ["/usr/bin/openssl", "pkeyutl", "-verify", "-pubin", "-inkey", str(PUBLIC_KEY),
             "-rawin", "-in", str(msg), "-sigfile", str(sig)],
            check=True, timeout=10, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )


def offer(tag, channel, current):
    if not re.fullmatch(TAG, tag) or latest([{"tag_name": tag}], channel, current) != tag:
        raise ValueError("Ineligible release")
    arch = platform.machine()
    if arch not in ("x86_64", "aarch64"):
        raise ValueError("Unsupported architecture")
    url = f"{ASSETS}/{tag}/maplOS-update-{arch}.json"
    payload = fetch(url)
    if PUBLIC_KEY.is_file():
        verify(payload, fetch(url + ".sig"))
    elif COSIGN.is_file():
        verify_bundle(tag, payload, fetch(url + ".sigstore.json"))
    else:
        raise ValueError("No update trust configured")
    data = json.loads(payload)
    if (
        not isinstance(data, dict) or data.get("format") != "maplos-update-v1"
        or data.get("tag") != tag or data.get("arch") != arch
        or data.get("image") != IMAGE or not re.fullmatch(DIGEST, data.get("digest", ""))
        or type(data.get("size")) is not int or not 0 < data["size"] <= 64 * 1024**3
    ):
        raise ValueError("Image metadata mismatch")
    token = hashlib.sha256(payload).hexdigest()
    return dict(tag=tag, channel=channel, arch=arch, size=data["size"], digest=data["digest"], token=token)


def stage(channel, tag, token, running, current, queued):
    def ready(status):
        entry = status.get("booted") or {}
        return (
            not status.get("staged") and not status.get("rollbackQueued") and not queued.exists()
            and not entry.get("incompatible")
            and re.fullmatch(DIGEST, (entry.get("image") or {}).get("imageDigest", ""))
        )

    if not ready(current()) or not re.fullmatch(r"[a-f0-9]{64}", token):
        raise ValueError("No eligible running deployment")
    # Repeat verification inside the privileged process. Never trust the UI's image identity.
    candidate = offer(tag, int(channel), running)
    if candidate["token"] != token:
        raise ValueError("Release changed")
    if shutil.disk_usage("/sysroot").free < candidate["size"] + 2 * 1024**3:
        raise OSError("Insufficient free space")
    state = current()
    if not ready(state) or state["booted"]["image"]["imageDigest"] == candidate["digest"]:
        raise ValueError("Deployment changed")
    subprocess.run(
        ["/usr/bin/bootc", "switch", "--retain", IMAGE + "@" + candidate["digest"]],
        check=True, timeout=7200, stdout=subprocess.DEVNULL,
        env={"PATH": "/usr/sbin:/usr/bin", "LC_ALL": "C"},
    )
    pending = current().get("staged") or {}
    if (pending.get("image") or {}).get("imageDigest") != candidate["digest"]:
        raise ValueError("Unexpected staged deployment")

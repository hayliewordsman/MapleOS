"""Build-time Android payloads. Fail the build on missing or mismatched files."""

import hashlib
from http.client import IncompleteRead
import platform
import shutil
import tempfile
import zipfile
from pathlib import Path
from urllib.request import urlopen

# Vanilla LineageOS 20 images from https://ota.waydro.id/ for the two target ABIs.
IMAGES = {
    "x86_64": {
        "system": "053552725bf4ae25e2d3f7e6f1947203294aa9d73dc17fe1f3abe646e5d3bd8a",
        "vendor": "91663c337013145208b6c533d7e1fa2a915a9864ddc8fc56966f40cd759648ac",
    },
    "arm64": {
        "system": "5fb8179ed4455f45919c5a2bfbfdd1591619295994ad321217f03bb1dcfc53a7",
        "vendor": "89d5fb9a5c977adcc9fc7755483d3762c397b9c8579524f9d1df052b51c83fb3",
    },
}
STORES = {
    "org.fdroid.fdroid": ("2000053", "dac55a0d17b1edf7e7286b48cfbd70c7c52fbb32a00af062c68830a437c47959"),
    "com.aurora.store": ("76", "fd9c75d90d0f4a7c132b9b4a5a2cf1992a45e03b8d8ff988b7dcfbc0db2c4d11"),
}


def download(urls, expected, path, limit):
    for url in urls:
        try:
            with urlopen(url, timeout=120) as response, path.open("wb") as out:
                if response.status != 200 or not response.geturl().startswith("https://"):
                    raise OSError("Expected a complete HTTPS download")
                digest = hashlib.sha256()
                while chunk := response.read(1024 * 1024):
                    if out.tell() + len(chunk) > limit:
                        raise OSError("Unexpected payload size")
                    digest.update(chunk)
                    out.write(chunk)
            if digest.hexdigest() == expected:
                return
            print(f"Checksum mismatch for {path.name}, trying next source", flush=True)
        except (OSError, IncompleteRead) as exc:
            print(f"Download failed for {path.name} ({type(exc).__name__}), trying next source", flush=True)
    raise ValueError(f"Could not obtain verified {path.name}")


def bundle(root, machine):
    abi = {"x86_64": "x86_64", "aarch64": "arm64"}[machine]
    images = root / "usr/share/waydroid-extra/images"
    stores = root / "usr/share/mapleos/android"
    images.mkdir(parents=True, exist_ok=True)
    stores.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        for package, (version, digest) in STORES.items():
            name = f"{package}_{version}.apk"
            path = Path(directory, name)
            download(
                ["https://f-droid.org/" + repo + "/" + name for repo in ("repo", "archive")]
                + ["https://ftp.fau.de/fdroid/repo/" + name, "https://mirror.cyberbits.eu/fdroid/repo/" + name],
                digest,
                path,
                50 * 1024**2,
            )
            shutil.copyfile(path, stores / (package + ".apk"))
        for kind, digest in IMAGES[abi].items():
            folder, build = (
                ("system/lineage", "20260927-VANILLA")
                if kind == "system"
                else ("vendor", "20261022-MAINLINE")
            )
            name = f"lineage-20.0-{build}-waydroid_{abi}-{kind}.zip"
            location = f"images/{folder}/waydroid_{abi}/{name}"
            archive = Path(directory, name)
            download(
                [
                    "https://downloads.sourceforge.net/project/waydroid/" + location,
                    "https://sourceforge.net/projects/waydroid/files/" + location + "/download",
                    "https://netix.dl.sourceforge.net/project/waydroid/" + location,
                    "https://pilotfiber.dl.sourceforge.net/project/waydroid/" + location,
                    "https://phoenixnap.dl.sourceforge.net/project/waydroid/" + location,
                ],
                digest,
                archive,
                1200 * 1024**2,
            )
            with zipfile.ZipFile(archive) as src:
                entry = src.getinfo(kind + ".img")
                if not 0 < entry.file_size <= 5 * 1024**3:
                    raise ValueError("Invalid image size")
                with src.open(entry) as data, (images / entry.filename).open("wb") as out:
                    shutil.copyfileobj(data, out, 1024 * 1024)
            archive.unlink()


if __name__ == "__main__":
    bundle(Path("/"), platform.machine())

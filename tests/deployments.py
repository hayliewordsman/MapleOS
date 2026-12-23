"""Check offline deployment state transitions using small local fixtures."""
import fcntl
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

SCRIPT = Path(__file__).resolve().parents[1] / "image/session/vm.py"


def invoke(*args, failure=False):
    result = subprocess.run([sys.executable, SCRIPT, "--out", base, "--arch", "aarch64",
                             *args], capture_output=True, text=True)
    assert (result.returncode != 0) == failure, result.stderr
    return result.stderr if failure else result.stdout


def fixture(version, arch="aarch64"):
    bundle = base / "releases/aarch64" / version
    bundle.mkdir(parents=True)
    manifest = ""
    for name, value in [("architecture", arch), ("release", version),
                        ("kernel", version), ("initrd", "init"), ("system.sqfs", "root")]:
        data = value.encode()
        (bundle / name).write_bytes(data)
        manifest += f"{hashlib.sha256(data).hexdigest()}  {name}\n"
    (bundle / "SHA256SUMS").write_text(manifest)
    return bundle


with tempfile.TemporaryDirectory() as directory:
    base = Path(directory)
    first, second = fixture("one"), fixture("two")
    fixture("wrong", "x86_64")
    state = base / "state/aarch64"
    index = state / "deployments.json"
    assert "previous" in invoke("rollback", failure=True)
    assert "Invalid version" in invoke("activate", "../one", failure=True)
    assert "mismatch" in invoke("activate", "wrong", failure=True)
    assert "one" in invoke("activate", "one")
    (state / "home.img").write_bytes(b"untouched")
    with (state / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert "locked" in invoke("activate", "two", failure=True)
    assert "two" in invoke("activate", "two")
    invoke("activate", "two")
    snapshot = index.read_bytes()
    (first / "kernel").write_text("damaged")
    assert "checksum" in invoke("rollback", failure=True)
    assert index.read_bytes() == snapshot
    (first / "kernel").write_text("one")
    assert "one" in invoke("rollback")
    (second / "SHA256SUMS").write_text("changed")
    assert "manifest" in invoke("rollback", failure=True)
    assert (state / "home.img").read_bytes() == b"untouched"
    print("PASS deployment checks, locking, rollback and data isolation")

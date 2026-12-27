"""Stage a reproducible MailExtension and its registration into a new image root."""

import json
import sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo

SOURCE = Path(__file__).parent
ROOT = Path(sys.argv[1])
LIB = sys.argv[2] if len(sys.argv) > 2 else "lib64"
BASE = Path("/usr/share/mapleos/thunderbird")
DEST = ROOT / BASE.relative_to("/")
DEST.mkdir(parents=True, exist_ok=True)
host = DEST / "host.py"
host.write_bytes((SOURCE / host.name).read_bytes())
host.chmod(0o755)
extension = DEST / "hub.xpi"
with ZipFile(extension, "w") as archive:
    for name in ("manifest.json", "hub.js"):
        archive.writestr(ZipInfo(name), (SOURCE / name).read_bytes())
addon = json.loads((SOURCE / "manifest.json").read_text())["browser_specific_settings"]["gecko"]["id"]
manifest = dict(
    name="org.maplos.hub",
    description="maplOS Hub",
    type="stdio",
    path=str(BASE / host.name),
    allowed_extensions=[addon],
)
folder = ROOT / "usr" / LIB
registration = ROOT / "usr/lib/mozilla/native-messaging-hosts/org.maplos.hub.json"
registration.parent.mkdir(parents=True, exist_ok=True)
registration.write_text(json.dumps(manifest, indent=2) + "\n")
if LIB != "lib":
    alternate = folder / "mozilla/native-messaging-hosts" / registration.name
    alternate.parent.mkdir(parents=True, exist_ok=True)
    alternate.write_bytes(registration.read_bytes())
policy = folder / "thunderbird/distribution/policies.json"
policy.parent.mkdir(parents=True, exist_ok=True)
config = json.loads(policy.read_text()) if policy.exists() else {}
settings = config.setdefault("policies", {}).setdefault("ExtensionSettings", {})
settings[addon] = dict(
    installation_mode="normal_installed", install_url=(BASE / extension.name).as_uri()
)
policy.write_text(json.dumps(config, indent=2) + "\n")

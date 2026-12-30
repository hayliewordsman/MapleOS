"""Package a single web launcher and opt out of the Firefox first-run seed."""
import json
from pathlib import Path
import shutil


def install(root=Path("/")):
    applications = root / "usr/share/applications"
    wrapper = applications / "org.mapl.Browser.desktop"
    # Older MIME associations may point at either ID. Keep those links working
    # without offering a second browser or starting an unthemed profile.
    for name in ("org.mozilla.firefox.desktop", "firefox.desktop"):
        entry = applications / name
        if entry.exists():
            if entry.is_symlink():
                entry.unlink()
            shutil.copyfile(wrapper, entry)
    distribution = root / "usr/lib64/firefox/distribution"
    if not (distribution / "distribution.ini").exists():
        raise RuntimeError("Check Firefox package layout before shipping")
    policy = distribution / "policies.json"
    settings = json.loads(policy.read_text()) if policy.exists() else {}
    settings.setdefault("policies", {})["NoDefaultBookmarks"] = True
    # Keep the first launch on mapl Home. Retain Firefox Help, privacy
    # settings and licence information in the browser.
    settings["policies"].setdefault("DisableTelemetry", True)
    settings["policies"].setdefault("OverrideFirstRunPage", "")
    policy.write_text(json.dumps(settings, indent=2) + "\n")


if __name__ == "__main__":
    install()

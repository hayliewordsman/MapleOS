"""Build the native LXQt Polkit and GTK 3 dialog themes for a mapl session."""
from pathlib import Path

BASE = Path(__file__).resolve().parent
LIGHT = {"211d1e":"fffaf4", "f5eae0":"30201c", "302829":"f5ece4", "493a37":"eadace",
         "e49b82":"973f29", "5b3a34":"f3d6c8", "ffd0bd":"853520", "cfbdb2":"675953"}


def install():
    for mode in ("mapl-light", "mapl-dark"):
        config = BASE / "defaults" / mode
        (config / "lxqt").mkdir(parents=True, exist_ok=True)
        (config / "lxqt/lxqt.conf").write_text(f"[General]\ntheme={mode}\nicon_theme=Adwaita\n")
        (config / "gtk-3.0").mkdir(exist_ok=True)
        (config / "gtk-3.0/settings.ini").write_text(
            f"[Settings]\ngtk-theme-name={mode}\ngtk-font-name=DM Sans 11\n")
        # LXQt calls setStyleSheet() again after QApplication parses -stylesheet.
        # It looks up the exact executable name and resolves image URLs relative to the QSS.
        directory = BASE / "lxqt/themes" / mode
        directory.mkdir(parents=True, exist_ok=True)
        css = (BASE / "themes/authorisation.qss").read_text()
        if mode == "mapl-light":
            for old, new in LIGHT.items():
                css = css.replace("#" + old, "#" + new)
        (directory / "lxqt-policykit-agent.qss").write_text(css)
        (directory / "maple.svg").write_bytes((BASE / "maple.svg").read_bytes())


if __name__ == "__main__":
    import os, sys
    if sys.argv[1:] == ["agent"]:
        if os.getenv("MAPL_REMOTE_SESSION") != "1":
            agent = "/usr/libexec/lxqt-policykit-agent"
            os.execv(agent, [agent, "-style", "Fusion"])
    else:
        install()

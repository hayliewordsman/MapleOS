"""Personalize Fedora 44's actual Anaconda runtime. Run only on build-generated files."""

import configparser
import gzip
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "ostreecontainer --url=/run/install/repo/container --transport=oci"
CONFIG = """[User Interface]
custom_stylesheet = /usr/share/anaconda/maplos/anaconda-gtk.css
hidden_spokes = PasswordSpoke
can_change_users = True
password_policies =
    root (quality 1, length 8)
    user (quality 1, length 8, strict)
    luks (quality 1, length 8)

[Storage]
file_system_type = ext4
default_scheme = PLAIN
default_partitioning =
    / (min 15 GiB)
"""


def title(version):
    match = re.fullmatch(r"(\d+\.\d+)\.(\d+)(?:-(alpha|beta)(?:\.(\d+))?)?", version)
    if not match:
        raise ValueError("Unknown installer version")
    base, patch, channel, sequence = match.groups()
    return base + (("." + patch) if patch != "0" else "") + (
        " " + channel.title() + (" " + sequence if sequence else "") if channel else ""
    )


def interactive_defaults(base):
    # Do not copy builder-provided disk commands, rootpw, user, reboot or scripts.
    # Even 'rootpw --lock' counts as an existing administrator in Anaconda 44.
    if base.splitlines().count(SOURCE) != 1:
        raise ValueError("Review the new bootc payload source")
    return SOURCE + "\n"


def replace_once(path, before, after):
    s = path.read_text()
    if s.count(before) != 1:
        raise ValueError(f"Review upstream changes in {path}")
    path.write_text(s.replace(before, after))


def configure(root, version, base):
    data = root / "usr/share/anaconda"
    defaults = data / "interactive-defaults.ks"
    if not defaults.is_file() or any(line.split("#")[0].strip() for line in defaults.read_text().splitlines()):
        raise ValueError("Review upstream interactive defaults")
    defaults.write_text(interactive_defaults(base))
    (root / "etc/anaconda/conf.d/99-maplos.conf").write_text(CONFIG)
    gtk = root / "etc/gtk-3.0/settings.ini"
    gtk.parent.mkdir(parents=True, exist_ok=True)
    settings = configparser.ConfigParser(interpolation=None)
    settings.read(gtk)
    if not settings.has_section("Settings"):
        settings.add_section("Settings")
    settings["Settings"]["gtk-application-prefer-dark-theme"] = "true"
    settings["Settings"]["gtk-theme-name"] = "Adwaita"
    with gtk.open("w") as out:
        settings.write(out, space_around_delimiters=False)
    stamp = root / ".buildstamp"
    cfg = configparser.ConfigParser()
    cfg.read(stamp)
    if not cfg.get("Main", "uuid") or cfg["Main"]["version"] != "44":
        raise ValueError("Recheck the installer profile for the new Fedora base")
    cfg["Main"]["product"] = "maplOS"
    cfg["Main"]["version"] = title(version)
    with stamp.open("w") as out:
        cfg.write(out)
    theme = data / "maplos"
    theme.mkdir()
    shutil.copyfile(ROOT / "image/installer/anaconda-gtk.css", theme / "anaconda-gtk.css")
    for asset, source, width, height in [
        ("maple.svg", ROOT / "shell/maple.svg", 384, 384),
        ("maplOS.svg", ROOT / "docs/brand/maplOS-on-dark.svg", 471, 133),
    ]:
        (theme / asset).write_text(source.read_text().replace(
            "<svg ", f'<svg width="{width}" height="{height}" ', 1))
    fonts = root / "usr/share/fonts/maplos"
    fonts.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "shell/MapleUI/fonts/DMSans.ttf", fonts / "DMSans.ttf")
    # Keep the real translated label accessible and retain the product's mixed case.
    module, = root.glob("usr/lib*/python*/site-packages/pyanaconda/ui")
    for relative in ("helpers.py", "gui/spokes/welcome.py"):
        replace_once(module / relative, "get_product_name().upper()", "get_product_name()")
    # With root setup hidden, require a password-protected administrator before
    # Begin Installation becomes available. Keep the normal account validation.
    user = module / "gui/spokes/user.py"
    replace_once(user, "return bool(get_user_list(self._users_module))",
                 "return any(u.has_admin_priviledges() and u.password and not u.lock\n"
                 "                   for u in get_user_list(self._users_module))")
    replace_once(user, "return not self._users_module.CheckAdminUserExists()", "return not self.completed")
    # Explain how to unlock installation, even if a non-admin account was entered.
    replace_once(user, 'if not user_list:\n            return _("No user will be created")',
                 'if not self.completed:\n            return _("Set up an admin with a password")')
    compile(user.read_text(), str(user), "exec")
    return stamp


def rebuild(stage, initrd, tmp, version, base):
    root = tmp / "runtime"
    subprocess.run(["unsquashfs", "-no-progress", "-d", root, stage], check=True)
    stamp = configure(root, version, base)
    # Linux supports concatenated cpio members. Preserve the original drivers
    # and overlay the same .buildstamp used by the graphical stage.
    archive = subprocess.check_output(
        ["cpio", "--quiet", "-o", "-H", "newc", "--owner=0:0"], cwd=stamp.parent, input=b".buildstamp\n")
    with initrd.open("ab") as out:
        out.write(b"\0" * (-out.tell() % 4))
        out.write(gzip.compress(archive, mtime=0))
    output = tmp / "maplos-runtime.img"
    subprocess.run(["mksquashfs", root, output, "-noappend", "-no-progress", "-comp", "zstd",
                    "-Xcompression-level", "8", "-processors", "2"], check=True)
    for name in (".buildstamp", "etc/anaconda/conf.d/99-maplos.conf", "usr/share/anaconda/interactive-defaults.ks",
                 "usr/share/anaconda/maplos/anaconda-gtk.css", "usr/share/anaconda/maplos/maple.svg"):
        if subprocess.check_output(["unsquashfs", "-cat", output, name]) != (root / name).read_bytes():
            raise ValueError("Installer runtime round-trip failed for " + name)
    output.replace(stage)

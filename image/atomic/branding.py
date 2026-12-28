"""Set user-facing names without changing Fedora's RPM identity or EFI paths."""

from pathlib import Path
import re
import subprocess


def identity(original, version):
    fields = {
        "NAME": "maplOS",
        "PRETTY_NAME": f"maplOS {version}",
        "DEFAULT_HOSTNAME": "maplos",
        "LOGO": "maplos",
    }
    lines = []
    for line in original.splitlines():
        key = line.partition("=")[0]
        lines.append(f'{key}="{fields.pop(key)}"' if key in fields else line)
    lines.extend(f'{key}="{value}"' for key, value in fields.items())
    return "\n".join(lines) + "\n"


def apply():
    ui = Path("/usr/share/mapleos")
    version = re.search(r'property string version: "([0-9a-z.-]+)"', (ui / "MapleUI/Style.qml").read_text())[1]
    release = Path("/usr/lib/os-release")
    release.write_text(identity(release.read_text(), version))
    icon = Path("/usr/share/icons/hicolor/scalable/apps/maplos.svg")
    icon.parent.mkdir(parents=True, exist_ok=True)
    icon.write_bytes((ui / "maple.svg").read_bytes())
    # Plymouth keeps the distribution's two-step disk unlock and error handling.
    themes = Path("/usr/share/plymouth/themes")
    theme = themes / "maplos"
    theme.mkdir()
    source = themes / "spinner"
    for asset in source.glob("*.png"):
        if asset.name != "watermark.png":
            (theme / asset.name).write_bytes(asset.read_bytes())
    config = (source / "spinner.plymouth").read_text()
    for key, value in {
        "ImageDir": str(theme),
        "BackgroundStartColor": "0x211d1e",
        "BackgroundEndColor": "0x211d1e",
        "ProgressBarForegroundColor": "0xe49b82",
        "ProgressBarBackgroundColor": "0x493a37",
        "WatermarkVerticalAlignment": ".46",
        "Name": "maplOS",
    }.items():
        config, n = re.subn(rf"(?m)^{key}=.*$", f"{key}={value}", config)
        if n != 1:
            raise ValueError(f"Review the upstream Plymouth theme setting {key}")
    (theme / "maplos.plymouth").write_text(re.sub(r"(?m)^Name\[.*?\]=.*\n", "", config))
    subprocess.run(["rsvg-convert", "-w", "96", "-h", "96", "-o", theme / "watermark.png", icon], check=True)
    # Keep console output legible when the login starts before the last service.
    args = Path("/usr/lib/bootc/kargs.d/80-maplos.toml")
    args.parent.mkdir(parents=True, exist_ok=True)
    args.write_text('kargs = ["rhgb", "quiet"]\n')
    Path("/etc/hostname").write_text("maplos\n")
    grub = Path("/etc/default/grub")
    grub.parent.mkdir(exist_ok=True)
    original = grub.read_text() if grub.is_file() else ""
    grub.write_text(re.sub(r"(?m)^GRUB_DISTRIBUTOR=.*\n?", "", original) + '\nGRUB_DISTRIBUTOR="maplOS"\n')
    subprocess.run(["plymouth-set-default-theme", "maplos"], check=True)
    kernel, = Path("/usr/lib/modules").glob("*/vmlinuz")
    archive = kernel.parent / "initramfs.img"
    subprocess.run(["dracut", "--force", "--no-hostonly", "--add", "plymouth", archive, kernel.parent.name], check=True)
    contents = subprocess.check_output(["lsinitrd", archive], text=True)
    if "themes/maplos/watermark.png" not in contents:
        raise ValueError("Boot splash missing from generated initramfs")


if __name__ == "__main__":
    apply()

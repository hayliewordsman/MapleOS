"""Apply mapl artwork to a freshly built Fedora Anaconda ISO, before checksums."""
from pathlib import Path
from runtime import rebuild
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def menu(config, version):
    # Only change human-readable captions. Fedora volume labels are used
    # verbatim by GRUB, stage2 and the bootc kickstart.
    result, count = re.subn(
        r"(?m)^(\s*(?:menuentry|submenu) '[^'\n]*?)(?:Fedora Linux 44|maplOS [0-9a-z.-]+)",
        rf"\g<1>maplOS {version}", config)
    result = result.replace("Rescue a Fedora Linux system", "Rescue a maplOS system")
    result = re.sub(r" inst\.ks=hd:LABEL=[^\s]+:/osbuild\.ks(?=\s|$)", "", result)
    if "inst.ks=" in result or "inst.stage2=" not in result:
        raise ValueError("Check installer arguments before releasing")
    if not count:
        raise ValueError("Unrecognized Fedora GRUB menu")
    return result.replace("### END /etc/grub.d/00_header ###",
                          "set menu_color_normal=white/black\n"
                          "set menu_color_highlight=black/light-gray")


def efi_range(iso):
    report = run("xorriso", "-indev", iso, "-report_el_torito", "plain",
                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    entry = re.search(r"El Torito boot img\s*:\s*\d+\s+UEFI\s+y\s+\w+\s+\S+\s+\S+\s+(\d+)\s+(\d+)", report)
    if not entry:
        raise ValueError("Missing UEFI boot image")
    size, start = int(entry[1]) * 512, int(entry[2]) * 2048
    if not (0 < size <= 64 * 1024**2 and start > 0 and start + size <= iso.stat().st_size):
        raise ValueError("Unexpected EFI boot image extent")
    return start, size, "/images/efiboot.img" in report


def brand(iso, tmp):
    if not iso.is_file() or iso.is_symlink() or iso.name != "install.iso":
        raise ValueError("Expected the generated bootiso/install.iso")
    style = (ROOT / "shell/MapleUI/Style.qml").read_text()
    version = re.search(r'property string version: "([0-9a-z.-]+)"', style)[1]
    # Keep the input intact until the replacement ISO passes all checks.
    target = tmp / "mapl.iso"
    mappings = []
    def extract(name):
        local = tmp / name.strip("/").replace("/", "-")
        run("xorriso", "-osirrox", "on", "-indev", iso, "-extract", name, local)
        local.chmod(0o644)
        return local

    stage = extract("/images/install.img")
    initrd = extract("/images/pxeboot/initrd.img")
    base = extract("/osbuild-base.ks").read_text()
    rebuild(stage, initrd, tmp, version, base)
    mappings.extend(["-map", stage, "/images/install.img", "-map", initrd, "/images/pxeboot/initrd.img",
                     "-rm", "/osbuild.ks", "/osbuild-base.ks", "--"])
    listing = run("xorriso", "-indev", iso, "-find", "/", "-type", "f", "-exec", "echo",
                  stdout=subprocess.PIPE, text=True).stdout
    paths = {line.strip("'") for line in listing.splitlines()}
    if "/images/product.img" in paths:
        # Only the Beta 1 rehearsal media carries the previous product overlay.
        if "maplOS 1.0.0-beta.1" not in extract("/EFI/BOOT/grub.cfg").read_text():
            raise ValueError("Review upstream product image")
        mappings.extend(["-rm", "/images/product.img", "--"])
    configs = {}
    for name in ("/EFI/BOOT/grub.cfg", "/EFI/BOOT/BOOT.cfg", "/boot/grub2/grub.cfg"):
        if name not in paths:
            continue
        local = extract(name)
        local.write_text(menu(local.read_text(), version))
        mappings.extend(["-map", local, name])
        if name.startswith("/EFI/"):
            configs[name] = local
    if "/EFI/BOOT/grub.cfg" not in configs:
        raise ValueError("Missing installer GRUB configuration")
    # Both platforms carry FAT media. On x86 the boot catalogue points to
    # an appended GPT partition, separate from the ISO filesystem copy.
    start, size, embedded = efi_range(iso)
    esp = tmp / "efi.img"
    with iso.open("rb") as src:
        src.seek(start)
        esp.write_bytes(src.read(size))
    for name, local in configs.items():
        run("mcopy", "-o", "-i", esp, local, "::" + name)
    if esp.stat().st_size != size:
        raise ValueError("FAT image changed size")
    # Replacing the catalogue's own file before replay detaches it on ARM.
    if not embedded and "/images/efiboot.img" in paths:
        mappings.extend(["-map", esp, "/images/efiboot.img"])
    run("xorriso", "-indev", iso, "-outdev", target, "-overwrite", "on",
        *mappings, "-boot_image", "any", "replay")
    offset, length, _ = efi_range(target)
    if size != length:
        raise ValueError("EFI boot catalogue size changed")
    with target.open("r+b") as data:
        data.seek(offset)
        if data.read(size) != esp.read_bytes():
            # Only replace the original, byte-identical FAT image.
            with iso.open("rb") as original:
                original.seek(start)
                data.seek(offset)
                if data.read(size) != original.read(size):
                    raise ValueError("Unexpected EFI content")
            data.seek(offset)
            data.write(esp.read_bytes())
    import filecmp
    for name, source in [("/images/install.img", stage), ("/images/pxeboot/initrd.img", initrd), *configs.items()]:
        check = tmp / "check.img"
        run("xorriso", "-osirrox", "on", "-indev", target, "-extract", name, check)
        if not filecmp.cmp(source, check, shallow=False):
            raise ValueError("Installer file did not round-trip: " + name)
        check.unlink()
    run("implantisomd5", "--force", target)
    run("checkisomd5", target)
    target.replace(iso)
    print(f"Verified maplOS {version} installer branding and media checksum")


if __name__ == "__main__":
    image = Path(sys.argv[1]).absolute()
    with tempfile.TemporaryDirectory(dir=image.parent) as folder:
        brand(image, Path(folder))

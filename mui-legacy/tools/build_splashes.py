#!/usr/bin/env python3
"""Generate crisp splash screen center-lockup PNGs for every mUI legacy app.

Naming rule:
- Standard apps: `legacy` (Fraunces SemiBold) + lowercase `productname` (DM Sans Medium)
- Launcher: `m` (Fraunces SemiBold) + `UI legacy` (DM Sans Medium)
- localtalk: `local` (Fraunces SemiBold) + `talk` (DM Sans Medium)
- mapl office suite: `mapl` (Fraunces SemiBold) + `office <module> legacy` (DM Sans Medium)
- Footer on every splash: `from [leaf] mapl`
Sized at 420x420 transparent RGBA so Android <layer-list> `android:gravity="center"`
renders cleanly in BOTH portrait and landscape with zero stretching or cropping.
"""

from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
MUI = REPO_ROOT / "mui-legacy"
BRAND = MUI / "branding"
FONTS = MUI / "vendor" / "mapl" / "fonts"
ICONS = BRAND / "icons" / "android"
OUT_DIR = BRAND / "splashes"
LEAF_SVG = REPO_ROOT / "shell" / "maple.svg"

# (icon_slug, line1_serif, line1_sans, line2_sans_or_empty, app_dir)
APPS = [
    ("mui_launcher", "m", "UI legacy", "", "MaplLauncher"),
    ("mapl_settings", "legacy ", "settings", "", "MaplSettings"),
    ("mapl_share", "legacy ", "share", "", "MaplShare"),
    ("localtalk", "local", "talk", "", "LocalTalk"),
    ("mapl_browser", "legacy ", "browser", "", "MaplBrowser"),
    ("mapl_notes", "legacy ", "notes", "", "MaplNotes"),
    ("mapl_office_writer", "mapl ", "office", "writer legacy", "MaplOfficeWriter"),
    ("mapl_office_calc", "mapl ", "office", "calc legacy", "MaplOfficeCalc"),
    ("mapl_office_impress", "mapl ", "office", "impress legacy", "MaplOfficeImpress"),
    ("mapl_music", "legacy ", "music", "", "MaplMusic"),
    ("legacy_podcasts", "legacy ", "podcasts", "", "MaplPodcasts"),
    ("mapl_files", "legacy ", "files", "", "MaplFiles"),
    ("mapl_terminal", "legacy ", "terminal", "", "MaplTerminal"),
    ("mapl_mail", "legacy ", "mail", "", "MaplMail"),
    ("mapl_vnc", "legacy ", "vnc", "", "MaplVnc"),
    ("mapl_clock", "legacy ", "clock", "", "MaplClock"),
    ("mapl_calculator", "legacy ", "calculator", "", "MaplCalculator"),
    ("mapl_gallery", "legacy ", "gallery", "", "MaplGallery"),
    ("mapl_keyboard", "legacy ", "keyboard", "", "MaplKeyboard"),
]


def render_leaf(size: int) -> Image.Image:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        p = Path(tmp.name)
    try:
        subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), str(LEAF_SVG), "-o", str(p)], check=True)
        return Image.open(p).convert("RGBA")
    finally:
        p.unlink(missing_ok=True)


def make_splash_mark(slug: str, stem: str, prod: str, sub: str, dark: bool, leaf: Image.Image) -> Image.Image:
    w, h = 420, 420
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)

    ink = (245, 234, 224, 255) if dark else (48, 32, 28, 255)
    muted = (207, 189, 178, 255) if dark else (100, 79, 72, 255)
    accent = (228, 155, 130, 255) if dark else (151, 63, 41, 255)

    icon = Image.open(ICONS / slug / "drawable-xxhdpi" / "ic_launcher.png").convert("RGBA")
    icon = icon.resize((148, 148), Image.Resampling.LANCZOS)
    im.paste(icon, ((w - 148) // 2, 36 if sub else 48), icon)

    f_stem = ImageFont.truetype(str(FONTS / "Fraunces-SemiBold.ttf"), 36)
    f_prod = ImageFont.truetype(str(FONTS / "DMSans-Medium.ttf"), 36)
    f_sub = ImageFont.truetype(str(FONTS / "DMSans-Medium.ttf"), 24)
    f_from = ImageFont.truetype(str(FONTS / "DMSans-Regular.ttf"), 18)
    f_mapl = ImageFont.truetype(str(FONTS / "Fraunces-SemiBold.ttf"), 22)

    sw = draw.textlength(stem, font=f_stem)
    pw = draw.textlength(prod, font=f_prod)
    tx = (w - (sw + pw)) / 2
    ty = 200 if sub else 216
    draw.text((tx, ty), stem, font=f_stem, fill=ink)
    draw.text((tx + sw, ty + 3), prod, font=f_prod, fill=ink)

    if sub:
        sub_w = draw.textlength(sub, font=f_sub)
        draw.text(((w - sub_w) / 2, ty + 48), sub, font=f_sub, fill=accent)

    # Subtle `from [leaf] mapl` footer lockup
    fw = draw.textlength("from ", font=f_from)
    mw = draw.textlength("mapl", font=f_mapl)
    lw = leaf.width
    total = fw + lw + 6 + mw
    fx = (w - total) / 2
    fy = 336 if sub else 320
    draw.text((fx, fy + 4), "from ", font=f_from, fill=muted)
    im.paste(leaf, (int(fx + fw), fy), leaf)
    draw.text((fx + fw + lw + 6, fy), "mapl", font=f_mapl, fill=muted)
    return im


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    leaf = render_leaf(26)
    for slug, stem, prod, sub, app_dir in APPS:
        light_img = make_splash_mark(slug, stem, prod, sub, False, leaf)
        dark_img = make_splash_mark(slug, stem, prod, sub, True, leaf)
        light_img.save(OUT_DIR / f"{slug}_splash_light.png")
        dark_img.save(OUT_DIR / f"{slug}_splash_dark.png")

        # Copy directly into native app res/drawable-nodpi/
        if app_dir not in ("MaplBrowser", "MaplMail", "MaplPodcasts"):
            dst = MUI / "apps" / app_dir / "res" / "drawable-nodpi"
            dst.mkdir(parents=True, exist_ok=True)
            light_img.save(dst / "mapl_splash_mark.png")
            dark_img.save(dst / "mapl_splash_mark_dark.png")
    print(f"Generated {len(APPS) * 2} splash lockups in {OUT_DIR}")


if __name__ == "__main__":
    main()

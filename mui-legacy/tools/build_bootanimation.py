#!/usr/bin/env python3
"""Build the mUI legacy Android bootanimation.zip and portrait/landscape previews.

Design goals:
- Primarily portrait (800x1280), landscape-friendly on 1280x800 and 1024x600:
  Every visual element sits inside the central 540px vertical safe band
  (y = 370..910 on the 800x1280 canvas) so rotating to landscape NEVER crops
  the mapl leaf, the mUI legacy wordmark, the spinning wheel, or "from mapl".
- Dark-mapl background (#30201c, exact match to muilegacyfrommapl.png).
- Light-mapl spinning wheel (#f5eae0 cream arc with #e49b82 maple tip on
  #493a37 track), inspired by MapleOS desktop SessionReview.qml.
- Stored with ZIP_STORED (uncompressed) as required by Android 4.2.2
  frameworks/base/cmds/bootanimation/BootAnimation.cpp.
"""

from pathlib import Path
import math
import subprocess
import tempfile
import zipfile
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[2]
BRAND_DIR = REPO_ROOT / "mui-legacy" / "branding"
MEDIA_DIR = REPO_ROOT / "mui-legacy" / "vendor" / "mapl" / "media"
LOGO_SRC = BRAND_DIR / "muilegacyfrommapl.png"
LEAF_SVG = REPO_ROOT / "shell" / "maple.svg"

WIDTH, HEIGHT = 800, 1280
FPS = 30
BG_RGB = (48, 32, 28)       # #30201c dark-mapl (matches attached logo)
BG_RGBA = (*BG_RGB, 255)
CREAM = (245, 234, 224, 255)  # #f5eae0 light-mapl ink
MAPLE = (228, 155, 130, 255)  # #e49b82 maple accent
TRACK = (73, 58, 55, 255)     # #493a37 dark-mapl raised track


def trim_against_bg(img: Image.Image, bg=BG_RGB, tol: int = 16) -> Image.Image:
    rgb = img.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if abs(r - bg[0]) > tol or abs(g - bg[1]) > tol or abs(b - bg[2]) > tol:
                if x < min_x:
                    min_x = x
                if y < min_y:
                    min_y = y
                if x > max_x:
                    max_x = x
                if y > max_y:
                    max_y = y
    pad = 4
    box = (
        max(0, min_x - pad),
        max(0, min_y - pad),
        min(w, max_x + pad + 1),
        min(h, max_y + pad + 1),
    )
    return img.crop(box)


def render_leaf_png(size: int) -> Image.Image:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        subprocess.run(
            ["rsvg-convert", "-w", str(size), "-h", str(size), str(LEAF_SVG), "-o", str(tmp_path)],
            check=True,
        )
        return Image.open(tmp_path).convert("RGBA")
    finally:
        tmp_path.unlink(missing_ok=True)


def draw_spinner(size: int, angle_deg: float, alpha_scale: float = 1.0) -> Image.Image:
    """Draw a smooth anti-aliased light-mapl spinning wheel (4x supersampled)."""
    ss = 4
    s = size * ss
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    margin = 10 * ss
    stroke = 7 * ss
    bbox = [margin, margin, s - margin, s - margin]

    def scaled(col):
        return (col[0], col[1], col[2], int(col[3] * alpha_scale))

    # Subtle ring track
    draw.arc(bbox, start=0, end=360, fill=scaled(TRACK), width=stroke)

    # Smooth light-mapl arc (220 degrees) with rounded endcaps
    sweep = 220.0
    start = angle_deg % 360.0
    end = start + sweep
    draw.arc(bbox, start=start, end=end, fill=scaled(CREAM), width=stroke)
    # Terracotta maple highlight on the leading 48 degrees
    draw.arc(bbox, start=end - 48.0, end=end, fill=scaled(MAPLE), width=stroke)

    # Rounded caps at start and end of arc
    cx = cy = s / 2.0
    r = (s / 2.0) - margin - (stroke / 2.0)
    cap_r = stroke / 2.0
    for deg, col in ((start, CREAM), (end, MAPLE)):
        rad = math.radians(deg)
        px = cx + r * math.cos(rad)
        py = cy + r * math.sin(rad)
        draw.ellipse([px - cap_r, py - cap_r, px + cap_r, py + cap_r], fill=scaled(col))

    return im.resize((size, size), Image.Resampling.LANCZOS)


def apply_alpha(img: Image.Image, alpha: float) -> Image.Image:
    if alpha >= 0.999:
        return img
    rgba = img.convert("RGBA").copy()
    r, g, b, a = rgba.split()
    a = a.point(lambda v: int(v * alpha))
    return Image.merge("RGBA", (r, g, b, a))


def strip_bg_to_alpha(img: Image.Image, bg=BG_RGB) -> Image.Image:
    """Make exact background pixels transparent for clean compositing onto BG_RGB."""
    rgba = img.convert("RGBA")
    out = Image.new("RGBA", rgba.size)
    src = rgba.load()
    dst = out.load()
    for y in range(rgba.height):
        for x in range(rgba.width):
            r, g, b, a = src[x, y]
            dist = max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2]))
            if dist <= 3:
                dst[x, y] = (r, g, b, 0)
            else:
                dst[x, y] = (r, g, b, a)
    return out


def compose_frame(
    leaf: Image.Image,
    mui_logo: Image.Image,
    from_mapl: Image.Image,
    angle_deg: float,
    logo_alpha: float,
    spinner_alpha: float,
    footer_alpha: float,
) -> Image.Image:
    """Compose an 800x1280 frame with all content inside y=370..910 (540px band)."""
    frame = Image.new("RGB", (WIDTH, HEIGHT), BG_RGB)

    # Vertical layout centered at y = 640 (total height ~504px -> y=388..892):
    #   Leaf mark:        88x88   at y = 390..478
    #   mUI legacy logo:  310x168 at y = 496..664
    #   Spinning wheel:   68x68   at y = 706..774
    #   from [leaf] mapl: 210x90  at y = 808..898
    # In 1280x800 landscape (visible y = 240..1040): 150px top & 142px bottom margin!
    # In 1024x600 landscape (visible y = 340..940):   50px top &  42px bottom margin!
    cx = WIDTH // 2

    if logo_alpha > 0.01:
        l_img = apply_alpha(leaf, logo_alpha)
        frame.paste(l_img, (cx - l_img.width // 2, 390), l_img)

        m_img = apply_alpha(mui_logo, logo_alpha)
        frame.paste(m_img, (cx - m_img.width // 2, 498), m_img)

    if spinner_alpha > 0.01:
        sp = draw_spinner(68, angle_deg, spinner_alpha)
        frame.paste(sp, (cx - sp.width // 2, 708), sp)

    if footer_alpha > 0.01:
        f_img = apply_alpha(from_mapl, footer_alpha)
        frame.paste(f_img, (cx - f_img.width // 2, 810), f_img)

    return frame


def main() -> None:
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    raw = Image.open(LOGO_SRC).convert("RGBA")

    # Split attached logo cleanly using detected bands:
    #   top half:    mUI + legacy   (y=80..640)
    #   bottom half: from + mapl    (y=720..960)
    mui_raw = trim_against_bg(raw.crop((0, 80, raw.width, 640)))
    from_raw = trim_against_bg(raw.crop((0, 720, raw.width, 960)))

    mui_w = 310
    mui_h = int(round(mui_raw.height * (mui_w / mui_raw.width)))
    mui_logo = strip_bg_to_alpha(mui_raw.resize((mui_w, mui_h), Image.Resampling.LANCZOS))

    from_w = 200
    from_h = int(round(from_raw.height * (from_w / from_raw.width)))
    from_mapl = strip_bg_to_alpha(from_raw.resize((from_w, from_h), Image.Resampling.LANCZOS))

    leaf = render_leaf_png(86)

    zip_path = MEDIA_DIR / "bootanimation.zip"
    desc_txt = f"{WIDTH} {HEIGHT} {FPS}\np 1 0 part0\np 0 0 part1\n"

    # part0: 18 frames (0.6s) smooth ease-out fade-in
    part0_frames = 18
    # part1: 36 frames (1.2s) seamless 360-degree rotation loop
    part1_frames = 36

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("desc.txt", desc_txt)

        for i in range(part0_frames):
            t = (i + 1) / part0_frames
            ease = 1.0 - (1.0 - t) ** 3
            spinner_t = max(0.0, (t - 0.35) / 0.65)
            angle = -90.0 + (i * (360.0 / part1_frames))
            frame = compose_frame(leaf, mui_logo, from_mapl, angle, ease, spinner_t, ease)
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp_path = Path(tmp.name)
            try:
                frame.save(tmp_path, format="PNG", optimize=True)
                zf.write(tmp_path, f"part0/{i:04d}.png")
            finally:
                tmp_path.unlink(missing_ok=True)

        preview_frame = None
        for i in range(part1_frames):
            angle = (-90.0 + (part0_frames + i) * (360.0 / part1_frames)) % 360.0
            frame = compose_frame(leaf, mui_logo, from_mapl, angle, 1.0, 1.0, 1.0)
            if i == 8:
                preview_frame = frame
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp_path = Path(tmp.name)
            try:
                frame.save(tmp_path, format="PNG", optimize=True)
                zf.write(tmp_path, f"part1/{i:04d}.png")
            finally:
                tmp_path.unlink(missing_ok=True)

    # Save visual verification previews (portrait 800x1280 + simulated landscape 1024x600 & 1280x800)
    assert preview_frame is not None
    preview_frame.save(BRAND_DIR / "boot-preview-portrait.png")

    # Simulate worst-case 1024x600 landscape screen (center 600px vertical crop padded to 1024w)
    land = Image.new("RGB", (1024, 600), BG_RGB)
    crop_600 = preview_frame.crop((0, (HEIGHT - 600) // 2, WIDTH, (HEIGHT + 600) // 2))
    land.paste(crop_600, ((1024 - WIDTH) // 2, 0))
    land.save(BRAND_DIR / "boot-preview-landscape.png")

    print(f"Built {zip_path} ({zip_path.stat().st_size // 1024} KB, {part0_frames + part1_frames} frames)")


if __name__ == "__main__":
    main()

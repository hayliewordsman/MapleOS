#!/usr/bin/env python3
"""Generate unique mapl-themed app icons (SVG + multi-DPI Android PNGs) and showcase.

Follows mUI legacy product guidelines:
- Wordmark: `mapl` in Fraunces SemiBold + lowercase `productname` in DM Sans Medium
- Cohesive MapleOS rounded-squircle tiles with warm Canadian autumn palette
- `mapl share`: maple leaf with Wi-Fi waves (NO speech bubble)
- `localtalk`: companion leaf-in-speech-bubble with Wi-Fi waves
"""

from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
BRAND_DIR = REPO_ROOT / "mui-legacy" / "branding"
SVG_DIR = BRAND_DIR / "icons" / "svg"
RES_DIR = BRAND_DIR / "icons" / "android"
FONTS_DIR = REPO_ROOT / "mui-legacy" / "vendor" / "mapl" / "fonts"

# Standard Android 4.2.2 launcher icon DPI buckets
DPIS = {
    "drawable-mdpi": 48,
    "drawable-hdpi": 72,
    "drawable-xhdpi": 96,
    "drawable-xxhdpi": 144,
}

# Reusable miniature maple leaf path (centered roughly in 0..40)
LEAF_PATH = "M20 2l4 9 5-3-2 13 6-6 1 4 5-1-3 7 2 1-11 6-6-2 1 8h-3l.5-8-7 2L2 26l3-2-4-7 6 2 1-4 6 6-2-13 5 3z"
VEIN_PATH = "M20 11l1 13 8-4-8 7-1 5-1-5-8-7 8 4z"


def tile_svg(bg_top: str, bg_bot: str, border: str, inner: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{bg_top}"/>
      <stop offset="100%" stop-color="{bg_bot}"/>
    </linearGradient>
    <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.28"/>
      <stop offset="55%" stop-color="#ffffff" stop-opacity="0.0"/>
    </linearGradient>
  </defs>
  <rect x="6" y="6" width="116" height="116" rx="32" fill="url(#bg)" stroke="{border}" stroke-width="2.5"/>
  <rect x="7" y="7" width="114" height="114" rx="31" fill="url(#sheen)"/>
  {inner}
</svg>
"""


# Unique SVG icons for every built-in mUI legacy app
APPS = [
    (
        "mapl_share",
        "legacy",
        "share",
        "MaplShare",
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108">
  <!-- Exact localtalk leaf + Lucide Wi-Fi without the speech bubble -->
  <path transform="translate(6 4) scale(2.4)" fill="#a76756" d="{LEAF_PATH}"/>
  <path transform="translate(8 6) scale(2.3)" fill="#e49b82" d="{LEAF_PATH}"/>
  <g transform="translate(34.5 38) scale(1.62)" fill="none" stroke="#fffaf4" stroke-width="2.4" stroke-linecap="round">
    <path d="M12 20h.01" />
    <path d="M2 8.82a15 15 0 0 1 20 0" />
    <path d="M5 12.859a10 10 0 0 1 14 0" />
    <path d="M8.5 16.429a5 5 0 0 1 7 0" />
  </g>
</svg>
""",
    ),
    (
        "localtalk",
        "local",
        "talk",
        "LocalTalk",
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108">
  <!-- Official localtalk v0.5 leaf-wifi bubble from feature/localtalk -->
  <path fill="#a76756" d="M29 7H79Q104 7 104 32V63Q104 88 79 88H47L21 103Q16 105 18 99L21 87Q4 84 4 63V32Q4 7 29 7Z"/>
  <path transform="translate(11 5) scale(2.15)" fill="#e49b82" d="{LEAF_PATH}"/>
  <g transform="translate(35.4 33) scale(1.55)" fill="none" stroke="#fffaf4" stroke-width="2.3" stroke-linecap="round">
    <path d="M12 20h.01" />
    <path d="M2 8.82a15 15 0 0 1 20 0" />
    <path d="M5 12.859a10 10 0 0 1 14 0" />
    <path d="M8.5 16.429a5 5 0 0 1 7 0" />
  </g>
</svg>
""",
    ),
    (
        "mapl_browser",
        "legacy",
        "browser",
        "MaplBrowser",
        tile_svg(
            "#fae2d4",
            "#e8bda9",
            "#cf9379",
            f"""
            <!-- Gecko/Firefox-inspired warm compass globe with subtle maple leaf tail -->
            <circle cx="64" cy="64" r="37" fill="#fffaf4" stroke="#973f29" stroke-width="5.5"/>
            <ellipse cx="64" cy="64" rx="18" ry="37" fill="none" stroke="#c97b5f" stroke-width="3.5"/>
            <line x1="27" y1="64" x2="101" y2="64" stroke="#c97b5f" stroke-width="3.5"/>
            <polygon points="86,42 68,70 42,86 60,58" fill="#973f29"/>
            <circle cx="64" cy="64" r="5" fill="#fffaf4"/>
            <g transform="translate(77, 74) scale(0.62)">
              <path fill="#e49b82" stroke="#973f29" stroke-width="2" d="{LEAF_PATH}"/>
            </g>
            """,
        ),
    ),
    (
        "mapl_notes",
        "legacy",
        "notes",
        "MaplNotes",
        tile_svg(
            "#f7ead5",
            "#ead4b0",
            "#cfa974",
            f"""
            <!-- Paper page with terracotta spine, ruled lines & Fraunces heading accent -->
            <rect x="30" y="24" width="68" height="80" rx="12" fill="#fffaf4" stroke="#775019" stroke-width="4.5"/>
            <rect x="30" y="24" width="14" height="80" rx="6" fill="#973f29"/>
            <line x1="54" y1="45" x2="86" y2="45" stroke="#775019" stroke-width="5" stroke-linecap="round"/>
            <line x1="54" y1="60" x2="86" y2="60" stroke="#c4a688" stroke-width="4" stroke-linecap="round"/>
            <line x1="54" y1="74" x2="78" y2="74" stroke="#c4a688" stroke-width="4" stroke-linecap="round"/>
            <circle cx="56" cy="89" r="3.5" fill="#475f37"/>
            <line x1="65" y1="89" x2="84" y2="89" stroke="#475f37" stroke-width="4" stroke-linecap="round"/>
            """,
        ),
    ),
    (
        "mapl_office_writer",
        "mapl office",
        "writer legacy",
        "MaplOfficeWriter",
        tile_svg(
            "#dde9f1",
            "#c2d8e8",
            "#8db0c7",
            f"""
            <!-- Crisp document sheet with terracotta headline bar & ruled prose -->
            <rect x="28" y="22" width="72" height="84" rx="12" fill="#fffaf4" stroke="#305065" stroke-width="4.5"/>
            <rect x="40" y="34" width="48" height="10" rx="3.5" fill="#973f29"/>
            <line x1="40" y1="56" x2="88" y2="56" stroke="#305065" stroke-width="4.5" stroke-linecap="round"/>
            <line x1="40" y1="69" x2="88" y2="69" stroke="#8db0c7" stroke-width="4" stroke-linecap="round"/>
            <line x1="40" y1="82" x2="72" y2="82" stroke="#8db0c7" stroke-width="4" stroke-linecap="round"/>
            <g transform="translate(76, 76) scale(0.62)">
              <path fill="#973f29" d="{LEAF_PATH}"/>
            </g>
            """,
        ),
    ),
    (
        "mapl_office_calc",
        "mapl office",
        "calc legacy",
        "MaplOfficeCalc",
        tile_svg(
            "#e2eed9",
            "#c4dbb4",
            "#8fb07a",
            f"""
            <!-- Crisp spreadsheet grid with terracotta active cell & sage header -->
            <rect x="24" y="26" width="80" height="76" rx="12" fill="#fffaf4" stroke="#35532c" stroke-width="4.5"/>
            <rect x="26" y="28" width="76" height="18" rx="8" fill="#475f37"/>
            <line x1="52" y1="46" x2="52" y2="100" stroke="#c4dbb4" stroke-width="3.5"/>
            <line x1="78" y1="46" x2="78" y2="100" stroke="#c4dbb4" stroke-width="3.5"/>
            <line x1="26" y1="64" x2="102" y2="64" stroke="#c4dbb4" stroke-width="3.5"/>
            <line x1="26" y1="82" x2="102" y2="82" stroke="#c4dbb4" stroke-width="3.5"/>
            <rect x="54" y="66" width="22" height="14" rx="2" fill="#f3d6c8" stroke="#973f29" stroke-width="2.5"/>
            <g transform="translate(78, 76) scale(0.58)">
              <path fill="#973f29" d="{LEAF_PATH}"/>
            </g>
            """,
        ),
    ),
    (
        "mapl_office_impress",
        "mapl office",
        "impress legacy",
        "MaplOfficeImpress",
        tile_svg(
            "#fae2d4",
            "#ecc2aa",
            "#cf9379",
            f"""
            <!-- Presentation slide board on warm stand with headline & bar chart -->
            <line x1="64" y1="88" x2="64" y2="104" stroke="#762e1e" stroke-width="5" stroke-linecap="round"/>
            <line x1="46" y1="104" x2="82" y2="104" stroke="#762e1e" stroke-width="5" stroke-linecap="round"/>
            <rect x="22" y="26" width="84" height="62" rx="11" fill="#fffaf4" stroke="#762e1e" stroke-width="4.5"/>
            <rect x="34" y="37" width="44" height="8" rx="3" fill="#973f29"/>
            <rect x="34" y="54" width="10" height="22" rx="2.5" fill="#e49b82"/>
            <rect x="49" y="48" width="10" height="28" rx="2.5" fill="#973f29"/>
            <rect x="64" y="60" width="10" height="16" rx="2.5" fill="#475f37"/>
            <g transform="translate(76, 54) scale(0.60)">
              <path fill="#973f29" d="{LEAF_PATH}"/>
            </g>
            """,
        ),
    ),
    (
        "legacy_podcasts",
        "legacy",
        "podcasts",
        "MaplPodcasts",
        tile_svg(
            "#efe1f2",
            "#dac2e0",
            "#ad88b7",
            f"""
            <!-- Warm broadcast antenna & concentric podcast waves with maple heart -->
            <circle cx="64" cy="58" r="32" fill="none" stroke="#973f29" stroke-width="4.5" stroke-dasharray="145 56" stroke-dashoffset="28" stroke-linecap="round"/>
            <circle cx="64" cy="58" r="20" fill="none" stroke="#6b3e76" stroke-width="4.5" stroke-dasharray="90 36" stroke-dashoffset="18" stroke-linecap="round"/>
            <circle cx="64" cy="58" r="9.5" fill="#973f29"/>
            <path d="M56 96 L64 70 L72 96 Z" fill="#6b3e76"/>
            <g transform="translate(80, 78) scale(0.55)">
              <path fill="#973f29" d="{LEAF_PATH}"/>
            </g>
            """,
        ),
    ),
    (
        "mapl_music",
        "legacy",
        "music",
        "MaplMusic",
        tile_svg(
            "#e4eedb",
            "#c9dcb9",
            "#97b183",
            """
            <!-- Warm acoustic headphones + treble dot -->
            <path d="M32 70 V62 A32 32 0 0 1 96 62 V70" fill="none" stroke="#35532c" stroke-width="8" stroke-linecap="round"/>
            <rect x="26" y="64" width="18" height="32" rx="9" fill="#973f29"/>
            <rect x="84" y="64" width="18" height="32" rx="9" fill="#973f29"/>
            <path d="M54 78 V56 L74 51 V73" fill="none" stroke="#35532c" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
            <circle cx="50" cy="80" r="6" fill="#35532c"/>
            <circle cx="70" cy="75" r="6" fill="#35532c"/>
            """,
        ),
    ),
    (
        "mapl_files",
        "legacy",
        "files",
        "MaplFiles",
        tile_svg(
            "#f4e6cf",
            "#e5cda6",
            "#c6a36e",
            f"""
            <!-- Warm Canadian birch folder with embossed leaf -->
            <path d="M22 40 A10 10 0 0 1 32 30 H54 L63 40 H96 A10 10 0 0 1 106 50 V88 A10 10 0 0 1 96 98 H32 A10 10 0 0 1 22 88 Z"
                  fill="#973f29"/>
            <rect x="22" y="46" width="84" height="52" rx="10" fill="#fffaf4" stroke="#775019" stroke-width="4.5"/>
            <g transform="translate(49, 57) scale(0.75)">
              <path fill="#e49b82" d="{LEAF_PATH}"/>
              <path fill="#775019" d="{VEIN_PATH}"/>
            </g>
            """,
        ),
    ),
    (
        "mapl_terminal",
        "legacy",
        "terminal",
        "MaplTerminal",
        tile_svg(
            "#3a2926",
            "#211d1e",
            "#5b3a34",
            """
            <!-- Dark espresso terminal prompt in warm maple & amber -->
            <rect x="22" y="28" width="84" height="72" rx="12" fill="#191617" stroke="#e49b82" stroke-width="4"/>
            <circle cx="35" cy="39" r="3.5" fill="#e49b82"/>
            <circle cx="47" cy="39" r="3.5" fill="#dfb87d"/>
            <circle cx="59" cy="39" r="3.5" fill="#b2c3a1"/>
            <path d="M36 60 L52 72 L36 84" fill="none" stroke="#e49b82" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>
            <line x1="60" y1="84" x2="86" y2="84" stroke="#f5eae0" stroke-width="6.5" stroke-linecap="round"/>
            """,
        ),
    ),
    (
        "mapl_mail",
        "legacy",
        "mail",
        "MaplMail",
        tile_svg(
            "#eedff1",
            "#dac1e0",
            "#b38fb9",
            f"""
            <!-- Warm envelope with terracotta maple seal -->
            <rect x="22" y="34" width="84" height="60" rx="12" fill="#fffaf4" stroke="#5d3860" stroke-width="4.5"/>
            <path d="M26 40 L64 68 L102 40" fill="none" stroke="#5d3860" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
            <circle cx="64" cy="68" r="14" fill="#973f29"/>
            <g transform="translate(54, 58) scale(0.5)">
              <path fill="#fffaf4" d="{LEAF_PATH}"/>
            </g>
            """,
        ),
    ),
    (
        "mapl_vnc",
        "legacy",
        "vnc",
        "MaplVnc",
        tile_svg(
            "#dce9f1",
            "#bfd5e5",
            "#89a9c1",
            """
            <!-- Remote desktop display + nested window + signal link -->
            <rect x="22" y="28" width="84" height="58" rx="11" fill="#30201c" stroke="#305065" stroke-width="4.5"/>
            <rect x="33" y="38" width="40" height="28" rx="5" fill="#fffaf4"/>
            <rect x="55" y="48" width="40" height="28" rx="5" fill="#e49b82" stroke="#30201c" stroke-width="3"/>
            <line x1="64" y1="86" x2="64" y2="99" stroke="#305065" stroke-width="6" stroke-linecap="round"/>
            <line x1="44" y1="99" x2="84" y2="99" stroke="#305065" stroke-width="6" stroke-linecap="round"/>
            """,
        ),
    ),
    (
        "mapl_settings",
        "legacy",
        "settings",
        "MaplSettings",
        tile_svg(
            "#f0e3da",
            "#dfcabd",
            "#bba091",
            """
            <!-- Tactile precision sliders in maple tones -->
            <line x1="30" y1="42" x2="98" y2="42" stroke="#644f48" stroke-width="6" stroke-linecap="round"/>
            <circle cx="52" cy="42" r="10" fill="#973f29" stroke="#fffaf4" stroke-width="3.5"/>
            <line x1="30" y1="64" x2="98" y2="64" stroke="#644f48" stroke-width="6" stroke-linecap="round"/>
            <circle cx="80" cy="64" r="10" fill="#475f37" stroke="#fffaf4" stroke-width="3.5"/>
            <line x1="30" y1="86" x2="98" y2="86" stroke="#644f48" stroke-width="6" stroke-linecap="round"/>
            <circle cx="46" cy="86" r="10" fill="#775019" stroke="#fffaf4" stroke-width="3.5"/>
            """,
        ),
    ),
    (
        "mapl_clock",
        "legacy",
        "clock",
        "MaplClock",
        tile_svg(
            "#f5eae0",
            "#e5d3c4",
            "#c3a996",
            """
            <circle cx="64" cy="64" r="38" fill="#fffaf4" stroke="#30201c" stroke-width="5"/>
            <line x1="64" y1="64" x2="64" y2="40" stroke="#30201c" stroke-width="5.5" stroke-linecap="round"/>
            <line x1="64" y1="64" x2="82" y2="72" stroke="#973f29" stroke-width="5.5" stroke-linecap="round"/>
            <circle cx="64" cy="64" r="5" fill="#973f29"/>
            """,
        ),
    ),
    (
        "mapl_calculator",
        "legacy",
        "calculator",
        "MaplCalculator",
        tile_svg(
            "#f2e5d5",
            "#e2cdb3",
            "#c2a684",
            """
            <rect x="26" y="26" width="34" height="34" rx="10" fill="#fffaf4" stroke="#644f48" stroke-width="3.5"/>
            <rect x="68" y="26" width="34" height="34" rx="10" fill="#fffaf4" stroke="#644f48" stroke-width="3.5"/>
            <rect x="26" y="68" width="34" height="34" rx="10" fill="#fffaf4" stroke="#644f48" stroke-width="3.5"/>
            <rect x="68" y="68" width="34" height="34" rx="10" fill="#973f29"/>
            <path d="M43 35 V51 M35 43 H51" stroke="#30201c" stroke-width="4.5" stroke-linecap="round"/>
            <path d="M77 43 H93" stroke="#30201c" stroke-width="4.5" stroke-linecap="round"/>
            <path d="M37 79 L49 91 M49 79 L37 91" stroke="#30201c" stroke-width="4.5" stroke-linecap="round"/>
            <path d="M77 80 H93 M77 90 H93" stroke="#fffaf4" stroke-width="4.5" stroke-linecap="round"/>
            """,
        ),
    ),
    (
        "mapl_gallery",
        "legacy",
        "gallery",
        "MaplGallery",
        tile_svg(
            "#e6ecde",
            "#cdd9be",
            "#9bb087",
            """
            <!-- Stylized North Shore mountain & warm sun -->
            <rect x="24" y="28" width="80" height="72" rx="14" fill="#fffaf4" stroke="#475f37" stroke-width="4.5"/>
            <circle cx="84" cy="48" r="9" fill="#e49b82"/>
            <path d="M28 88 L52 56 L70 76 L82 64 L100 88 Z" fill="#475f37"/>
            <path d="M28 96 V86 L52 68 L74 86 L100 78 V96 Z" fill="#973f29" opacity="0.85"/>
            """,
        ),
    ),
    (
        "mapl_keyboard",
        "legacy",
        "keyboard",
        "MaplKeyboard",
        tile_svg(
            "#f3e8dc",
            "#e3cfb9",
            "#c3a689",
            """
            <!-- Tactile mapl keycaps with terracotta Return key -->
            <rect x="20" y="34" width="88" height="60" rx="14" fill="#fffaf4" stroke="#644f48" stroke-width="4"/>
            <rect x="28" y="43" width="13" height="12" rx="3.5" fill="#e6d7c8"/>
            <rect x="45" y="43" width="13" height="12" rx="3.5" fill="#e6d7c8"/>
            <rect x="62" y="43" width="13" height="12" rx="3.5" fill="#e6d7c8"/>
            <rect x="79" y="43" width="21" height="12" rx="3.5" fill="#e49b82"/>
            <rect x="28" y="59" width="13" height="12" rx="3.5" fill="#e6d7c8"/>
            <rect x="45" y="59" width="13" height="12" rx="3.5" fill="#e6d7c8"/>
            <rect x="62" y="59" width="13" height="12" rx="3.5" fill="#e6d7c8"/>
            <rect x="79" y="59" width="21" height="12" rx="3.5" fill="#973f29"/>
            <rect x="28" y="75" width="16" height="11" rx="3.5" fill="#d9c4b0"/>
            <rect x="48" y="75" width="32" height="11" rx="3.5" fill="#d9c4b0"/>
            <rect x="84" y="75" width="16" height="11" rx="3.5" fill="#973f29"/>
            """,
        ),
    ),
    (
        "mui_launcher",
        "mUI",
        "legacy",
        "MaplLauncher",
        tile_svg(
            "#3d2a25",
            "#241916",
            "#6b473e",
            f"""
            <g transform="translate(26, 26) scale(1.9)">
              <path fill="#e49b82" d="{LEAF_PATH}"/>
              <path fill="#30201c" d="{VEIN_PATH}"/>
            </g>
            """,
        ),
    ),
]


def rasterize(svg_path: Path, png_path: Path, size: int) -> None:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["rsvg-convert", "-w", str(size), "-h", str(size), str(svg_path), "-o", str(png_path)],
        check=True,
    )


def build_showcase() -> None:
    cols = 5
    rows = (len(APPS) + cols - 1) // cols
    cell_w, cell_h = 220, 210
    pad = 36
    header_h = 90
    w = pad * 2 + cols * cell_w
    h = pad * 2 + header_h + rows * cell_h

    canvas = Image.new("RGB", (w, h), (246, 239, 231))  # #f6efe7 light mapl canvas
    draw = ImageDraw.Draw(canvas)

    f_title_serif = ImageFont.truetype(str(FONTS_DIR / "Fraunces-SemiBold.ttf"), 32)
    f_title_sans = ImageFont.truetype(str(FONTS_DIR / "DMSans-Medium.ttf"), 32)
    f_sub = ImageFont.truetype(str(FONTS_DIR / "DMSans-Regular.ttf"), 17)
    f_stem = ImageFont.truetype(str(FONTS_DIR / "Fraunces-SemiBold.ttf"), 20)
    f_prod = ImageFont.truetype(str(FONTS_DIR / "DMSans-Medium.ttf"), 20)

    ink = (48, 32, 28)
    muted = (100, 79, 72)

    # Header
    draw.text((pad, pad), "m", font=f_title_serif, fill=ink)
    m_w = draw.textlength("m", font=f_title_serif)
    draw.text((pad + m_w, pad), "UI legacy  —  app icons & product wordmarks", font=f_title_sans, fill=ink)
    draw.text(
        (pad, pad + 44),
        "Wordmark rule: mapl (Fraunces SemiBold) + productname (DM Sans Medium)  ·  Light maple default",
        font=f_sub,
        fill=muted,
    )

    for idx, (slug, stem, prod, _app_dir, _svg) in enumerate(APPS):
        r, c = divmod(idx, cols)
        x0 = pad + c * cell_w
        y0 = pad + header_h + r * cell_h
        # Soft card
        draw.rounded_rectangle(
            [x0 + 8, y0 + 8, x0 + cell_w - 8, y0 + cell_h - 8],
            radius=20,
            fill=(255, 250, 244),
            outline=(234, 218, 206),
            width=2,
        )
        icon_png = RES_DIR / slug / "drawable-xxhdpi" / "ic_launcher.png"
        icon = Image.open(icon_png).convert("RGBA").resize((112, 112), Image.Resampling.LANCZOS)
        canvas.paste(icon, (x0 + (cell_w - 112) // 2, y0 + 24), icon)

        # Render two-font product wordmark centered under icon
        if slug == "mui_launcher":
            disp_stem, disp_prod = "m", "UI legacy"
        elif slug == "localtalk":
            disp_stem, disp_prod = "local", "talk"
        else:
            disp_stem, disp_prod = stem + " ", prod
        stem_w = draw.textlength(disp_stem, font=f_stem)
        prod_w = draw.textlength(disp_prod, font=f_prod)
        tx = x0 + (cell_w - (stem_w + prod_w)) / 2
        ty = y0 + 152
        draw.text((tx, ty), disp_stem, font=f_stem, fill=ink)
        draw.text((tx + stem_w, ty + 2), disp_prod, font=f_prod, fill=ink)

    out = BRAND_DIR / "icon-showcase.png"
    canvas.save(out)
    print(f"Saved icon showcase to {out}")


def main() -> None:
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    for slug, _stem, _prod, app_dir, svg_text in APPS:
        svg_path = SVG_DIR / f"{slug}.svg"
        svg_path.write_text(svg_text.strip() + "\n", encoding="utf-8")
        for dpi_name, px in DPIS.items():
            # Save in central branding directory
            rasterize(svg_path, RES_DIR / slug / dpi_name / "ic_launcher.png", px)
            # Also copy into each app's res/ directory (LocalTalk uses native drawable-nodpi/localtalk.png)
            if app_dir != "LocalTalk":
                app_res = REPO_ROOT / "mui-legacy" / "apps" / app_dir / "res" / dpi_name / "ic_launcher.png"
                rasterize(svg_path, app_res, px)
        print(f"Rasterized {slug} ({len(DPIS)} DPIs)")
    build_showcase()


if __name__ == "__main__":
    main()

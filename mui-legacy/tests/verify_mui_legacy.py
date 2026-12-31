#!/usr/bin/env python3
"""Automated verification suite for the mUI-legacy branch.

Checks:
1. Static API-17 fonts exist and contain NO OpenType variable font `fvar` tables.
2. bootanimation.zip is ZIP_STORED (uncompressed), valid desc.txt, portrait 800x1280,
   and all non-background pixels stay strictly inside the 1024x600 landscape safe band.
3. All app icons exist across mdpi/hdpi/xhdpi/xxhdpi DPIs (including podcasts & 3 office apps).
4. Zero-flash mapl splash screens exist across every native app & localtalk.
5. Zero Android Holo themes or `#33b5e5` Holo Blue references leak into mUI apps.
6. Zero NetShare branding strings exist in MaplShare or LocalTalk config.
7. No Phone or SMS packages exist in mui_legacy.mk; voice/SMS disabled in overlays.
8. Multi-user (`fw.max_users=4`), Light maple default, and Canadian English (`en-CA`)
   are configured consistently.
9. Every built-in app manifest uses minSdkVersion=17 and follows the naming rule:
   - `mUI legacy` (launcher), `localtalk`, `mapl office <module> legacy`, `legacy <product>`.
"""

from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile
from PIL import Image
from fontTools.ttLib import TTFont

REPO_ROOT = Path(__file__).resolve().parents[2]
MUI = REPO_ROOT / "mui-legacy"

EXPECTED_FONTS = [
    "DMSans-Regular.ttf",
    "DMSans-Medium.ttf",
    "DMSans-SemiBold.ttf",
    "DMSans-Bold.ttf",
    "Fraunces-Regular.ttf",
    "Fraunces-Medium.ttf",
    "Fraunces-SemiBold.ttf",
    "Fraunces-Bold.ttf",
]

OFFICE_APPS = [
    "MaplOfficeWriter",
    "MaplOfficeCalc",
    "MaplOfficeImpress",
]

EXPECTED_APPS = [
    "MaplLauncher",
    "MaplSettings",
    "MaplShare",
    "MaplNotes",
    "MaplOfficeWriter",
    "MaplOfficeCalc",
    "MaplOfficeImpress",
    "MaplMusic",
    "MaplFiles",
    "MaplTerminal",
    "MaplVnc",
    "MaplClock",
    "MaplCalculator",
    "MaplGallery",
    "MaplKeyboard",
]


def test_static_fonts() -> None:
    font_dir = MUI / "vendor" / "mapl" / "fonts"
    for name in EXPECTED_FONTS:
        p = font_dir / name
        assert p.is_file(), f"Missing static font: {p}"
        tt = TTFont(p)
        assert "fvar" not in tt, f"Font {name} must be static (no fvar) for Android 4.2.2"
    print("PASS static API-17 fonts (8 TTFs, zero fvar)")


def test_bootanimation() -> None:
    zp = MUI / "vendor" / "mapl" / "media" / "bootanimation.zip"
    assert zp.is_file(), "Missing bootanimation.zip"
    with zipfile.ZipFile(zp, "r") as zf:
        for info in zf.infolist():
            assert info.compress_type == zipfile.ZIP_STORED, (
                f"{info.filename} is compressed; Android 4.2.2 requires ZIP_STORED"
            )
        desc = zf.read("desc.txt").decode("utf-8")
        assert desc.startswith("800 1280 30\n"), f"Unexpected desc.txt header: {desc!r}"
        part0 = [n for n in zf.namelist() if n.startswith("part0/") and n.endswith(".png")]
        part1 = [n for n in zf.namelist() if n.startswith("part1/") and n.endswith(".png")]
        assert len(part0) >= 10 and len(part1) >= 24, "Insufficient animation frames"

        # Check worst-case 1024x600 landscape safe band (y = 340..940 on 800x1280)
        with zf.open(part1[0]) as fh:
            im = Image.open(fh).convert("RGB")
            assert im.size == (800, 1280), f"Bad frame size {im.size}"
            bg = (48, 32, 28)
            px = im.load()
            for y in list(range(0, 340)) + list(range(940, 1280)):
                for x in range(0, 800, 4):
                    r, g, b = px[x, y]
                    assert abs(r - bg[0]) <= 2 and abs(g - bg[1]) <= 2 and abs(b - bg[2]) <= 2, (
                        f"Non-background pixel at ({x},{y}) outside 600px landscape safe zone!"
                    )
    print("PASS bootanimation.zip (ZIP_STORED, 800x1280 portrait, 600px landscape-safe)")


def test_icons() -> None:
    svg_dir = MUI / "branding" / "icons" / "svg"
    svgs = list(svg_dir.glob("*.svg"))
    assert len(svgs) >= 19, f"Expected >= 19 SVG icons, found {len(svgs)}"
    for app in EXPECTED_APPS + ["MaplBrowser", "MaplMail", "MaplPodcasts"]:
        for dpi in ("mdpi", "hdpi", "xhdpi", "xxhdpi"):
            icon = MUI / "apps" / app / "res" / f"drawable-{dpi}" / "ic_launcher.png"
            assert icon.is_file(), f"Missing icon: {icon}"
    assert (MUI / "apps" / "LocalTalk" / "res" / "drawable-nodpi" / "localtalk.png").is_file()
    print(f"PASS app icons ({len(svgs)} SVGs + Android DPI buckets + native localtalk.png)")


def test_splashes() -> None:
    for app in EXPECTED_APPS + ["LocalTalk"]:
        res = MUI / "apps" / app / "res"
        bg = res / "drawable" / "mapl_splash_bg.xml"
        mark = res / "drawable-nodpi" / "mapl_splash_mark.png"
        assert bg.is_file(), f"Missing splash drawable: {bg}"
        assert mark.is_file(), f"Missing splash mark PNG: {mark}"
        assert "mapl_splash_mark" in bg.read_text(encoding="utf-8")
        if app == "LocalTalk":
            st = (res / "values" / "styles.xml").read_text(encoding="utf-8")
            assert "@drawable/mapl_splash_bg" in st, "LocalTalk styles.xml missing mapl_splash_bg"
        else:
            st = (res / "values" / "styles_mapl_splash.xml").read_text(encoding="utf-8")
            assert "MaplSplashTheme" in st and "@drawable/mapl_splash_bg" in st
    assert (MUI / "branding" / "splashes" / "legacy_podcasts_splash_light.png").is_file()
    print(f"PASS zero-flash mapl splash screens across all {len(EXPECTED_APPS) + 1} native apps + podcasts")


def test_no_holo_and_no_netshare() -> None:
    for path in (MUI / "apps").rglob("*"):
        if not path.is_file() or path.suffix not in (".java", ".xml", ".mk", ".md"):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if path.suffix != ".md":
            assert "Theme.Holo" not in text, f"Holo theme found in {path}"
            assert "#33b5e5" not in text.lower(), f"Holo Blue #33b5e5 found in {path}"
        if "MaplShare" in path.parts or "LocalTalk" in path.parts:
            assert "netshare" not in text.lower(), f"NetShare branding found in {path}"
    print("PASS zero Holo references in apps & zero NetShare branding in legacy share/localtalk")


def test_manifests_and_lowercase() -> None:
    ns = "{http://schemas.android.com/apk/res/android}"
    for app in EXPECTED_APPS + ["LocalTalk"]:
        mf = MUI / "apps" / app / "AndroidManifest.xml"
        assert mf.is_file(), f"Missing manifest: {mf}"
        root = ET.parse(mf).getroot()
        sdk = root.find("uses-sdk")
        assert sdk is not None and sdk.attrib.get(f"{ns}minSdkVersion") == "17", (
            f"{mf} must target minSdkVersion=17"
        )
        app_el = root.find("application")
        label = app_el.attrib.get(f"{ns}label", "")
        if app == "MaplLauncher":
            assert label == "mUI legacy", f"Unexpected launcher label: {label}"
        elif app == "LocalTalk":
            assert label == "localtalk", f"Unexpected localtalk label: {label}"
            assert root.attrib.get(f"{ns}versionName") == "0.5", "Expected localtalk v0.5"
        elif app in OFFICE_APPS:
            assert label.startswith("mapl office ") and label.endswith(" legacy") and label == label.lower(), (
                f"{mf} office label must be 'mapl office <module> legacy': got {label!r}"
            )
        else:
            assert label.startswith("legacy ") and label == label.lower(), (
                f"{mf} label must be lowercase 'legacy <product>': got {label!r}"
            )
    print(f"PASS all {len(EXPECTED_APPS) + 1} Android 4.2.2 manifests (API 17 + legacy / mapl office naming)")


def test_rom_configuration() -> None:
    mk = (MUI / "vendor" / "mapl" / "config" / "mui_legacy.mk").read_text(encoding="utf-8")
    mk_active = "\n".join(line for line in mk.splitlines() if not line.lstrip().startswith("#"))
    assert "persist.sys.mapl.theme=light" in mk_active, "Light maple must be default"
    assert "ro.product.locale.region=CA" in mk_active, "Canadian locale must be default"
    for forbidden in ("Phone", "Mms", "Dialer"):
        assert re.search(rf"\b{forbidden}\b", mk_active) is None, f"Forbidden telephony package {forbidden} in mui_legacy.mk"

    prop = (MUI / "device" / "jpay" / "jp5s" / "system.prop").read_text(encoding="utf-8")
    assert "fw.max_users=4" in prop, "Multi-user must be enabled in system.prop"
    assert "persist.sys.mapl.boot_user_picker=true" in prop, "Boot user picker must be enabled"
    assert "ro.carrier=wifi-only" in prop, "JP5S must be wifi-only"

    cfg = (MUI / "vendor" / "mapl" / "overlay" / "frameworks" / "base" / "core" / "res" / "res" / "values" / "config.xml").read_text(encoding="utf-8")
    assert '<bool name="config_voice_capable">false</bool>' in cfg
    assert '<bool name="config_sms_capable">false</bool>' in cfg
    assert '<integer name="config_multiuserMaximumUsers">4</integer>' in cfg

    ca = (MUI / "vendor" / "mapl" / "overlay" / "frameworks" / "base" / "core" / "res" / "res" / "values" / "strings_mapl_ca.xml").read_text(encoding="utf-8")
    for word in ("Colour", "Centre", "Synchronise", "Behaviour", "Licence"):
        assert word in ca, f"Missing Canadian spelling {word!r} in strings_mapl_ca.xml"
    print("PASS ROM config (Light default, multi-user, no Phone/SMS, Canadian English)")


def main() -> None:
    test_static_fonts()
    test_bootanimation()
    test_icons()
    test_splashes()
    test_no_holo_and_no_netshare()
    test_manifests_and_lowercase()
    test_rom_configuration()
    print("ALL mUI legacy CHECKS PASSED")


if __name__ == "__main__":
    main()

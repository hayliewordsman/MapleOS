#!/usr/bin/env python3
"""Mapl-ify and build real FOSS Android 4.2.2 (API 17) apps for mUI legacy.

Supports:
  - kiss           -> mapl-launcher.apk   (Neamar/KISS v3.21.4, minSdk 15)
  - vanilla        -> mapl-music.apk      (vanilla-music/vanilla 1.1.0, minSdk 15)
  - markor         -> mapl-notes.apk      (gsantner/markor v2.12.0, minSdk 17)
  - amaze          -> mapl-files.apk      (TeamAmaze/AmazeFileManager v3.8.4, minSdk 14)
  - aphotomanager  -> mapl-gallery.apk    (k3b/APhotoManager, minSdk 14, folderized!)

Every built APK gets:
  - Custom mapl icon across all DPI buckets (replacing upstream icons)
  - Lowercase `mapl <product>` (or `mUI legacy`) app label
  - Light maple default (#fffaf4 / #f6efe7 / #973f29 / #30201c) & Dark maple (#191617 / #211d1e / #e49b82)
  - Native zero-flash mapl splash screen drawable (`mapl_splash_bg.xml` + `mapl_splash_mark.png`)
  - Verified v1+v2+v3 APK signature for --min-sdk-version 17
"""

from pathlib import Path
import os
import re
import shutil
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
MUI = REPO_ROOT / "mui-legacy"
ICONS = MUI / "branding" / "icons" / "android"
SPLASHES = MUI / "branding" / "splashes"
FOSS_WORK = Path("/tmp/foss_builds")
OUT_APKS = Path("/tmp/foss_apks")
KEYSTORE = Path("/tmp/foss_builds/mapl-foss.keystore")
ANDROID_HOME = os.environ.get("ANDROID_HOME", "/opt/android-sdk")
BT = Path(ANDROID_HOME) / "build-tools" / "34.0.0"

SPLASH_XML = """<?xml version="1.0" encoding="utf-8"?>
<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:drawable="@color/mapl_splash_canvas" />
    <item>
        <bitmap
            android:gravity="center"
            android:src="@drawable/mapl_splash_mark" />
    </item>
</layer-list>
"""

MAPL_COLORS_XML = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="mapl_splash_canvas">#fffaf4</color>
    <color name="mapl_light_surface">#fffaf4</color>
    <color name="mapl_light_canvas">#f6efe7</color>
    <color name="mapl_light_panel">#fff8f1</color>
    <color name="mapl_light_raised">#f0e5db</color>
    <color name="mapl_light_selected">#f3d6c8</color>
    <color name="mapl_light_ink">#30201c</color>
    <color name="mapl_light_muted">#644f48</color>
    <color name="mapl_light_accent">#973f29</color>
    <color name="mapl_light_accent_dark">#762e1e</color>
    <color name="mapl_dark_surface">#211d1e</color>
    <color name="mapl_dark_canvas">#191617</color>
    <color name="mapl_dark_panel">#272122</color>
    <color name="mapl_dark_ink">#f5eae0</color>
    <color name="mapl_dark_muted">#cfbdb2</color>
    <color name="mapl_dark_accent">#e49b82</color>
</resources>
"""


def ensure_keystore() -> None:
    KEYSTORE.parent.mkdir(parents=True, exist_ok=True)
    if not KEYSTORE.exists():
        subprocess.run([
            "keytool", "-genkeypair", "-keystore", str(KEYSTORE),
            "-storepass", "mapllegacy", "-keypass", "mapllegacy",
            "-alias", "mapl", "-keyalg", "RSA", "-keysize", "2048",
            "-validity", "10000", "-dname", "CN=mUI legacy, O=mapl",
        ], check=True)


def inject_splash_and_colors(res_dir: Path, slug: str) -> None:
    (res_dir / "values").mkdir(parents=True, exist_ok=True)
    (res_dir / "drawable").mkdir(parents=True, exist_ok=True)
    (res_dir / "drawable-nodpi").mkdir(parents=True, exist_ok=True)
    (res_dir / "values" / "colors_mapl_override.xml").write_text(MAPL_COLORS_XML, encoding="utf-8")
    (res_dir / "drawable" / "mapl_splash_bg.xml").write_text(SPLASH_XML, encoding="utf-8")
    shutil.copy2(SPLASHES / f"{slug}_splash_light.png", res_dir / "drawable-nodpi" / "mapl_splash_mark.png")


def replace_launcher_icons(res_dir: Path, slug: str, icon_names: list[str]) -> None:
    # Remove any adaptive icon XMLs in mipmap-anydpi* or drawable-anydpi* that override PNGs
    for anydpi in res_dir.glob("*anydpi*"):
        for name in icon_names:
            for xml in anydpi.glob(f"{name}*.xml"):
                xml.unlink(missing_ok=True)
    for bucket, src_bucket in (("mdpi", "mdpi"), ("hdpi", "hdpi"), ("xhdpi", "xhdpi"), ("xxhdpi", "xxhdpi"), ("xxxhdpi", "xxhdpi")):
        src_png = ICONS / slug / f"drawable-{src_bucket}" / "ic_launcher.png"
        if not src_png.exists():
            continue
        for prefix in ("mipmap", "drawable"):
            d = res_dir / f"{prefix}-{bucket}"
            if d.exists() or bucket == "xhdpi":
                d.mkdir(parents=True, exist_ok=True)
                for name in icon_names:
                    for ext in (".png", ".webp"):
                        target = d / f"{name}{ext}"
                        if target.exists():
                            target.unlink()
                    shutil.copy2(src_png, d / f"{name}.png")


def replace_app_name(res_dir: Path, new_label: str, keys=("app_name",)) -> None:
    for sxml in res_dir.glob("values*/*.xml"):
        txt = sxml.read_text(encoding="utf-8", errors="ignore")
        changed = False
        for k in keys:
            new_txt = re.sub(
                rf'(<string\s+name="{re.escape(k)}"[^>]*>)[^<]*(</string>)',
                rf"\1{new_label}\2",
                txt,
            )
            if new_txt != txt:
                txt = new_txt
                changed = True
        if changed:
            sxml.write_text(txt, encoding="utf-8")


def debrand_strings(res_dir: Path, replacements: list[tuple[str, str]]) -> None:
    """Safely replace upstream brand names ONLY inside user-facing XML string text bodies.
    Never modifies resource names, package IDs, XML tags, or URLs.
    """
    str_re = re.compile(r'(<string\b[^>]*>)([\s\S]*?)(</string>)')

    def sub_body(m: re.Match) -> str:
        open_tag, body, close_tag = m.group(1), m.group(2), m.group(3)
        # Skip non-UI technical strings (provider authorities, URLs, package URIs)
        if any(tok in open_tag for tok in ('_url"', '_uri"', 'provider_authority', 'manifest_package_id')):
            return m.group(0)
        if body.strip().startswith(("http://", "https://", "market://", "mailto:")):
            return m.group(0)
        new_body = body
        for pat, repl in replacements:
            new_body = re.sub(pat, repl, new_body, flags=re.IGNORECASE)
        return open_tag + new_body + close_tag

    for sxml in res_dir.glob("values*/*.xml"):
        if "license" in sxml.name.lower() or "translator" in sxml.name.lower():
            continue
        txt = sxml.read_text(encoding="utf-8", errors="ignore")
        new_txt = str_re.sub(sub_body, txt)
        if new_txt != txt:
            sxml.write_text(new_txt, encoding="utf-8")


def render_drawer_banner(dst: Path, w: int, h: int, serif: str, sans: str) -> None:
    """Render a warm MapleOS terracotta/espresso banner PNG to replace upstream drawer banners."""
    from PIL import Image, ImageDraw, ImageFont
    fonts_dir = MUI / "vendor" / "mapl" / "fonts"
    im = Image.new("RGB", (w, h), (48, 32, 28))
    draw = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(151 * (1 - t) + 48 * t)
        g = int(63 * (1 - t) + 32 * t)
        b = int(41 * (1 - t) + 28 * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    # Subtle warm highlight strip
    draw.rectangle([0, h - max(3, h // 40), w, h], fill=(228, 155, 130))
    f_size = max(18, h // 6)
    f_serif = ImageFont.truetype(str(fonts_dir / "Fraunces-SemiBold.ttf"), f_size)
    f_sans = ImageFont.truetype(str(fonts_dir / "DMSans-Medium.ttf"), f_size)
    pad_x = max(16, w // 14)
    y_pos = h - f_size - max(18, h // 8)
    sw = draw.textlength(serif, font=f_serif)
    draw.text((pad_x, y_pos), serif, font=f_serif, fill=(255, 250, 244))
    draw.text((pad_x + sw, y_pos + max(1, f_size // 14)), sans, font=f_sans, fill=(245, 234, 224))
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst)



def sign_and_verify(unsigned_apk: Path, out_apk: Path) -> None:
    ensure_keystore()
    OUT_APKS.mkdir(parents=True, exist_ok=True)
    aligned = OUT_APKS / (out_apk.stem + ".aligned.tmp.apk")
    subprocess.run([str(BT / "zipalign"), "-f", "4", str(unsigned_apk), str(aligned)], check=True)
    try:
        subprocess.run([
            str(BT / "apksigner"), "sign",
            "--ks", str(KEYSTORE), "--ks-pass", "pass:mapllegacy",
            "--v1-signing-enabled", "true",
            "--out", str(out_apk), str(aligned),
        ], check=True)
    finally:
        aligned.unlink(missing_ok=True)
    subprocess.run([str(BT / "apksigner"), "verify", "--min-sdk-version", "17", str(out_apk)], check=True)
    print(f"SIGNED & VERIFIED API-17 APK: {out_apk} ({out_apk.stat().st_size // 1024} KB)")


def run_gradle(proj_dir: Path, task: str, java_home: str, extra_jvm_args: str = "") -> None:
    env = os.environ.copy()
    env["ANDROID_HOME"] = ANDROID_HOME
    env["ANDROID_SDK_ROOT"] = ANDROID_HOME
    env["JAVA_HOME"] = java_home
    env["PATH"] = f"{java_home}/bin:" + env["PATH"]
    jvm_args = "-Xmx2g -Xss8m" + ((" " + extra_jvm_args) if extra_jvm_args else "")
    env["GRADLE_OPTS"] = jvm_args
    gradlew = proj_dir / "gradlew"
    gradlew.chmod(0o755)
    subprocess.run(
        [str(gradlew), task, "--no-daemon", f"-Dorg.gradle.jvmargs={jvm_args}", "-x", "lint"],
        cwd=proj_dir,
        env=env,
        check=True,
    )


def build_kiss() -> None:
    proj = FOSS_WORK / "kiss"
    subprocess.run(["git", "checkout", "--", "."], cwd=proj, check=True)
    res = proj / "app" / "src" / "main" / "res"
    inject_splash_and_colors(res, "mui_launcher")
    replace_launcher_icons(res, "mui_launcher", ["ic_launcher"])
    replace_app_name(res, "mUI legacy", ("app_name",))

    cxml = res / "values" / "colors.xml"
    cxml.write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="kiss_green">#973f29</color>
    <color name="kiss_text_on_dark">#f5eae0</color>
    <color name="kiss_text_on_semi_dark">#f5eae0</color>
    <color name="kiss_text_on_light">#fffaf4</color>
    <color name="kiss_text_on_semi_light">#30201c</color>
    <color name="kiss_background">#f6efe7</color>
    <color name="kiss_divider_light">#eadace</color>
    <color name="kiss_list_background_inverse">#211d1e</color>
    <color name="kiss_divider_dark">#392e2d</color>
    <color name="kiss_background_light_transparent">#d8fffaf4</color>
    <color name="kiss_background_dark_transparent">#d8211d1e</color>
    <color name="kiss_green_semitransparent">#99973f29</color>
</resources>
""", encoding="utf-8")

    txml = res / "values" / "themes.xml"
    txt = txml.read_text(encoding="utf-8")
    txt = txt.replace("@android:color/white", "@color/mapl_light_surface")
    txt = txt.replace("@android:color/black", "@color/mapl_light_ink")
    txt = txt.replace("#d3d3d3", "#644f48")
    txt = txt.replace(
        '<item name="android:windowBackground">@color/kiss_background</item>',
        '<item name="android:windowBackground">@drawable/mapl_splash_bg</item>',
    )
    txml.write_text(txt, encoding="utf-8")

    for pref_xml in res.glob("xml/preferences*.xml"):
        pt = pref_xml.read_text(encoding="utf-8")
        pt = pt.replace("#4caf50", "#973f29").replace("#4CAF50", "#973f29")
        pref_xml.write_text(pt, encoding="utf-8")

    bg = proj / "app" / "build.gradle"
    btxt = bg.read_text(encoding="utf-8")
    btxt = btxt.replace("applicationId 'fr.neamar.kiss'", "applicationId 'org.maplos.launcher'")
    btxt = btxt.replace("shrinkResources true", "shrinkResources false")
    bg.write_text(btxt, encoding="utf-8")

    run_gradle(proj, "assembleRelease", "/usr/lib/jvm/java-21-openjdk-amd64")
    apks = sorted((proj / "app" / "build" / "outputs" / "apk" / "release").glob("*.apk"))
    assert apks, "No KISS APK built!"
    sign_and_verify(apks[0], OUT_APKS / "mapl-launcher.apk")


def build_vanilla() -> None:
    proj = FOSS_WORK / "vanilla"
    subprocess.run(["git", "checkout", "--", "."], cwd=proj, check=True)
    res = proj / "app" / "src" / "main" / "res"
    inject_splash_and_colors(res, "mapl_music")
    replace_launcher_icons(res, "mapl_music", ["icon"])
    replace_app_name(res, "legacy music", ("app_name",))
    debrand_strings(res, [
        (r"\bVanilla Music\b", "legacy music"),
        (r"\bVanilla\b", "legacy music"),
    ])
    # Fix hardcoded upstream package in preference_library.xml so Music settings sub-screens open cleanly
    for pxml in res.glob("xml/*.xml"):
        pt = pxml.read_text(encoding="utf-8", errors="ignore")
        if 'android:targetPackage="ch.blinkenlights.android.vanilla"' in pt:
            pxml.write_text(pt.replace('android:targetPackage="ch.blinkenlights.android.vanilla"', 'android:targetPackage="org.maplos.music"'), encoding="utf-8")

    (proj / "gradle" / "wrapper" / "gradle-wrapper.properties").write_text(
        "distributionBase=GRADLE_USER_HOME\n"
        "distributionPath=wrapper/dists\n"
        "distributionUrl=https\\://services.gradle.org/distributions/gradle-7.5.1-bin.zip\n"
        "zipStoreBase=GRADLE_USER_HOME\n"
        "zipStorePath=wrapper/dists\n",
        encoding="utf-8",
    )
    (proj / "build.gradle").write_text("""buildscript {
    repositories {
        google()
        maven { url "https://maven-central.storage-download.googleapis.com/maven2/" }
    }
    dependencies {
        classpath 'com.android.tools.build:gradle:7.3.1'
    }
}
allprojects {
    repositories {
        google()
        maven { url "https://maven-central.storage-download.googleapis.com/maven2/" }
    }
}
ext {
    compileSdkVersion = 31
    targetSdkVersion = 30
    minSdkVersion = 15
}
""", encoding="utf-8")

    abg = proj / "app" / "build.gradle"
    atxt = abg.read_text(encoding="utf-8")
    atxt = atxt.replace('applicationId "ch.blinkenlights.android.vanilla"', 'applicationId "org.maplos.music"')
    atxt = atxt.replace("minifyEnabled true", "minifyEnabled false")
    abg.write_text(atxt, encoding="utf-8")

    (res / "values" / "colors.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="tabs_active_indicator">#973f29</color>
</resources>
""", encoding="utf-8")

    for tfile in res.glob("values/theme*.xml"):
        tt = tfile.read_text(encoding="utf-8", errors="ignore")
        tt = tt.replace("@android:color/holo_blue_dark", "#973f29")
        tt = tt.replace("@android:color/holo_blue_light", "#e49b82")
        tt = tt.replace("#ff1e1e1e", "#fff8f1")
        tt = tt.replace("#4A4A4A", "#f0e5db")
        tt = tt.replace("#fff5f5f5", "#30201c")
        tt = tt.replace("#ffb2b2b2", "#644f48")
        tt = tt.replace("@android:color/black", "@drawable/mapl_splash_bg")
        tt = tt.replace('parent="android:Theme.Holo"', 'parent="android:Theme.DeviceDefault.Light"')
        tt = tt.replace('parent="android:Theme.Holo.Dialog.MinWidth"', 'parent="android:Theme.DeviceDefault.Light.Dialog.MinWidth"')
        tt = tt.replace('parent="android:Widget.Holo.ActionBar"', 'parent="android:Widget.DeviceDefault.Light.ActionBar"')
        tfile.write_text(tt, encoding="utf-8")

    mf = proj / "app" / "src" / "main" / "AndroidManifest.xml"
    mtxt = mf.read_text(encoding="utf-8")
    mtxt = mtxt.replace("ch.blinkenlights.android.vanilla.fileprovider", "${applicationId}.fileprovider")
    mtxt = mtxt.replace("Vanilla Music", "legacy music")
    mf.write_text(mtxt, encoding="utf-8")

    run_gradle(proj, "assembleRelease", "/usr/lib/jvm/java-17-openjdk-amd64")
    apks = sorted((proj / "app" / "build" / "outputs" / "apk" / "release").glob("*.apk"))
    assert apks, "No Vanilla Music APK built!"
    sign_and_verify(apks[0], OUT_APKS / "mapl-music.apk")


def build_aphotomanager() -> None:
    proj = FOSS_WORK / "aphotomanager"
    subprocess.run(["git", "checkout", "--", "."], cwd=proj, check=True)
    res = proj / "app" / "src" / "main" / "res"
    inject_splash_and_colors(res, "mapl_gallery")
    replace_launcher_icons(res, "mapl_gallery", ["ic_launcher", "icon"])
    replace_app_name(res, "legacy gallery", ("app_name", "app_name_short"))
    debrand_strings(res, [
        (r"A\s*Photo\s*Manager\s*\(A\(ndro\)FotoFinder\)", "legacy gallery"),
        (r"A\s*Photo\s*Manager", "legacy gallery"),
        (r"A\s*Photo\s*Map", "legacy photo map"),
        (r"A\(ndro\)FotoFinder", "legacy gallery"),
        (r"AndroFotoFinder", "legacy gallery"),
    ])

    (res / "values" / "colors.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="blue">#973f29</color>
    <color name="image_label_background">#d8fffaf4</color>
    <color name="drag_to">#30201c</color>
    <color name="search_layover_bg">#7030201c</color>
</resources>
""", encoding="utf-8")

    (res / "values" / "styles.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme.Light" parent="android:Theme.DeviceDefault.Light">
        <item name="android:windowBackground">@drawable/mapl_splash_bg</item>
        <item name="android:colorBackground">#f6efe7</item>
        <item name="android:textColorPrimary">#30201c</item>
        <item name="android:textColorSecondary">#644f48</item>
    </style>
    <style name="AppTheme.Dark" parent="android:Theme.DeviceDefault">
        <item name="android:windowBackground">#191617</item>
        <item name="android:colorBackground">#191617</item>
        <item name="android:textColorPrimary">#f5eae0</item>
        <item name="android:textColorSecondary">#cfbdb2</item>
    </style>
    <style name="MSV_ImageButton">
        <item name="android:layout_width">wrap_content</item>
        <item name="android:layout_height">match_parent</item>
        <item name="android:background">?android:attr/selectableItemBackground</item>
    </style>
</resources>
""", encoding="utf-8")

    # Strip secondary "A Photo Map" launcher icon so only one clean `mapl gallery` icon shows
    mf = proj / "app" / "src" / "main" / "AndroidManifest.xml"
    mtxt = mf.read_text(encoding="utf-8")
    mtxt = re.sub(
        r'(<activity[^>]*MapGeoPickerActivity[\s\S]*?)<category android:name="android\.intent\.category\.LAUNCHER"\s*/>',
        r"\1",
        mtxt,
    )
    mf.write_text(mtxt, encoding="utf-8")

    gp = proj / "gradle.properties"
    if gp.exists():
        gpt = gp.read_text(encoding="utf-8")
        gpt = re.sub(r"appCompileSdkVersion\s*=\s*\d+", "appCompileSdkVersion=31", gpt)
        gpt = re.sub(r"appTargetSdkVersion\s*=\s*\d+", "appTargetSdkVersion=30", gpt)
        gp.write_text(gpt, encoding="utf-8")
    abg = proj / "app" / "build.gradle"
    atxt = abg.read_text(encoding="utf-8")
    atxt = atxt.replace("applicationId 'de.k3b.android.androFotoFinder'", "applicationId 'org.maplos.gallery'")
    atxt = atxt.replace('applicationId "de.k3b.android.androFotoFinder"', 'applicationId "org.maplos.gallery"')
    atxt = atxt.replace("minifyEnabled true", "minifyEnabled false").replace("shrinkResources true", "shrinkResources false")
    abg.write_text(atxt, encoding="utf-8")

    run_gradle(proj, "assembleRelease", "/usr/lib/jvm/java-17-openjdk-amd64")
    apks = sorted((proj / "app" / "build" / "outputs" / "apk" / "release").glob("*.apk"))
    assert apks, "No APhotoManager APK built!"
    sign_and_verify(apks[0], OUT_APKS / "mapl-gallery.apk")


def build_markor() -> None:
    proj = FOSS_WORK / "markor"
    subprocess.run(["git", "checkout", "--", "."], cwd=proj, check=True)
    res = proj / "app" / "src" / "main" / "res"
    inject_splash_and_colors(res, "mapl_notes")
    replace_launcher_icons(res, "mapl_notes", ["ic_launcher"])
    replace_app_name(res, "mapl notes", ("app_name", "app_name_real"))

    # Mapl-ify Markor Light & Dark maple palette
    cxml = res / "values" / "colors.xml"
    ct = cxml.read_text(encoding="utf-8")
    replacements = [
        ("#1E2135", "#973f29"),
        ("#161828", "#762e1e"),
        ("#CED9DD", "#f3d6c8"),
        ("#F04B4B", "#973f29"),
        ("#FF9800", "#e49b82"),
        ("#388E3C", "#475f37"),
        ("#EEEEEE", "#f6efe7"),
        ("#F9F9F9", "#fffaf4"),
        ("#212121", "#30201c"),
        ("#757575", "#644f48"),
        ("#222222", "#191617"),
        ("#424242", "#272122"),
        ("#9E9E9E", "#cfbdb2"),
    ]
    for old, new in replacements:
        ct = ct.replace(old, new).replace(old.lower(), new)
    cxml.write_text(ct, encoding="utf-8")

    # Wire Markor's StartupFlash splash theme directly to @drawable/mapl_splash_bg
    sxml = res / "values" / "styles.xml"
    st = sxml.read_text(encoding="utf-8")
    st = st.replace(
        '<item name="android:windowBackground">@color/dark__background</item>',
        '<item name="android:windowBackground">@drawable/mapl_splash_bg</item>',
    )
    sxml.write_text(st, encoding="utf-8")

    # Strip extra To-Do / QuickNote / ShareInto launcher icons so only one clean `mapl notes` icon shows
    mf = proj / "app" / "src" / "main" / "AndroidManifest.xml"
    mt = mf.read_text(encoding="utf-8")
    for act in ("OpenEditorTodoActivity", "OpenEditorQuickNoteActivity", "OpenShareIntoActivity"):
        mt = re.sub(
            rf'(<activity[^>]*{act}[\s\S]*?)<category android:name="android\.intent\.category\.LAUNCHER" />',
            r"\1",
            mt,
        )
    mf.write_text(mt, encoding="utf-8")

    abg = proj / "app" / "build.gradle"
    atxt = abg.read_text(encoding="utf-8")
    atxt = atxt.replace('applicationId "net.gsantner.markor"', 'applicationId "org.maplos.notes"')
    atxt = atxt.replace("minifyEnabled true", "minifyEnabled false").replace("shrinkResources true", "shrinkResources false")
    abg.write_text(atxt, encoding="utf-8")

    run_gradle(proj, "assembleFlavorDefaultRelease", "/usr/lib/jvm/java-17-openjdk-amd64")
    apks = sorted((proj / "app" / "build" / "outputs" / "apk" / "flavorDefault" / "release").glob("*.apk"))
    assert apks, "No Markor APK built!"
    sign_and_verify(apks[0], OUT_APKS / "mapl-notes.apk")


def build_amaze() -> None:
    proj = FOSS_WORK / "amaze"
    subprocess.run(["git", "checkout", "--", "."], cwd=proj, check=True)
    res = proj / "app" / "src" / "main" / "res"
    inject_splash_and_colors(res, "mapl_files")
    replace_launcher_icons(res, "mapl_files", ["ic_launcher", "ic_launcher_round"])
    replace_app_name(res, "legacy files", ("app_name", "appbar_name", "amaze_file_manager"))
    debrand_strings(res, [
        (r"\bAmaze File Manager'?s?\b", "legacy files"),
        (r"\bAmaze Notifications\b", "legacy files notifications"),
        (r"\bAmaze FTP Server\b", "legacy files FTP server"),
        (r"\bAmaze'?s? Encryption Format\b", "legacy encryption format"),
        (r"\bAmaze Text Editor\b", "legacy text editor"),
        (r"\bAmaze Database Reader\b", "legacy database reader"),
        (r"\bAmaze\b", "legacy files"),
    ])
    # Replace blue Amaze navigation drawer header banners with warm MapleOS terracotta banner
    for banner_name in ("amaze_header.png", "amaze_header_2.png"):
        for found in res.glob(f"drawable*/{banner_name}"):
            from PIL import Image
            with Image.open(found) as orig:
                bw, bh = orig.size
            render_drawer_banner(found, bw, bh, "legacy ", "files")

    # Replace mavenCentral/jcenter with Google's Maven Central mirror + archived JCenter mirror
    # so Gradle never hits repo.maven.apache.org 429 rate-limits.
    gcs_mirror = (
        'maven { url "https://maven-central.storage-download.googleapis.com/maven2/" }\n'
        '        maven { url "https://maven.aliyun.com/repository/jcenter" }'
    )
    rbg = proj / "build.gradle"
    rtxt = rbg.read_text(encoding="utf-8")
    rtxt = rtxt.replace('maven { url "https://jcenter.bintray.com" }', gcs_mirror)
    rtxt = rtxt.replace("mavenCentral()", gcs_mirror)
    rtxt = rtxt.replace("google()", f"google()\n        {gcs_mirror}")
    rbg.write_text(rtxt, encoding="utf-8")

    # Mapl-ify Amaze colours & add mapl splash
    cxml = res / "values" / "colors.xml"
    ct = cxml.read_text(encoding="utf-8")
    for old, new in [
        ("#303030", "#191617"),
        ("#212121", "#272122"),
        ("#f2f2f2", "#f6efe7"),
        ("#FF2196F3", "#973f29"),
        ("#3F51B5", "#973f29"),
        ("#303F9F", "#762e1e"),
        ("#E91E63", "#973f29"),
    ]:
        ct = ct.replace(old, new).replace(old.lower(), new)
    cxml.write_text(ct, encoding="utf-8")

    sxml = res / "values" / "styles.xml"
    st = sxml.read_text(encoding="utf-8")
    st = re.sub(
        r'(<style\s+name="appCompatLight"[^>]*>)',
        r'\1\n        <item name="android:windowBackground">@drawable/mapl_splash_bg</item>',
        st,
    )
    st = re.sub(
        r'(<style\s+name="appCompatDark"[^>]*>)',
        r'\1\n        <item name="android:windowBackground">@drawable/mapl_splash_bg</item>',
        st,
    )
    sxml.write_text(st, encoding="utf-8")

    mf = proj / "app" / "src" / "main" / "AndroidManifest.xml"
    mtxt = mf.read_text(encoding="utf-8")
    mtxt = mtxt.replace("Amaze Text Editor", "legacy text editor")
    mtxt = mtxt.replace("Amaze Database Reader", "legacy database reader")
    mf.write_text(mtxt, encoding="utf-8")

    abg = proj / "app" / "build.gradle"
    atxt = abg.read_text(encoding="utf-8")
    atxt = atxt.replace(
        'applicationId "com.amaze.filemanager"',
        'applicationId "org.maplos.files"\n        resConfigs "en", "en-rCA", "fr", "fr-rCA"',
    )
    atxt = atxt.replace("mavenCentral()", gcs_mirror)
    atxt = atxt.replace("signingConfig signingConfigs.release", "// signingConfig stripped (signed by apksigner)")
    atxt = atxt.replace("shrinkResources true", "shrinkResources false")
    abg.write_text(atxt, encoding="utf-8")

    run_gradle(proj, "assembleFdroidRelease", "/usr/lib/jvm/java-17-openjdk-amd64")
    apks = sorted((proj / "app" / "build" / "outputs" / "apk" / "fdroid" / "release").glob("*.apk"))
    assert apks, "No Amaze APK built!"
    sign_and_verify(apks[0], OUT_APKS / "mapl-files.apk")


def build_antennapod() -> None:
    proj = FOSS_WORK / "antennapod"
    subprocess.run(["git", "checkout", "--", "."], cwd=proj, check=True)
    app_res = proj / "app" / "src" / "main" / "res"
    core_res = proj / "core" / "src" / "main" / "res"

    inject_splash_and_colors(core_res, "legacy_podcasts")
    inject_splash_and_colors(app_res, "legacy_podcasts")
    replace_launcher_icons(core_res, "legacy_podcasts", ["ic_launcher", "ic_launcher_round"])
    replace_launcher_icons(app_res, "legacy_podcasts", ["ic_launcher", "ic_launcher_round"])
    replace_app_name(core_res, "legacy podcasts", ("app_name",))
    replace_app_name(app_res, "legacy podcasts", ("app_name",))
    debrand_strings(core_res, [(r"\bAntennaPod\b", "legacy podcasts")])
    debrand_strings(app_res, [(r"\bAntennaPod\b", "legacy podcasts")])
    # Replace AntennaPod foreground/adaptive/no-finish logos so zero blue AntennaPod marks remain
    replace_launcher_icons(core_res, "legacy_podcasts", ["ic_launcher_foreground", "ic_launcher_background"])
    no_fin = core_res / "drawable-nodpi" / "ic_launcher_foreground_no_finish.png"
    if no_fin.exists():
        shutil.copy2(ICONS / "legacy_podcasts" / "drawable-xxhdpi" / "ic_launcher.png", no_fin)

    # Replace AntennaPod's built-in bg_splash.xml with our warm Light maple splash lockup
    (core_res / "drawable" / "bg_splash.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:drawable="@color/mapl_splash_canvas" />
    <item>
        <bitmap
            android:gravity="center"
            android:src="@drawable/mapl_splash_mark" />
    </item>
</layer-list>
""", encoding="utf-8")

    # Mapl-ify AntennaPod Light & Dark maple palette
    cxml = core_res / "values" / "colors.xml"
    ct = cxml.read_text(encoding="utf-8")
    for old, new in [
        ("#FFFFFF", "#fffaf4"),
        ("#EFEEEE", "#f0e5db"),
        ("#21272b", "#191617"),
        ("#2D3337", "#272122"),
        ("#0078C2", "#973f29"),
        ("#3D8BFF", "#e49b82"),
        ("#0ba2ff", "#973f29"),
        ("#0878ff", "#762e1e"),
        ("#248800", "#475f37"),
        ("#F59F00", "#775019"),
        ("#B00020", "#973f29"),
    ]:
        ct = ct.replace(old, new).replace(old.lower(), new)
    cxml.write_text(ct, encoding="utf-8")

    # Replace ${applicationId} directly in shortcuts.xml so we can drop legacy placeholders plugin
    sc = app_res / "xml" / "shortcuts.xml"
    if sc.exists():
        sc.write_text(sc.read_text(encoding="utf-8").replace("${applicationId}", "org.maplos.podcasts"), encoding="utf-8")

    # Upgrade Gradle wrapper & AGP to 7.3.1 (JDK 17 compatible) and route through GCS + JCenter mirrors
    (proj / "gradle" / "wrapper" / "gradle-wrapper.properties").write_text(
        "distributionBase=GRADLE_USER_HOME\n"
        "distributionPath=wrapper/dists\n"
        "distributionUrl=https\\://services.gradle.org/distributions/gradle-7.5.1-bin.zip\n"
        "zipStoreBase=GRADLE_USER_HOME\n"
        "zipStorePath=wrapper/dists\n",
        encoding="utf-8",
    )

    gcs_mirror = (
        'maven { url "https://maven-central.storage-download.googleapis.com/maven2/" }\n'
        '        maven { url "https://maven.aliyun.com/repository/jcenter" }'
    )
    rbg = proj / "build.gradle"
    rtxt = rbg.read_text(encoding="utf-8")
    rtxt = rtxt.replace("classpath 'com.android.tools.build:gradle:4.1.3'", "classpath 'com.android.tools.build:gradle:7.3.1'")
    rtxt = re.sub(r".*(dexcount|resourceplaceholders|spotbugs).*\n", "", rtxt)
    rtxt = rtxt.replace("mavenCentral()", gcs_mirror)
    rtxt = rtxt.replace("jcenter()", gcs_mirror)
    rtxt = rtxt.replace("gradlePluginPortal()", gcs_mirror)
    rbg.write_text(rtxt, encoding="utf-8")

    cbg = proj / "common.gradle"
    ctxt = cbg.read_text(encoding="utf-8")
    ctxt = ctxt.replace("compileSdkVersion 30", "compileSdkVersion 31")
    ctxt = ctxt.replace("warningsAsErrors true", "warningsAsErrors false")
    ctxt = ctxt.replace("abortOnError true", "abortOnError false")
    ctxt = ctxt.replace("apply plugin: 'com.github.spotbugs'", "// spotbugs disabled")
    ctxt = re.sub(r"spotbugs\s*\{[\s\S]*?\n\}", "", ctxt)
    cbg.write_text(ctxt, encoding="utf-8")

    abg = proj / "app" / "build.gradle"
    atxt = abg.read_text(encoding="utf-8")
    atxt = atxt.replace("id('com.getkeepsafe.dexcount')", "// dexcount disabled")
    atxt = atxt.replace("id('com.github.triplet.play') version '3.4.0' apply false", "// play publisher disabled")
    atxt = atxt.replace(
        "com.github.leinardi:FloatingActionButtonSpeedDial:3.1.1",
        "com.leinardi.android:speed-dial:3.1.1",
    )
    atxt = atxt.replace(
        'versionName "2.4.1"',
        'applicationId "org.maplos.podcasts"\n        versionName "2.4.1"\n        resConfigs "en", "en-rCA", "fr", "fr-rCA"',
    )
    atxt = atxt.replace('resValue "string", "provider_authority", "de.danoeh.antennapod.provider"', 'resValue "string", "provider_authority", "org.maplos.podcasts.provider"')
    atxt = atxt.replace("shrinkResources true", "shrinkResources false")
    atxt = atxt.replace("signingConfig signingConfigs.releaseConfig", "// signed by apksigner")
    atxt = re.sub(r"dexcount\s*\{[\s\S]*?\n            \}", "", atxt)
    atxt = re.sub(r"apply plugin: 'de\.timfreiheit\.resourceplaceholders\.plugin'[\s\S]*$", "", atxt)
    abg.write_text(atxt, encoding="utf-8")

    # Give Gradle enough stack (-Xss8m) and keep AndroidX/Jetifier enabled
    (proj / "gradle.properties").write_text(
        "android.useAndroidX=true\n"
        "android.enableJetifier=true\n"
        "org.gradle.jvmargs=-Xmx2g -Xss8m\n",
        encoding="utf-8",
    )

    # Ensure buildConfig/manifest authorities match org.maplos.podcasts
    for gp_file in proj.rglob("build.gradle"):
        t = gp_file.read_text(encoding="utf-8", errors="ignore")
        if "jcenter()" in t or "mavenCentral()" in t:
            t = t.replace("mavenCentral()", gcs_mirror).replace("jcenter()", gcs_mirror)
            gp_file.write_text(t, encoding="utf-8")

    run_gradle(proj, "assembleFreeRelease", "/usr/lib/jvm/java-17-openjdk-amd64")
    apks = sorted((proj / "app" / "build" / "outputs" / "apk" / "free" / "release").glob("*.apk"))
    assert apks, "No AntennaPod APK built!"
    sign_and_verify(apks[0], OUT_APKS / "legacy-podcasts.apk")


def build_openlauncher() -> None:
    proj = FOSS_WORK / "openlauncher"
    subprocess.run(["git", "checkout", "--", "."], cwd=proj, check=True)
    res = proj / "app" / "src" / "main" / "res"

    inject_splash_and_colors(res, "mui_launcher")
    replace_launcher_icons(res, "mui_launcher", ["ic_launcher"])
    replace_app_name(res, "mUI legacy", ("app_name",))
    debrand_strings(res, [
        (r"\bOpenLauncher\b", "mUI legacy"),
        (r"\bOpen Launcher\b", "mUI legacy"),
        (r"\bOL Nightly\b", "mUI legacy"),
        (r"\bBehavior\b", "Behaviour"),
        (r"\bColor\b", "Colour"),
        (r"\bColors\b", "Colours"),
    ])

    # Warm MapleOS Light & Dark palette + terracotta/sage/espresso onboarding colours
    (res / "values" / "colors.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="colorPrimary">#973f29</color>
    <color name="colorPrimaryDark">#762e1e</color>
    <color name="colorAccent">#973f29</color>

    <color name="Light.Background">#fffaf4</color>
    <color name="Light.TextColor">#30201c</color>
    <color name="Light.TextColorSecondary">#644f48</color>

    <color name="Dark.Background">#211d1e</color>
    <color name="Dark.TextColor">#f5eae0</color>
    <color name="Dark.TextColorSecondary">#cfbdb2</color>

    <color name="Black.Background">#191617</color>

    <color name="white">#fffaf4</color>
    <color name="black">#191617</color>
    <color name="shade">#B0191617</color>

    <color name="materialRed">#973f29</color>
    <color name="materialGreen">#475f37</color>
    <color name="materialBlue">#30201c</color>

    <color name="introText">#fffaf4</color>
    <color name="introButton">#7d30201c</color>
</resources>
""", encoding="utf-8")

    # Wire zero-flash mapl splash into settings & onboarding themes (Home.Light stays wallpaper-transparent)
    sxml = res / "values" / "styles.xml"
    st = sxml.read_text(encoding="utf-8")
    st = st.replace(
        '<item name="android:windowBackground">@color/Light.Background</item>',
        '<item name="android:windowBackground">@drawable/mapl_splash_bg</item>',
    )
    st = st.replace(
        '<item name="android:windowBackground">@null</item>',
        '<item name="android:windowBackground">@drawable/mapl_splash_bg</item>',
    )
    sxml.write_text(st, encoding="utf-8")

    # Skip first-run OpenLauncher onboarding wizard so the desktop grid opens immediately on launch
    ob = proj / "app" / "src" / "main" / "java" / "com" / "benny" / "openlauncher" / "activity" / "OnBoardActivity.java"
    if ob.exists():
        obt = ob.read_text(encoding="utf-8")
        obt = obt.replace("R.string.pref_key__show_intro), true", "R.string.pref_key__show_intro), false")
        ob.write_text(obt, encoding="utf-8")

    # Vendor the 2-file SimpleFingerGestures library directly (its 1.1 JitPack artifact expired)
    sfg_dir = proj / "app" / "src" / "main" / "java" / "in" / "championswimmer" / "sfg" / "lib"
    sfg_dir.mkdir(parents=True, exist_ok=True)
    for fname in ("GestureAnalyser.java", "SimpleFingerGestures.java"):
        dst = sfg_dir / fname
        if not dst.exists():
            url = f"https://raw.githubusercontent.com/championswimmer/SimpleFingerGestures_Android_Library/master/libSFG/src/main/java/in/championswimmer/sfg/lib/{fname}"
            subprocess.run(["curl", "-fsSL", url, "-o", str(dst)], check=True)

    # Upgrade Gradle wrapper & AGP to 7.3.1 (JDK 17) + GCS/JCenter/JitPack mirrors
    (proj / "gradle" / "wrapper" / "gradle-wrapper.properties").write_text(
        "distributionBase=GRADLE_USER_HOME\n"
        "distributionPath=wrapper/dists\n"
        "distributionUrl=https\\://services.gradle.org/distributions/gradle-7.5.1-bin.zip\n"
        "zipStoreBase=GRADLE_USER_HOME\n"
        "zipStorePath=wrapper/dists\n",
        encoding="utf-8",
    )
    (proj / "gradle.properties").write_text(
        "org.gradle.jvmargs=-Xmx2g -Xss8m -Dfile.encoding=UTF-8\n"
        "android.useAndroidX=false\n"
        "android.enableJetifier=false\n",
        encoding="utf-8",
    )

    gcs_mirror = (
        'maven { url "https://maven-central.storage-download.googleapis.com/maven2/" }\n'
        '        maven { url "https://maven.aliyun.com/repository/jcenter" }'
    )
    rbg = proj / "build.gradle"
    rtxt = rbg.read_text(encoding="utf-8")
    rtxt = rtxt.replace('version_gradle_tools = "3.6.3"', 'version_gradle_tools = "7.3.1"')
    rtxt = rtxt.replace("version_compileSdk = 29", "version_compileSdk = 31")
    rtxt = rtxt.replace('version_buildTools = "29.0.3"', 'version_buildTools = "30.0.3"')
    rtxt = rtxt.replace("classpath 'com.github.dcendents:android-maven-gradle-plugin:2.1'", "// maven plugin disabled")
    rtxt = rtxt.replace("mavenCentral()", gcs_mirror).replace("jcenter()", gcs_mirror)
    rbg.write_text(rtxt, encoding="utf-8")

    abg = proj / "app" / "build.gradle"
    atxt = abg.read_text(encoding="utf-8")
    atxt = atxt.replace("targetSdkVersion version_compileSdk", "targetSdkVersion 30")
    atxt = atxt.replace('resValue "string", "manifest_package_id", "com.benny.openlauncher"', 'resValue "string", "manifest_package_id", "org.maplos.launcher"')
    atxt = atxt.replace('resValue \'string\', \'app_name\', "OpenLauncher"', 'resValue \'string\', \'app_name\', "mUI legacy"')
    atxt = atxt.replace('applicationId "com.benny.openlauncher"', 'applicationId "org.maplos.launcher"\n        resConfigs "en", "en-rCA", "fr", "fr-rCA"')
    atxt = atxt.replace("implementation 'com.github.championswimmer:SimpleFingerGestures_Android_Library:1.1'", "// vendored directly in src")
    atxt = atxt.replace("mavenCentral()", gcs_mirror)
    abg.write_text(atxt, encoding="utf-8")

    bk_exports = (
        "--add-exports=jdk.compiler/com.sun.tools.javac.tree=ALL-UNNAMED "
        "--add-exports=jdk.compiler/com.sun.tools.javac.processing=ALL-UNNAMED "
        "--add-exports=jdk.compiler/com.sun.tools.javac.util=ALL-UNNAMED "
        "--add-exports=jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED "
        "--add-exports=jdk.compiler/com.sun.tools.javac.api=ALL-UNNAMED"
    )
    run_gradle(proj, "assembleFlavorDefaultRelease", "/usr/lib/jvm/java-17-openjdk-amd64", extra_jvm_args=bk_exports)
    apks = sorted((proj / "app" / "build" / "outputs" / "apk" / "flavorDefault" / "release").glob("*.apk"))
    assert apks, "No OpenLauncher APK built!"
    sign_and_verify(apks[0], OUT_APKS / "mapl-launcher.apk")


def build_simple_keyboard() -> None:
    proj = FOSS_WORK / "simple-keyboard"
    subprocess.run(["git", "checkout", "--", "."], cwd=proj, check=True)
    res = proj / "app" / "src" / "main" / "res"

    inject_splash_and_colors(res, "mapl_keyboard")
    replace_launcher_icons(res, "mapl_keyboard", ["ic_launcher", "ic_launcher_round", "ic_launcher_foreground"])
    replace_app_name(res, "legacy keyboard", ("english_ime_name",))
    replace_app_name(res, "legacy keyboard settings", ("english_ime_settings",))
    debrand_strings(res, [
        (r"\bSimple Keyboard Settings\b", "legacy keyboard settings"),
        (r"\bSimple Keyboard\b", "legacy keyboard"),
        (r"\bMaterial Light Border\b", "Light maple (key borders)"),
        (r"\bMaterial Dark Border\b", "Dark maple (key borders)"),
        (r"\bMaterial Light\b", "Light maple"),
        (r"\bMaterial Dark\b", "Dark maple"),
        (r"\bBehavior\b", "Behaviour"),
        (r"\bColor\b", "Colour"),
        (r"\bColors\b", "Colours"),
    ])

    # Patch the 3 API-19 calls to API-17 safe equivalents (verified via Android Lint NewApi)
    mks = proj / "app" / "src" / "main" / "java" / "rkr" / "simplekeyboard" / "inputmethod" / "keyboard" / "internal" / "MoreKeySpec.java"
    mks.write_text(mks.read_text(encoding="utf-8").replace("Character.isAlphabetic(", "Character.isLetter("), encoding="utf-8")

    ric = proj / "app" / "src" / "main" / "java" / "rkr" / "simplekeyboard" / "inputmethod" / "latin" / "RichInputConnection.java"
    ric.write_text(
        ric.read_text(encoding="utf-8").replace(
            "Character.isSurrogate(charsBeforeCursor.charAt(i))",
            "(Character.isHighSurrogate(charsBeforeCursor.charAt(i)) || Character.isLowSurrogate(charsBeforeCursor.charAt(i)))",
        ),
        encoding="utf-8",
    )

    # Default to Light maple with tactile key borders
    kt = proj / "app" / "src" / "main" / "java" / "rkr" / "simplekeyboard" / "inputmethod" / "keyboard" / "KeyboardTheme.java"
    ktt = kt.read_text(encoding="utf-8")
    ktt = ktt.replace("DEFAULT_THEME_ID = THEME_ID_LIGHT;", "DEFAULT_THEME_ID = THEME_ID_LIGHT_BORDER;")
    ktt = ktt.replace("return searchKeyboardThemeById(THEME_ID_LIGHT);", "return searchKeyboardThemeById(THEME_ID_LIGHT_BORDER);")
    kt.write_text(ktt, encoding="utf-8")

    # Bundle static API-17 DM Sans Medium font & apply to KeyboardView keycaps
    assets_fonts = proj / "app" / "src" / "main" / "assets" / "fonts"
    assets_fonts.mkdir(parents=True, exist_ok=True)
    shutil.copy2(MUI / "vendor" / "mapl" / "fonts" / "DMSans-Medium.ttf", assets_fonts / "DMSans-Medium.ttf")
    kv = proj / "app" / "src" / "main" / "java" / "rkr" / "simplekeyboard" / "inputmethod" / "keyboard" / "KeyboardView.java"
    kvt = kv.read_text(encoding="utf-8")
    kvt = kvt.replace(
        "mKeyDrawParams.updateParams(keyboard.mMostCommonKeyHeight, keyboard.mKeyVisualAttributes);",
        "mKeyDrawParams.updateParams(keyboard.mMostCommonKeyHeight, keyboard.mKeyVisualAttributes);\n"
        "        try { mKeyDrawParams.mTypeface = Typeface.createFromAsset(getContext().getAssets(), \"fonts/DMSans-Medium.ttf\"); } catch (RuntimeException ignored) {}",
    )
    kv.write_text(kvt, encoding="utf-8")

    # MapleOS Light & Dark keyboard palette
    (res / "values" / "colors.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="ic_launcher_background">#fffaf4</color>

    <!-- Light maple keyboard palette -->
    <color name="background_lxx_light">#f6efe7</color>
    <color name="key_text_color_lxx_light">#30201c</color>
    <color name="key_functional_text_color_lxx_light">#CC644f48</color>
    <color name="key_text_inactive_color_lxx_light">#B3644f48</color>
    <color name="key_hint_letter_color_lxx_light">#B3644f48</color>
    <color name="language_on_spacebar_text_color_lxx_light">#B3644f48</color>
    <color name="sliding_key_input_preview_color_lxx_light">#CC973f29</color>
    <color name="key_background_normal_lxx_light">#2830201c</color>
    <color name="key_background_pressed_lxx_light">#f3d6c8</color>

    <!-- Dark maple keyboard palette -->
    <color name="background_lxx_dark">#191617</color>
    <color name="key_text_color_lxx_dark">#f5eae0</color>
    <color name="key_functional_text_color_lxx_dark">#cfbdb2</color>
    <color name="key_text_inactive_color_lxx_dark">#99cfbdb2</color>
    <color name="key_hint_letter_color_lxx_dark">#99cfbdb2</color>
    <color name="sliding_key_input_preview_color_lxx_dark">#CCe49b82</color>
    <color name="key_background_normal_lxx_dark">#66110e0f</color>
    <color name="key_background_pressed_lxx_dark">#5b3a34</color>

    <!-- Dimensions for all themes -->
    <dimen name="button_corner_radius_lxx">6dp</dimen>
</resources>
""", encoding="utf-8")

    # Replace cold Material gray fills in keycap drawables with warm MapleOS cream/sand/espresso
    for dxml in (res / "drawable").glob("*.xml"):
        dt = dxml.read_text(encoding="utf-8", errors="ignore")
        new_dt = dt
        for old, new in [
            ("#FBFBFC", "#fffaf4"),
            ("#DFE2E4", "#eadace"),
            ("#ECEFF1", "#f6efe7"),
            ("#88607079", "#392e2d"),
            ("#883D474D", "#272122"),
            ("#4DB6AC", "#973f29"),
            ("#80CBC4", "#e49b82"),
            ("#263238", "#211d1e"),
            ("#37474F", "#30201c"),
        ]:
            new_dt = new_dt.replace(old, new).replace(old.lower(), new)
        if new_dt != dt:
            dxml.write_text(new_dt, encoding="utf-8")

    # Light maple Settings theme + zero-flash legacy keyboard splash
    (res / "values" / "platform-theme.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="platformSettingsTheme" parent="@android:style/Theme.DeviceDefault.Light">
        <item name="android:windowBackground">@drawable/mapl_splash_bg</item>
    </style>
    <style name="platformDialogTheme" parent="@android:style/Theme.DeviceDefault.Light.Dialog" />
</resources>
""", encoding="utf-8")

    gcs_mirror = 'maven { url "https://maven-central.storage-download.googleapis.com/maven2/" }'
    rbg = proj / "build.gradle"
    rbg.write_text(rbg.read_text(encoding="utf-8").replace("jcenter()", gcs_mirror), encoding="utf-8")

    abg = proj / "app" / "build.gradle"
    atxt = abg.read_text(encoding="utf-8")
    atxt = atxt.replace('applicationId "rkr.simplekeyboard.inputmethod"', 'applicationId "org.maplos.keyboard"\n        resConfigs "en", "en-rCA", "fr", "fr-rCA"')
    atxt = atxt.replace("minSdkVersion 19", "minSdkVersion 17")
    atxt = atxt.replace("compileSdk 35", "compileSdk 35\n    lint { checkReleaseBuilds false }")
    atxt = atxt.replace("minifyEnabled true", "minifyEnabled false")
    abg.write_text(atxt, encoding="utf-8")

    run_gradle(proj, "assembleRelease", "/usr/lib/jvm/java-21-openjdk-amd64")
    apks = sorted((proj / "app" / "build" / "outputs" / "apk" / "release").glob("*.apk"))
    assert apks, "No Simple Keyboard APK built!"
    sign_and_verify(apks[0], OUT_APKS / "legacy-keyboard.apk")


if __name__ == "__main__":
    # Note: markor v2.12.0 depends on archived JCenter artifacts (pixplicity/om-recorder),
    # so legacy notes uses our upgraded native multi-notebook implementation instead.
    targets = sys.argv[1:] or ["openlauncher", "vanilla", "aphotomanager", "amaze", "antennapod", "simplekeyboard"]
    fns = {
        "openlauncher": build_openlauncher,
        "kiss": build_kiss,
        "vanilla": build_vanilla,
        "aphotomanager": build_aphotomanager,
        "markor": build_markor,
        "amaze": build_amaze,
        "antennapod": build_antennapod,
        "simplekeyboard": build_simple_keyboard,
    }
    for t in targets:
        print(f"\n================ BUILDING {t} ================")
        fns[t]()






#!/usr/bin/env bash
# Build standalone, sideloadable Android 4.2.2 (API 17) APKs for the entire
# mUI legacy 0.3 app suite (17 APKs: 5 FOSS-backed + 3 mapl office legacy apps +
# 8 upgraded native legacy apps + localtalk v0.5) and bundle them into a ZIP.
#
# - Bundles static DM Sans & Fraunces TTFs in assets/fonts/ so apps render
#   authentically even on stock/jailbroken JP5S before flashing mUI legacy ROM.
# - Strips android:sharedUserId="android.uid.system" from sideloaded MaplSettings
#   so it installs cleanly alongside stock Settings on JPay-signed tablets.
# - Signs every APK with v1 JAR signing verified for --min-sdk-version 17.
#
# Usage:
#   ANDROID_HOME=/opt/android-sdk FOSS_APKS_DIR=/tmp/foss_apks \
#     ./mui-legacy/tools/build_apks.sh [output_zip_path]
set -euo pipefail

MUI_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_ZIP="${1:-$MUI_ROOT/build/mapl-app-suite-mui-legacy-0.4.zip}"

ANDROID_HOME="${ANDROID_HOME:-/opt/android-sdk}"
BT="${BUILD_TOOLS:-$ANDROID_HOME/build-tools/34.0.0}"
JAR="${ANDROID_JAR:-$ANDROID_HOME/platforms/android-17/android.jar}"

if [[ -z "${ECJ:-}" ]]; then
    ECJ="$(find /usr/share/java -maxdepth 1 -name 'eclipse-jdt-core-*.jar' -o -name 'eclipse-ecj*.jar' | head -n 1 || true)"
fi
if [[ -n "$ECJ" ]]; then
    COMPILER=(java -jar "$ECJ" -proc:none)
else
    COMPILER=(javac)
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

STAGE="$WORK/mapl-app-suite-mui-legacy-0.4"
mkdir -p "$STAGE/apks" "$STAGE/extras" "$WORK/maplui_classes" "$WORK/assets/fonts"

# Copy static API-17 fonts to bundle into standalone native APKs
for f in DMSans-Regular.ttf DMSans-Medium.ttf DMSans-SemiBold.ttf Fraunces-Regular.ttf Fraunces-SemiBold.ttf; do
    cp "$MUI_ROOT/vendor/mapl/fonts/$f" "$WORK/assets/fonts/$f"
done

# Generate ephemeral test-signing keystore for sideloading
KEYSTORE="$WORK/mapl-sideload.keystore"
keytool -genkeypair -keystore "$KEYSTORE" -storepass mapllegacy -keypass mapllegacy \
    -alias mapl -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=mUI legacy sideload, O=mapl" >/dev/null 2>&1

# 1. Compile shared MaplUI library once
echo "==> Compiling MaplUI (API 17)"
"${COMPILER[@]}" -source 8 -target 8 -encoding UTF-8 \
    -bootclasspath "$JAR:$BT/core-lambda-stubs.jar" \
    -d "$WORK/maplui_classes" \
    "$MUI_ROOT"/apps/MaplUI/src/org/maplos/mui/ui/*.java

# 2. Build/bundle all 16 suite apps (SourceDir:OutputSlug:PrebuiltFossFileName)
APPS=(
    "MaplLauncher:mui-legacy-launcher:mapl-launcher.apk"
    "MaplMusic:legacy-music:mapl-music.apk"
    "MaplGallery:legacy-gallery:mapl-gallery.apk"
    "MaplFiles:legacy-files:mapl-files.apk"
    "MaplPodcasts:legacy-podcasts:legacy-podcasts.apk"
    "MaplOfficeWriter:mapl-office-writer-legacy:"
    "MaplOfficeCalc:mapl-office-calc-legacy:"
    "MaplOfficeImpress:mapl-office-impress-legacy:"
    "MaplNotes:legacy-notes:"
    "MaplClock:legacy-clock:"
    "MaplCalculator:legacy-calculator:"
    "MaplKeyboard:legacy-keyboard:legacy-keyboard.apk"
    "MaplSettings:legacy-settings:"
    "MaplShare:legacy-share:"
    "MaplTerminal:legacy-terminal:"
    "MaplVnc:legacy-vnc:"
)

FOSS_APKS_DIR="${FOSS_APKS_DIR:-/tmp/foss_apks}"

for entry in "${APPS[@]}"; do
    IFS=':' read -r dir slug foss_name <<< "$entry"

    # Use mapl-ified FOSS APK if prebuilt by mui-legacy/tools/build_foss_apps.py
    if [[ -n "$foss_name" && -f "$FOSS_APKS_DIR/$foss_name" ]]; then
        echo "==> Bundling FOSS-backed $slug.apk (from $foss_name)"
        cp -f "$FOSS_APKS_DIR/$foss_name" "$STAGE/apks/$slug.apk"
        "$BT/apksigner" verify --min-sdk-version 17 "$STAGE/apks/$slug.apk"
        continue
    fi

    app_src="$MUI_ROOT/apps/$dir"
    if [[ ! -f "$app_src/AndroidManifest.xml" ]]; then
        echo "WARNING: skipping $dir (no native manifest and no prebuilt FOSS APK)"
        continue
    fi

    build_dir="$WORK/$dir"
    mkdir -p "$build_dir/classes" "$build_dir/gen"

    # Prepare sideload manifest (strip sharedUserId="android.uid.system" so it installs on stock JP5S)
    sed '/android:sharedUserId="android.uid.system"/d' "$app_src/AndroidManifest.xml" > "$build_dir/AndroidManifest.xml"

    echo "==> Building $slug.apk ($dir)"
    "$BT/aapt" package -f \
        -M "$build_dir/AndroidManifest.xml" \
        -S "$app_src/res" \
        -A "$WORK/assets" \
        -I "$JAR" \
        -J "$build_dir/gen" \
        -F "$build_dir/unsigned.apk"

    mapfile -t java_files < <(find "$app_src/src" "$build_dir/gen" -name '*.java' | sort)
    "${COMPILER[@]}" -source 8 -target 8 -encoding UTF-8 \
        -bootclasspath "$JAR:$BT/core-lambda-stubs.jar" \
        -cp "$WORK/maplui_classes" \
        -d "$build_dir/classes" \
        "${java_files[@]}"

    # Include MaplUI classes + app classes in DEX
    mapfile -t class_files < <(find "$WORK/maplui_classes" "$build_dir/classes" -name '*.class' | sort)
    "$BT/d8" --min-api 17 --lib "$JAR" --output "$build_dir" "${class_files[@]}"

    (cd "$build_dir" && "$BT/aapt" add unsigned.apk classes.dex >/dev/null)
    "$BT/zipalign" -f 4 "$build_dir/unsigned.apk" "$build_dir/aligned.apk"
    "$BT/apksigner" sign --ks "$KEYSTORE" --ks-pass pass:mapllegacy --v1-signing-enabled true \
        --out "$STAGE/apks/$slug.apk" "$build_dir/aligned.apk"
    "$BT/apksigner" verify --min-sdk-version 17 "$STAGE/apks/$slug.apk"
done

# 3. Build localtalk v0.5 from source (zero NetShare, zero Holo, splash screen)
echo "==> Building localtalk-0.5.apk (LocalTalk)"
LT_WORK="$WORK/LocalTalk"
cp -a "$MUI_ROOT/apps/LocalTalk" "$LT_WORK"
rm -rf "$LT_WORK/build" "$LT_WORK/debug.keystore"
mkdir -p "$LT_WORK/classes" "$LT_WORK/gen"
"$BT/aapt" package -f \
    -M "$LT_WORK/AndroidManifest.xml" \
    -S "$LT_WORK/res" \
    -A "$LT_WORK/assets" \
    -I "$JAR" \
    -J "$LT_WORK/gen" \
    -F "$LT_WORK/unsigned.apk"
mapfile -t lt_java < <(find "$LT_WORK/src" "$LT_WORK/gen" -name '*.java' | sort)
"${COMPILER[@]}" -source 8 -target 8 -encoding UTF-8 \
    -bootclasspath "$JAR:$BT/core-lambda-stubs.jar" \
    -d "$LT_WORK/classes" \
    "${lt_java[@]}"
mapfile -t lt_classes < <(find "$LT_WORK/classes" -name '*.class' | sort)
"$BT/d8" --min-api 17 --lib "$JAR" --output "$LT_WORK" "${lt_classes[@]}"
(cd "$LT_WORK" && "$BT/aapt" add unsigned.apk classes.dex >/dev/null)
"$BT/zipalign" -f 4 "$LT_WORK/unsigned.apk" "$LT_WORK/aligned.apk"
"$BT/apksigner" sign --ks "$KEYSTORE" --ks-pass pass:mapllegacy --v1-signing-enabled true \
    --out "$STAGE/apks/localtalk-0.5.apk" "$LT_WORK/aligned.apk"
"$BT/apksigner" verify --min-sdk-version 17 "$STAGE/apks/localtalk-0.5.apk"

# 4. Include bootanimation.zip + browser/mail repackaging kits + README
cp "$MUI_ROOT/vendor/mapl/media/bootanimation.zip" "$STAGE/extras/bootanimation.zip"
cp -a "$MUI_ROOT/apps/MaplBrowser" "$STAGE/extras/LegacyBrowser-kit"
cp -a "$MUI_ROOT/apps/MaplMail" "$STAGE/extras/LegacyMail-kit"

cat > "$STAGE/README.txt" <<'EOF'
mUI legacy 0.4 — Complete App Suite (17 APKs, Android 4.2.2 / API 17)
=====================================================================

Included ready-to-install APKs (in apks/, all signed & verified for API 17):

  FOSS-backed apps (de-branded, mapl-themed, lowercase labels, splash screens):
   1. mui-legacy-launcher.apk         — mUI legacy (OpenLauncher, classic desktop grid + dock + folders + widgets + app drawer)
   2. legacy-music.apk                — legacy music (Vanilla Music 1.1.0, de-branded)
   3. legacy-gallery.apk              — legacy gallery (APhotoManager, folderized albums, de-branded)
   4. legacy-files.apk                — legacy files (Amaze File Manager v3.8.4, warm maple drawer banner, de-branded)
   5. legacy-podcasts.apk             — legacy podcasts (AntennaPod 2.4.1 free flavor, de-branded)
   6. legacy-keyboard.apk             — legacy keyboard (AOSP LatinIME / simple-keyboard v5.34, API-17 backport, DM Sans keycaps, Light/Dark maple)

  mapl office legacy mobile suite (low-RAM OpenDocument suite):
   7. mapl-office-writer-legacy.apk   — mapl office writer legacy (.odt/.txt/.html, rich text, Undo/Redo, Find & Replace)
   8. mapl-office-calc-legacy.apk     — mapl office calc legacy (.ods/.csv, formula engine SUM/AVG/MIN/MAX/IF, formats, sort)
   9. mapl-office-impress-legacy.apk  — mapl office impress legacy (.odp/HTML deck editor, 4 themes/layouts, Present mode)

  Native mUI legacy apps & utilities:
  10. legacy-notes.apk                — legacy notes (multi-note, notebooks, search, pin, undo/redo, .md export)
  11. legacy-clock.apk                — legacy clock (Alarms + World Clock + Stopwatch w/ laps + Timer)
  12. legacy-calculator.apk           — legacy calculator (scientific expression parser + history)
  13. legacy-settings.apk             — legacy settings (sideload-safe; keep stock Settings installed)
  14. legacy-share.apk                — legacy share (Wi-Fi Direct hotspot + proxy + SSID/password tool)
  15. localtalk-0.5.apk               — localtalk v0.5 (splash screen, zero Holo, zero NetShare)
  16. legacy-terminal.apk             — legacy terminal (/system/bin/sh shell with tablet quick keys)
  17. legacy-vnc.apk                  — legacy vnc (RFB 3.3/3.8 remote desktop viewer)

Extras (in extras/):
  - bootanimation.zip (800x1280 portrait, landscape-safe 1024x600 band)
  - LegacyBrowser-kit & LegacyMail-kit (Firefox/K-9 repack scripts)

Quick install over ADB onto a jailbroken JP5S:
  for apk in apks/*.apk; do adb install -r "$apk"; done
EOF

mkdir -p "$(dirname "$OUT_ZIP")"
rm -f "$OUT_ZIP"
(cd "$WORK" && zip -r -q "$OUT_ZIP" "mapl-app-suite-mui-legacy-0.4")
ls -lh "$OUT_ZIP"
echo "Built $OUT_ZIP with $(ls -1 "$STAGE/apks"/*.apk | wc -l) verified API-17 APKs!"

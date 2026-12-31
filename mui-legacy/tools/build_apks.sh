#!/usr/bin/env bash
# Build standalone, sideloadable Android 4.2.2 (API 17) APKs for the entire
# mUI legacy app suite (all 13 source-built apps) and bundle them into a ZIP.
#
# - Bundles static DM Sans & Fraunces TTFs in assets/fonts/ so apps render
#   authentically even on stock/jailbroken JP5S before flashing mUI legacy ROM.
# - Strips android:sharedUserId="android.uid.system" from sideloaded MaplSettings
#   so it installs cleanly alongside stock Settings on JPay-signed tablets.
# - Signs every APK with v1 JAR signing verified for --min-sdk-version 17.
#
# Usage:
#   ANDROID_HOME=/opt/android-sdk ./mui-legacy/tools/build_apks.sh [output_zip_path]
set -euo pipefail

MUI_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_ZIP="${1:-$MUI_ROOT/build/mapl-app-suite-mui-legacy-0.2.zip}"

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

STAGE="$WORK/mapl-app-suite-mui-legacy-0.2"
mkdir -p "$STAGE/apks" "$STAGE/extras" "$WORK/maplui_classes" "$WORK/assets/fonts"

# Copy static API-17 fonts to bundle into standalone Mapl* APKs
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

# 2. Build all 12 Mapl* apps
APPS=(
    "MaplLauncher:mapl-launcher"
    "MaplSettings:mapl-settings"
    "MaplShare:mapl-share"
    "MaplNotes:mapl-notes"
    "MaplOffice:mapl-office"
    "MaplMusic:mapl-music"
    "MaplFiles:mapl-files"
    "MaplTerminal:mapl-terminal"
    "MaplVnc:mapl-vnc"
    "MaplClock:mapl-clock"
    "MaplCalculator:mapl-calculator"
    "MaplGallery:mapl-gallery"
    "MaplKeyboard:mapl-keyboard"
)

FOSS_APKS_DIR="${FOSS_APKS_DIR:-/tmp/foss_apks}"

for entry in "${APPS[@]}"; do
    dir="${entry%%:*}"
    slug="${entry##*:}"

    # Use mapl-ified FOSS APK if prebuilt by mui-legacy/tools/build_foss_apps.py
    if [[ -f "$FOSS_APKS_DIR/$slug.apk" ]]; then
        echo "==> Bundling mapl-ified FOSS $slug.apk"
        cp -f "$FOSS_APKS_DIR/$slug.apk" "$STAGE/apks/$slug.apk"
        "$BT/apksigner" verify --min-sdk-version 17 "$STAGE/apks/$slug.apk"
        continue
    fi

    app_src="$MUI_ROOT/apps/$dir"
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

# 3. Build localtalk v0.5 from source (with mapl share branding, zero NetShare, zero Holo, splash screen)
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
cp -a "$MUI_ROOT/apps/MaplBrowser" "$STAGE/extras/MaplBrowser-kit"
cp -a "$MUI_ROOT/apps/MaplMail" "$STAGE/extras/MaplMail-kit"

cat > "$STAGE/README.txt" <<'EOF'
mUI legacy 0.2 — mapl app suite (FOSS-backed + mapl splash screens, API 17)
===========================================================================

Included ready-to-install APKs (in apks/, verified for Android 4.2.2 API 17):
  1. mapl-launcher.apk     — mUI legacy launcher (based on KISS v3.21.4, mapl-ified)
  2. mapl-music.apk        — mapl music (based on Vanilla Music 1.1.0, full library/folders/service)
  3. mapl-gallery.apk      — mapl gallery (based on APhotoManager, folderized albums + pinch-zoom + EXIF)
  4. mapl-notes.apk        — mapl notes (multi-note, notebooks, search, pin, undo/redo, Markdown export)
  5. mapl-files.apk        — mapl files (based on Amaze File Manager v3.8.4, tabs/ZIP/copy/root)
  6. mapl-clock.apk        — mapl clock (full 4-tab Alarms + World Clock + Stopwatch w/ laps + Timer)
  7. mapl-calculator.apk   — mapl calculator (scientific expression parser + history)
  8. mapl-keyboard.apk     — mapl keyboard (DM Sans IME, Light/Dark maple, Canadian accents, term bar)
  9. mapl-settings.apk     — mapl settings (sideload-safe; keep stock Settings installed!)
 10. mapl-share.apk        — mapl share (Wi-Fi Direct hotspot + proxy + SSID/password tool)
 11. localtalk-0.5.apk     — localtalk v0.5 (NetShare+ replaced with mapl share + splash screen)
 12. mapl-office.apk       — mapl office (TXT / Markdown / CSV grid / ODT reader & editor)
 13. mapl-terminal.apk     — mapl terminal (/system/bin/sh shell with tablet quick keys)
 14. mapl-vnc.apk          — mapl vnc (RFB 3.3/3.8 remote desktop viewer)

Every app includes a native zero-flash mapl splash screen (`mapl_splash_bg.xml`),
custom mapl icon, Light maple default palette, and API-17 verification.

Quick install over ADB onto a jailbroken JP5S:
  for apk in apks/*.apk; do adb install -r "$apk"; done
EOF

mkdir -p "$(dirname "$OUT_ZIP")"
rm -f "$OUT_ZIP"
(cd "$WORK" && zip -r -q "$OUT_ZIP" "mapl-app-suite-mui-legacy-0.2")
ls -lh "$OUT_ZIP"
echo "Built $OUT_ZIP with $(ls -1 "$STAGE/apks"/*.apk | wc -l) verified API-17 APKs!"

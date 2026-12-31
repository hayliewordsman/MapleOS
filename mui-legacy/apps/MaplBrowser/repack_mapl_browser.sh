#!/usr/bin/env bash
# Repackages Mozilla Firefox / Fennec F-Droid 68.11.0 ESR (armeabi-v7a, minSdk 16)
# — the final Firefox Gecko release supporting Android 4.2.2 (API 17) — into
# `legacy browser` (org.maplos.browser) with mapl icons, Canadian English prefs,
# and Light/Dark maple chrome overrides.
#
# Prerequisites on build host: apktool, zipalign, apksigner (or signapk.jar)
# Usage: ./repack_mapl_browser.sh /path/to/fennec-68.11.0-armeabi-v7a.apk
set -euo pipefail

SRC_APK="${1:?Usage: $0 /path/to/fennec-68.11.0-armeabi-v7a.apk}"
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT

mkdir -p "$APP_DIR/prebuilt"
apktool d -f "$SRC_APK" -o "$WORK_DIR/unpacked"

# 1. Inject legacy browser launcher icons across all DPIs
for dpi in mdpi hdpi xhdpi xxhdpi; do
    if [[ -f "$APP_DIR/res/drawable-$dpi/ic_launcher.png" ]]; then
        mkdir -p "$WORK_DIR/unpacked/res/drawable-$dpi"
        cp -f "$APP_DIR/res/drawable-$dpi/ic_launcher.png" "$WORK_DIR/unpacked/res/drawable-$dpi/ic_launcher.png"
    fi
done

# 2. Bundle mapl distribution preferences (en-CA, TLS 1.2/1.3, telemetry off, mapl palette)
mkdir -p "$WORK_DIR/unpacked/assets/distribution"
cp -f "$APP_DIR/distribution/preferences.json" "$WORK_DIR/unpacked/assets/distribution/preferences.json"

# 3. Replace app display name with lowercase `legacy browser` & swap Gecko blue accents to maple terracotta
find "$WORK_DIR/unpacked/res/values"* -name "strings.xml" -exec \
    sed -i 's/>Fennec</>legacy browser</g; s/>Firefox</>legacy browser</g' {} +
find "$WORK_DIR/unpacked/res/values"* -name "colors.xml" -exec \
    sed -i 's/#ff0060df/#ff973f29/gi; s/#ff0a84ff/#ff973f29/gi; s/#ff33b5e5/#ff973f29/gi' {} +

apktool b "$WORK_DIR/unpacked" -o "$WORK_DIR/unsigned.apk"
zipalign -f 4 "$WORK_DIR/unsigned.apk" "$APP_DIR/prebuilt/mapl-browser.apk"
echo "Repackaged mapl-browser.apk -> $APP_DIR/prebuilt/mapl-browser.apk (sign with platform key or apksigner)."

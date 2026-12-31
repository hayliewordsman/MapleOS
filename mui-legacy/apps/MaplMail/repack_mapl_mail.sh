#!/usr/bin/env bash
# Repackages K-9 Mail 5.600 (Thunderbird Android lineage, minSdk 15) into
# `legacy mail` with mapl icons, lowercase branding, and non-Holo maple palette.
set -euo pipefail

SRC_APK="${1:?Usage: $0 /path/to/k9-5.600.apk}"
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT

mkdir -p "$APP_DIR/prebuilt"
apktool d -f "$SRC_APK" -o "$WORK_DIR/unpacked"

for dpi in mdpi hdpi xhdpi xxhdpi; do
    if [[ -f "$APP_DIR/res/drawable-$dpi/ic_launcher.png" ]]; then
        mkdir -p "$WORK_DIR/unpacked/res/drawable-$dpi"
        cp -f "$APP_DIR/res/drawable-$dpi/ic_launcher.png" "$WORK_DIR/unpacked/res/drawable-$dpi/ic_launcher.png"
    fi
done

find "$WORK_DIR/unpacked/res/values"* -name "strings.xml" -exec \
    sed -i 's/>K-9 Mail</>legacy mail</g' {} +
find "$WORK_DIR/unpacked/res/values"* -name "colors.xml" -exec \
    sed -i 's/#ff33b5e5/#ff973f29/gi; s/#ff0099cc/#ff762e1e/gi' {} +

apktool b "$WORK_DIR/unpacked" -o "$WORK_DIR/unsigned.apk"
zipalign -f 4 "$WORK_DIR/unsigned.apk" "$APP_DIR/prebuilt/mapl-mail.apk"
echo "Repackaged mapl-mail.apk -> $APP_DIR/prebuilt/mapl-mail.apk"

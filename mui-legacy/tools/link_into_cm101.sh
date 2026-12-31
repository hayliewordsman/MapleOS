#!/usr/bin/env bash
# Symlink mUI legacy device tree, vendor overlay, and apps into a synced
# LineageOS / CyanogenMod 10.1 (cm-10.1, Android 4.2.2) build tree.
#
# Usage: ./mui-legacy/tools/link_into_cm101.sh /path/to/cm10.1-tree
set -euo pipefail

CM_ROOT="${1:?Usage: $0 /path/to/cm10.1-tree}"
MUI_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

mkdir -p "$CM_ROOT/device/jpay" "$CM_ROOT/vendor" "$CM_ROOT/packages/apps"
ln -sfn "$MUI_ROOT/device/jpay/jp5s" "$CM_ROOT/device/jpay/jp5s"
ln -sfn "$MUI_ROOT/vendor/mapl" "$CM_ROOT/vendor/mapl"

for app_dir in "$MUI_ROOT"/apps/*; do
    [ -d "$app_dir" ] || continue
    name="$(basename "$app_dir")"
    ln -sfn "$app_dir" "$CM_ROOT/packages/apps/$name"
done

echo "Linked mUI legacy sources into $CM_ROOT."
echo "Next steps inside $CM_ROOT:"
echo "  1. Apply patches in $MUI_ROOT/patches/ to frameworks/base"
echo "  2. Extract JP5S blobs: device/jpay/jp5s/extract-files.sh /path/to/jp5s-dump"
echo "  3. Build: . build/envsetup.sh && lunch mui_jp5s-userdebug && make -j\$(nproc) otapackage"

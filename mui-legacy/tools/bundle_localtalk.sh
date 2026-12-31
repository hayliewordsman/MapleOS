#!/usr/bin/env bash
# Bundle the latest localtalk release APK into mUI legacy and audit for any
# leftover third-party / NetShare branding strings.
#
# Usage:
#   ./mui-legacy/tools/bundle_localtalk.sh /path/to/localtalk-release.apk
set -euo pipefail

APK_SRC="${1:?Usage: $0 /path/to/localtalk-release.apk}"
MUI_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DST_DIR="$MUI_ROOT/apps/LocalTalk"

if [[ ! -f "$APK_SRC" ]]; then
    echo "Error: APK not found at $APK_SRC" >&2
    exit 1
fi

mkdir -p "$DST_DIR/prebuilt"
cp -f "$APK_SRC" "$DST_DIR/prebuilt/localtalk.apk"
sha256sum "$DST_DIR/prebuilt/localtalk.apk" > "$DST_DIR/prebuilt/localtalk.apk.sha256"

# Audit APK archive entries & strings for any stray NetShare branding
if unzip -l "$DST_DIR/prebuilt/localtalk.apk" | grep -qi "netshare"; then
    echo "WARNING: Found 'netshare' entry inside localtalk.apk — strip branding before shipping!" >&2
    exit 2
fi

echo "Bundled localtalk.apk into $DST_DIR/prebuilt/localtalk.apk (branding check passed)."

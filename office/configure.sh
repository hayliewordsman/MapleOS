#!/bin/sh
# Configure a separate build tree. No privileged installation or changes to system Office.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
src="$root/office/upstream"
if [ ! -f "$src/autogen.sh" ]; then
    echo "Initialize the source with git submodule update --init --depth 1 office/upstream" >&2
    exit 1
fi
expected=$(git -C "$root" rev-parse :office/upstream)
test "$(git -C "$src" rev-parse HEAD)" = "$expected" || {
    echo "LibreOffice checkout differs from the pinned revision" >&2
    exit 1
}
build="$root/build/office"
mkdir -p "$build"
cd "$build"
QT_QPA_PLATFORM=offscreen python3 "$root/office/branding.py" "$build/artwork"
"$src/autogen.sh" --with-product-name="mapl office" --with-vendor="mapl technologies" \
    --with-branding="$build/artwork" --enable-gtk3 --enable-release-build "$@"

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
arch=${1:?Specify x86_64 or aarch64}
version=${2:-0.3-dev}
case "$arch" in x86_64|aarch64) ;; *) exit 2 ;; esac
[[ "$version" =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}$ ]] || exit 2
base="$PWD/out/releases/$arch"
mkdir -p "$base"
if [[ -e "$base/$version" ]]; then
    echo "Release exists. Choose another VERSION." >&2
    exit 1
fi
temp=$(mktemp -d "$base/.building-XXXXXXXX")
trap 'rm -rf "$temp"' EXIT
docker run --rm --tmpfs /build:exec,size=2g -v "$PWD:/src:ro" -v "$temp:/out" \
    alpine:3.23.8 sh -ec '
        umask 022
        export TMPDIR=/build
        apk add --no-cache kmod cpio python3 squashfs-tools
        sh /src/image/session/install.sh "$1" /build/root
        sh /src/image/session/pack.sh "$1" /build/root /out "$2"
        cd /out
        sha256sum -c SHA256SUMS
    ' sh "$arch" "$version"
mv -nT "$temp" "$base/$version"
[[ ! -d "$temp" ]]
echo "Built $base/$version"

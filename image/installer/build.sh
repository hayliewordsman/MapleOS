#!/bin/sh
# Build only into a fresh directory. Never write to a real block device.
set -eu
cd "$(dirname "$0")/../.."
if [ "$(id -u)" != 0 ]; then
    echo 'The bootc image builder requires rootful Podman on the build host.' >&2
    exit 1
fi
case "$(uname -m)" in
    x86_64|aarch64) arch=$(uname -m);;
    *) echo 'Use an x86-64 or ARM64 build host.' >&2; exit 1;;
esac
image=localhost/maplos:candidate
builder=${MAPL_BUILDER:-quay.io/centos-bootc/bootc-image-builder:latest}
mkdir -p out
out=$(mktemp -d "$PWD/out/installer-$arch-XXXXXXXX")
chmod 755 "$out"
echo "Installer staging in $out"
podman build --format oci -f image/atomic/Containerfile -t "$image" .
podman pull "$builder"
podman image inspect --format '{{.ID}}' "$image" "$builder" >"$out/images.txt"
podman run --rm --privileged --security-opt label=disable \
    -v /var/lib/containers/storage:/var/lib/containers/storage \
    -v "$out:/output" "$builder" --type anaconda-iso --rootfs ext4 "$image"
cd "$out"
iso=$(find . -type f -name '*.iso' -print)
[ -n "$iso" ] && [ -s "$iso" ] || { echo 'Expected one installer ISO' >&2; exit 1; }
sha256sum "$iso" >SHA256SUMS
sha256sum -c SHA256SUMS

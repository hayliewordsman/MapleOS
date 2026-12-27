#!/usr/bin/env bash
# Run from a trusted, clean checkout. This never pushes an image or contacts a VPS.
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ -n $(git status --porcelain --untracked-files=normal) ]]; then
    echo 'Build from a clean checkout so the revision describes the candidate.' >&2
    exit 1
fi
case $(uname -m) in
    x86_64|aarch64) arch=$(uname -m) ;;
    *) exit 1 ;;
esac
revision=$(git rev-parse --verify HEAD)
image="localhost/maplos-test:$revision"
archive="maplOS-test-$arch-$revision.oci.tar"
mkdir -p out
test ! -e "out/$archive"
podman build --format oci --label "org.opencontainers.image.revision=$revision" \
    -f image/atomic/Containerfile -t "$image" .
cd out
podman save --format oci-archive -o "$archive" "$image"
sha256sum "$archive" | tee "$archive.sha256"

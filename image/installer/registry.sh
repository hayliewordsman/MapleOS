#!/usr/bin/env bash
# Push the same local image the installer just wrapped. Do not rebuild it.
set -euo pipefail
arch=$(uname -m)
[[ $arch == x86_64 || $arch == aarch64 ]]
repo=ghcr.io/hayliewordsman/maplos
auth="$RUNNER_TEMP/registry.json"
trap 'sudo rm -f "$auth"' EXIT
printf '%s' "$GH_TOKEN" | sudo podman login --authfile "$auth" --username "$GITHUB_ACTOR" --password-stdin ghcr.io
mkdir -p registry
for delay in 0 15 45; do
    sleep "$delay"
    sudo podman push --authfile "$auth" --digestfile "$RUNNER_TEMP/pushed" \
        localhost/maplos:candidate "docker://$repo:build-$GITHUB_SHA-$arch" && break
done
digest=$(sudo cat "$RUNNER_TEMP/pushed")
[[ $digest =~ ^sha256:[0-9a-f]{64}$ ]]
sudo skopeo inspect --authfile "$auth" --raw "docker://$repo@$digest" > "registry/$arch.json"
echo "${digest#sha256:}  registry/$arch.json" | sha256sum -c -
# Compression may change layer digests. The image config must be identical.
config=$(sudo podman image inspect --format '{{.Id}}' localhost/maplos:candidate)
jq -e --arg hash "sha256:${config#sha256:}" '.config.digest==$hash and (.layers|length)>0' "registry/$arch.json"
echo "$arch $repo@$digest" | tee -a "$GITHUB_STEP_SUMMARY"

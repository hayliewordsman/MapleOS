#!/usr/bin/env bash
# Only add missing files to this commit's draft. Check every server-side digest.
set -euo pipefail
tag=$1
api="repos/$GITHUB_REPOSITORY"
for delay in 1 3 8 15 30; do
    sleep "$delay"
    rid=$(gh api "$api/releases" --jq ".[] | select(.tag_name==\"$tag\" and .draft and .target_commitish==\"$GITHUB_SHA\") | .id") || continue
    if [[ $rid =~ ^[0-9]+$ ]]; then break; fi
done
[[ $rid =~ ^[0-9]+$ ]]
upload() {
    local file=$1 name=${1##*/} hash info id
    hash="sha256:$(sha256sum "$file" | cut -d' ' -f1)"
    for attempt in 1 2 3 4; do
        gh api "$api/releases/$rid" | jq -e --arg sha "$GITHUB_SHA" --arg tag "$tag" '.draft and .target_commitish==$sha and .tag_name==$tag' >/dev/null
        info=$(gh api "$api/releases/$rid/assets" | jq -c --arg n "$name" '.[]|select(.name==$n)')
        if [[ -n $info ]]; then
            if [[ $(jq -r .state <<<"$info") == uploaded ]]; then
                [[ $(jq -r .digest <<<"$info") == "$hash" ]] || return 1
                break
            fi
            [[ $(jq -r .state <<<"$info") == starter ]] || return 1
            id=$(jq -r .id <<<"$info")
            gh api -X DELETE "$api/releases/assets/$id"
        fi
        timeout 360 gh release upload "$tag" "$file" && break
        sleep 10
    done
    gh api "$api/releases/$rid/assets" | jq -e --arg n "$name" --arg d "$hash" '.[] | select(.name==$n and .state=="uploaded" and .digest==$d)' >/dev/null
    echo "Verified $name"
}
pending=()
finish_batch() {
    local pid failed=0
    for pid in "${pending[@]}"; do wait "$pid" || failed=1; done
    pending=()
    return "$failed"
}
for asset in assets/*; do
    upload "$asset" &
    pending+=("$!")
    if (( ${#pending[@]} == 3 )); then finish_batch; fi
done
finish_batch

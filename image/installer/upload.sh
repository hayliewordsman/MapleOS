#!/usr/bin/env bash
# Only add missing files to this commit's draft. Check every server-side digest.
set -euo pipefail
tag=$1
api="repos/$GITHUB_REPOSITORY"
rid=$(gh api "$api/releases" --jq ".[] | select(.tag_name==\"$tag\" and .draft and .target_commitish==\"$GITHUB_SHA\") | .id")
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
for asset in assets/*; do upload "$asset"; done

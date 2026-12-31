#!/bin/bash
# Compare two locally built APKs before attempting an in-place upgrade.
set -euo pipefail
shopt -s inherit_errexit
bt=${BUILD_TOOLS:-$ANDROID_HOME/build-tools/34.0.0}
old=${1:?provide the earlier APK and the update APK}
new=${2:?provide the update APK}

inspect() {
    local apk=$1 metadata signatures
    metadata=$("$bt/aapt" dump badging "$apk")
    signatures=$("$bt/apksigner" verify --min-sdk-version 17 --verbose --print-certs "$apk")
    grep -q "^package: name='org.mapl.localtalk'" <<<"$metadata"
    grep -q "^sdkVersion:'17'" <<<"$metadata"
    grep -q '^Verified using v1 scheme .*: true' <<<"$signatures"
    sed -n "s/^package: .*versionCode='\([0-9]*\)'.*/\1/p" <<<"$metadata"
    sed -n 's/^Signer #[0-9]* certificate SHA-256 digest: //p' <<<"$signatures"
}

before=$(inspect "$old")
after=$(inspect "$new")
old_code=$(head -n1 <<<"$before")
new_code=$(head -n1 <<<"$after")
old_signers=$(tail -n+2 <<<"$before")
new_signers=$(tail -n+2 <<<"$after")
if [[ -z $old_signers || $old_signers != "$new_signers" ]]; then
    echo 'Signing certificates do not match.' >&2
    exit 1
fi
if [[ -z $old_code || -z $new_code || $new_code -le $old_code ]]; then
    echo 'The update must increase the version code.' >&2
    exit 1
fi
echo "API 17 package and signing checks passed for version codes $old_code → $new_code"

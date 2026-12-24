#!/bin/sh
# Two interactive boots of a trusted smoke bundle with a disposable home.
set -eu
bundle=${1:?Specify the smoke bundle}
shift
base=$(mktemp -d)
trap 'rm -rf "$base"' EXIT
export MAPL_TEST_HOME="$base/home.raw"
truncate -s 128M "$MAPL_TEST_HOME"
mkfs.ext4 -q "$MAPL_TEST_HOME"
for step in save restore; do
    case "$step" in
        save) echo 'Edit Notes, wait for autosave, then press Super+Shift+E.';;
        restore) echo 'Check the draft and cursor, then press Super+Shift+E.';;
    esac
    sh "$(dirname "$0")/run.sh" "$bundle" "$@"
done

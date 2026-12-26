#!/bin/sh
set -eu
trap 'swaymsg -q exit >/dev/null 2>&1 || true' EXIT
python3 "$MAPLE_TEST_ROOT/tests/${MAPLE_TEST_SCRIPT:-docking}.py" "$MAPLE_TEST_BASE/maple"
touch "$MAPLE_TEST_BASE/passed"

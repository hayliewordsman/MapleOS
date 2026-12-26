#!/bin/sh
# Spawn a private compositor so the test never rearranges a developer's desktop.
set -eu
cd "$(dirname "$0")/.."
base=$(mktemp -d)
trap 'rm -rf "$base"' EXIT
sh image/atomic/install.sh "$base/maple"
export XDG_DATA_HOME="$base/home/.local/share" XDG_RUNTIME_DIR="$base/run" XDG_CONFIG_HOME="$base/config" HOME="$base/home"
mkdir -m 700 "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME" "$HOME"
unset SWAYSOCK WAYLAND_DISPLAY DISPLAY
export WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=1 WLR_RENDERER=pixman
export QT_QPA_PLATFORM=wayland QT_QUICK_BACKEND=software
export MAPLE_TEST_ROOT="$PWD" MAPLE_TEST_BASE="$base" MAPLE_HANDSET=HEADLESS-1
sed '/^exec /d' image/atomic/sway.conf > "$base/test.conf"
if [ "${1:-}" = tablet ]; then
    export MAPL_FORM_FACTOR=tablet MAPLE_TEST_SCRIPT=tablet
    echo "output HEADLESS-1 mode 1180x820 scale 1" >> "$base/test.conf"
elif [ "${1:-}" = apps ]; then
    export MAPL_FORM_FACTOR=auto MAPLE_TEST_SCRIPT=session_apps
    echo "output HEADLESS-1 mode 390x844 scale 1" >> "$base/test.conf"
elif [ "${1:-}" = sym ]; then
    export MAPL_FORM_FACTOR=keys MAPLE_TEST_SCRIPT=sym MAPL_SYM_DEVICE=0:0:wlr_virtual_keyboard_v1
    echo "output HEADLESS-1 mode 716x720 scale 2" >> "$base/test.conf"
elif [ "${1:-}" = keyboard ] || [ "${1:-}" = fields ]; then
    export MAPL_FORM_FACTOR=auto MAPLE_TEST_SCRIPT="$1"
    echo "output HEADLESS-1 mode 390x844 scale 1" >> "$base/test.conf"
else
    export MAPL_FORM_FACTOR=auto MAPLE_TEST_SCRIPT=docking
    echo "output HEADLESS-1 mode 716x720 scale 2 position 0 0" >> "$base/test.conf"
fi
cat >> "$base/test.conf" <<'CONF'
exec sh "$MAPLE_TEST_ROOT/tests/docking-client.sh"
CONF
timeout 75 sway -c "$base/test.conf"
test -e "$base/passed"

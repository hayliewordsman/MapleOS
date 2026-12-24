#!/bin/sh
# Run the installed supervisor and Wayland shell on a private headless seat.
set -eu
cd "$(dirname "$0")/.."
base=$(mktemp -d)
trap 'rm -rf "$base"' EXIT
sh image/atomic/install.sh "$base/maple"
export XDG_DATA_HOME="$base/home/.local/share" XDG_RUNTIME_DIR="$base/run"
export XDG_CONFIG_HOME="$base/config" HOME="$base/home"
mkdir -m 700 "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME" "$HOME"
unset SWAYSOCK WAYLAND_DISPLAY DISPLAY
export WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=1 WLR_RENDERER=pixman
export QT_QPA_PLATFORM=wayland QT_QUICK_BACKEND=software
export MAPLE_TEST_BASE="$base" MAPLE_HANDSET=HEADLESS-1
export MAPLE_TEST_PROBE="$PWD/tests/restart_client.py"
sed 's|/usr/share/mapleos/session.py|"$MAPLE_TEST_PROBE"|' \
    image/atomic/run-shell > "$base/supervisor"
sed '/^exec /d' image/atomic/sway.conf > "$base/sway.conf"
cat >>"$base/sway.conf" <<'CONF'
output HEADLESS-1 mode 1280x800
exec sh "$MAPLE_TEST_BASE/supervisor"
CONF
mkdir -p "$XDG_CONFIG_HOME/MapleOS"
printf '[FieldNotes]\ntext=Saved before restart\ncursor=4\n' > "$XDG_CONFIG_HOME/MapleOS/notes.ini"
timeout 40 sway -c "$base/sway.conf"
test "$(cat "$base/restored")" = recovered
echo 'PASS restarted the shell and restored the saved draft and cursor on the same seat'

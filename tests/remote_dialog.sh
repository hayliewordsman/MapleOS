#!/bin/bash
# Run in the disposable SSH login's Polkit session. Never type or authorise anything.
set -eu
loginctl list-sessions
export XDG_RUNTIME_DIR=/run/mapl-remote-$(id -u) WAYLAND_DISPLAY=wayland-1 QT_QPA_PLATFORM=wayland
for sock in "$XDG_RUNTIME_DIR"/wayland-*; do
    if [[ -S $sock ]]; then export WAYLAND_DISPLAY=${sock##*/}; break; fi
done
export XDG_DATA_DIRS=/usr/share/mapleos:/usr/local/share:/usr/share
for mode in mapl-dark mapl-light; do
    export XDG_CONFIG_DIRS=/usr/share/mapleos/defaults/$mode:/etc/xdg
    python3 /usr/share/mapleos/dialog_themes.py agent &
    agent=$!
    sleep 2
    kill -0 "$agent"
    timeout 5 pkcheck --action-id org.mapl.android.start --process $$ --allow-user-interaction &
    request=$!
    sleep 2
    grim "$HOME/$mode.png"
    wait "$request" || true
    kill "$agent"
    wait "$agent" || true
done

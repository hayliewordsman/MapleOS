#!/bin/sh
set -eu
src=$(cd "$(dirname "$0")" && pwd)
dest=${1:?Specify a new staging directory}
mkdir -p "$dest"
cp -R "$src/../../shell/." "$dest/"
cp -R "$src/themes" "$dest/"
cp "$src/dialog_themes.py" "$dest/"
python3 "$dest/dialog_themes.py"
cp "$src/../session/SessionState.qml" "$src/Continuity.qml" "$src/session.py" "$src/input_method.py" "$src/typing_policy.py" "$src/touch.py" "$src/touch_panel.py" "$src/tasks.py" "$src/tracker.py" "$src/music.py" "$src/documents.py" "$src/office.py" "$src/suite.py" "$src/devices.py" "$src/ethernet.py" "$src/services.py" "$src/fileops.py" "$src/fontviewer.py" "$src/notifications.py" "$src/communications.py" "$src/bridge.py" "$src/android.py" "$src/updates.py" "$src/software.py" "$src/terminal.py" "$dest/"
cp "$src/greeter.py" "$src/greeter.conf" "$dest/"
chmod -R u=rwX,go=rX "$dest"
install -m755 "$src/start-greeter" "$src/run-greeter" "$src/start-session" "$src/run-shell" "$dest/"

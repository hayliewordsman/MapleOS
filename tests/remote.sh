#!/bin/bash
set -euo pipefail
wayvnc --version
trap 'journalctl --no-pager -u "mapl-remote-*" -u sshd -u polkit -u systemd-logind -n 35; for file in /tmp/*.log; do tail -12 "$file" | cut -c1-160; done' EXIT
source /tests/remote_host.sh
one=/run/mapl-remote-$(id -u birch)
two=/run/mapl-remote-$(id -u cedar)
for i in {1..50}; do
  if [[ -S $one/web.sock && -S $two/web.sock ]]; then break; fi
  sleep .5
done
sleep 3
for dir in "$one" "$two"; do
  test -S "$dir/web.sock" && test -S "$dir/vnc.sock"
  swaymsg -s "$(echo "$dir"/sway-ipc*.sock)" -t get_tree -r | grep -q 'Maple Handset'
done
if runuser -u cedar -- test -S "$one/vnc.sock"; then exit 1; fi
if runuser -u birch -- test -S "$two/web.sock"; then exit 1; fi
echo 'PASS independent Wayland sessions and private sockets'
runuser -u birch -- python3 /tests/remote_wire.py "$one"
tunnel() {
    ssh -i /root/testkey -o StrictHostKeyChecking=accept-new -o ExitOnForwardFailure=yes -o BatchMode=yes -fN -L "127.0.0.1:$2" "$1@127.0.0.1"
}
tunnel cedar "5902:$two/vnc.sock"
tunnel birch "6080:$one/web.sock"
Xvfb :20 -screen 0 1280x720x24 -nolisten tcp > /tmp/xvfb.log 2>&1 &
sleep 1
runuser -u cedar -- env DISPLAY=:20 vncviewer -SecurityTypes None -FullScreen -AlertOnFatalError=0 127.0.0.1::5902 > /tmp/viewer.log 2>&1 &
viewer=$!
sleep 4
kill -0 "$viewer"
DISPLAY=:20 import -window root /review/viewer.png
grep -i 'Enabling continuous updates' /tmp/viewer.log
echo 'PASS TigerVNC Viewer'
headless=$(rpm -ql chromium-headless | grep '/headless_shell$' | head -1)
runuser -u birch -- "$headless" --disable-gpu --no-sandbox --window-size=1280,720 --timeout=9000 --screenshot=/tmp/browser.png http://127.0.0.1:6080/ >/tmp/browser.log 2>&1
cp /tmp/browser.png /review/browser.png
ssh -i /root/testkey -o BatchMode=yes spruce@127.0.0.1 dbus-run-session -- bash /tests/remote_dialog.sh
cp /home/spruce/mapl-*.png /review/
for colour in "mapl-dark:211D1E" "mapl-light:FFFAF4"; do
  convert /review/"${colour%:*}".png -crop 420x190+430+265 -format %c histogram:info:- | grep -i "#${colour#*:}" | awk '{if ($1+0>3000) found++} END{exit !found}'
done
for f in /review/*.png; do
  test "$(identify -format '%k' "$f")" -gt 120
done
echo 'PASS two simultaneous viewers'

for user in birch cedar spruce; do
    echo '[]' | "$admin" stop "$user"
    test ! -e /run/mapl-remote-$(id -u "$user")
done
echo "PASS SSH forwarding, service stop and socket cleanup"

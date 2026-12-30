#!/bin/bash
set -euo pipefail
trap 'for file in /tmp/*.log; do echo "$file"; tail -20 "$file" | cut -c1-180; done' EXIT
wayvnc --version
for user in birch cedar; do
  dir=/run/mapl-remote-$(id -u "$user")
  install -d -m700 -o "$user" "$dir"
  runuser -u "$user" -- env XDG_RUNTIME_DIR="$dir" python3 -I /usr/share/mapleos/remote_session.py 1280x720 web >"/tmp/$user.log" 2>&1 &
done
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
# Disposable loopback proxies stand in for SSH in this networkless test namespace.
runuser -u cedar -- socat TCP-LISTEN:5902,bind=127.0.0.1,reuseaddr,fork UNIX-CONNECT:"$two/vnc.sock" &
runuser -u birch -- socat TCP-LISTEN:6080,bind=127.0.0.1,reuseaddr,fork UNIX-CONNECT:"$one/web.sock" &
Xvfb :20 -screen 0 1280x720x24 -nolisten tcp > /tmp/xvfb.log 2>&1 &
sleep 1
runuser -u cedar -- env DISPLAY=:20 vncviewer -SecurityTypes None -FullScreen -AlertOnFatalError=0 127.0.0.1::5902 > /tmp/viewer.log 2>&1 &
viewer=$!
sleep 4
kill -0 "$viewer"
DISPLAY=:20 import -window root /review/viewer.png
grep -i 'desktop name\|using pixel format\|server pixel format' /tmp/viewer.log
echo 'PASS TigerVNC Viewer'
headless=$(rpm -ql chromium-headless | grep '/headless_shell$' | head -1)
runuser -u birch -- "$headless" --disable-gpu --no-sandbox --window-size=1280,720 --timeout=9000 --screenshot=/tmp/browser.png http://127.0.0.1:6080/ >/tmp/browser.log 2>&1
cp /tmp/browser.png /review/browser.png
for f in /review/*.png; do
  test "$(identify -format '%k' "$f")" -gt 120
done
echo 'PASS two simultaneous viewers'

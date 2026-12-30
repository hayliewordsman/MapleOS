#!/bin/bash
set -euo pipefail
admin=/usr/libexec/mapl-remote-admin
systemctl is-system-running --wait || systemctl --failed
systemctl start systemd-logind polkit || journalctl -u systemd-logind -u polkit --no-pager -n 20
# Keys exist only inside this isolated network namespace. Never allow password login.
ssh-keygen -A
ssh-keygen -q -t ed25519 -N '' -f /root/testkey
mkdir -p /run/sshd
/usr/sbin/sshd -o ListenAddress=127.0.0.1 -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no
python3 -c 'import secrets,json; print(json.dumps([secrets.token_hex(20)]))' | "$admin" create spruce
for user in birch cedar spruce; do
    install -d -m 700 -o "$user" /home/"$user"/.ssh
    install -m 600 -o "$user" /root/testkey.pub /home/"$user"/.ssh/authorized_keys
    mode=true
    if [[ $user == spruce ]]; then mode=false; fi
    echo '["1280x720",100,2048,'"$mode"']' | "$admin" start "$user"
done
"$admin" status | python3 -c 'import json,sys; assert json.load(sys.stdin)["running"] == 3'
"$admin" status | python3 -c 'import json,sys; assert {u["name"] for u in json.load(sys.stdin)["users"] if u["web"]} == {"birch","cedar"}'
test ! -e /run/mapl-remote-$(id -u spruce)/web.sock
for user in birch cedar spruce; do
    systemctl show "mapl-remote-$(id -u "$user").service" -p MemoryMax -p CPUQuotaPerSecUSec
done
echo 'PASS three simultaneous systemd desktops including a viewer-only session'

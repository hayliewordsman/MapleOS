#!/usr/bin/env bash
# Disposable GitHub runner only. Never accept an installation device argument.
set -euo pipefail
[[ $EUID == 0 && $# == 0 && -f tests/atomic/Containerfile ]]
case $(uname -m) in
    x86_64)
        emulator=(qemu-system-x86_64 -machine q35)
        firmware=/usr/share/OVMF/OVMF_CODE_4M.fd
        variables=/usr/share/OVMF/OVMF_VARS_4M.fd
        console=ttyS0;;
    aarch64)
        emulator=(qemu-system-aarch64 -machine virt -device virtio-gpu-pci)
        firmware=/usr/share/AAVMF/AAVMF_CODE.fd
        variables=/usr/share/AAVMF/AAVMF_VARS.fd
        console=ttyAMA0;;
    *) exit 1;;
esac
if [[ -c /dev/kvm ]]; then
    emulator+=(-accel kvm -cpu host)
else
    emulator+=(-accel tcg -cpu max)
fi
lab=$(mktemp -d /var/tmp/mapl-check.XXXXXXXX)
cd "$lab"
cleanup() {
    if [[ -f http.log ]]; then tail -10 http.log; fi
    if [[ -n ${vm:-} ]]; then
        if [[ -f console.log ]]; then tail -50 console.log; fi
        kill "$vm" 2>/dev/null || true
    fi
    if [[ -n ${server:-} ]]; then kill "$server" 2>/dev/null || true; fi
    if [[ -n ${registry:-} ]]; then podman rm -f "$registry" >/dev/null || true; fi
    gpgconf --kill gpg-agent || true
    rm -rf -- "$lab"
}
export GNUPGHOME="$lab/gnupg"
trap cleanup EXIT
mkdir -m 700 gnupg
mkdir context signatures
cp "$OLDPWD/tests/atomic/Containerfile" context/
ssh-keygen -q -t ed25519 -N '' -f id
gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'maplOS ephemeral VM test' rsa2048 sign 1d
fingerprint=$(gpg --list-keys --with-colons | awk -F: '$1=="fpr" {print $10;exit}')
gpg --export "$fingerprint" >context/test.gpg
echo '[[registry]]
location = "10.0.2.2:5000"
insecure = true' >context/registry.conf
echo 'docker:
  10.0.2.2:5000:
    lookaside: http://10.0.2.2:8000' >context/signatures.yaml
echo '{"default":[{"type":"reject"}],"transports":{"docker":{"10.0.2.2:5000/maplos":[
  {"type":"signedBy","keyType":"GPGKeys","keyPath":"/usr/share/maplos-test.gpg",
   "signedIdentity":{"type":"matchRepoDigestOrExact"}}]}}}' >context/policy.json
# The install source lives only in rootful Podman on this disposable runner.
# Apply this exception exclusively to the installer process. The on-disk
# policy still rejects all unsigned images, including local ones.
python3 - <<'POLICY'
import json
from pathlib import Path
policy = json.loads(Path("context/policy.json").read_text())
policy["transports"]["containers-storage"] = {"": [{"type": "insecureAcceptAnything"}]}
Path("install-policy.json").write_text(json.dumps(policy))
POLICY
for slot in a b; do
    podman build --build-arg SLOT="$slot" -t "localhost/maplos:$slot" context
done
target=10.0.2.2:5000/maplos:testing
registry=$(podman run -d -p 127.0.0.1:5000:5000 docker.io/library/registry:2)
podman push --tls-verify=false localhost/maplos:b docker://127.0.0.1:5000/maplos:testing
skopeo inspect --tls-verify=false --raw docker://127.0.0.1:5000/maplos:testing >manifest
hash=$(sha256sum manifest | cut -d' ' -f1)
mkdir -p "signatures/maplos@sha256=$hash"
python3 -m http.server 8000 --bind 127.0.0.1 --directory signatures >http.log 2>&1 &
server=$!

echo 'Installing to a new sparse file'
truncate -s 16G system.raw
podman run --rm --privileged --pid=host --security-opt label=disable \
    -v /dev:/dev -v /var/lib/containers:/var/lib/containers \
    -v "$lab/install-policy.json:/etc/containers/policy.json:ro" \
    -v "$lab:/disk" --entrypoint /usr/bin/bootc localhost/maplos:a \
    install to-disk --via-loopback --generic-image --filesystem ext4 \
    --target-imgref "$target" --enforce-container-sigpolicy --skip-fetch-check \
    --root-ssh-authorized-keys /disk/id.pub --karg "console=$console,115200n8" /disk/system.raw
cp "$variables" vars.fd
truncate -s 256M home.raw
umask 077
head -c 64 /dev/urandom >home.key
remote() {
    # Software-emulated ARM64 can take several seconds just to send a banner.
    # Use one multiplexed connection per VM boot, including the readiness probe.
    ssh -o ConnectTimeout=60 -o BatchMode=yes -o UserKnownHostsFile="$lab/hosts" \
        -o ControlMaster=auto -o ControlPersist=120 -S "$lab/ssh-$vm" \
        -o StrictHostKeyChecking=accept-new -i id -p 2222 root@127.0.0.1 "$@"
}
boot() {
    echo "Booting deployment $1"
    # Boot only from disk. Avoid requiring the optional iPXE firmware on ARM.
    "${emulator[@]}" -m 3072 -smp 2 \
        -drive if=pflash,format=raw,readonly=on,file="$firmware" \
        -drive if=pflash,format=raw,file=vars.fd \
        -drive file=system.raw,if=virtio,format=raw \
        -drive file=home.raw,if=none,id=data,format=raw \
        -device virtio-blk-pci,drive=data,serial=mapl-ci-home \
        -netdev user,id=testnet,hostfwd=tcp:127.0.0.1:2222-:22 \
        -device virtio-net-pci,netdev=testnet,romfile= \
        -display none -serial file:console.log -no-reboot &
    vm=$!
    local deadline=$((SECONDS + 1200))
    while ((SECONDS < deadline)); do
        if remote "systemctl is-active --quiet greetd" 2>/dev/null; then
            remote "set -e; bootc status; test \"\$(cat /usr/share/maplos-slot)\" = $1; grep -Fq maplOS /etc/issue; systemctl is-active greetd"
            return
        fi
        kill -0 "$vm" 2>/dev/null || break
        sleep 5
    done
    tail -80 console.log
    return 1
}
# The raw image and random key exist only for this run. Never format the
# system disk. The guest must resolve the runner's explicit virtio serial.
home_disk=/dev/disk/by-id/virtio-mapl-ci-home
unlock_home() {
    remote "set -e; cryptsetup isLuks $home_disk; cryptsetup open --key-file=- $home_disk testhome" <home.key
    if [[ $1 == initial ]]; then
        remote 'mkfs.ext4 -q /dev/mapper/testhome'
    fi
    remote 'set -e; mkdir -p /var/home; mount /dev/mapper/testhome /var/home; cryptsetup status testhome'
}
check_data() {
    remote 'set -e; mountpoint -q /var/home; cd /var/home/tester/.config/MapleOS
        grep -Fx text=draft notes.ini; grep -Fx triangle=hub shortcuts.ini
        grep -Fx position=12500 Music.conf
        grep -Fx "Field journal" office-marker
        cd /var/home/tester
        sha256sum -c saved-data.sha256
        test -f /usr/share/mapleos/services.py
        test -x /usr/bin/secret-tool
        python3 -c "import gi, sqlite3; gi.require_version(\"Vte\", \"2.91\")"'
}
shutdown_vm() {
    remote 'systemctl poweroff --no-block' || true
    timeout 1200 tail --pid="$vm" -f /dev/null
    wait "$vm"
    vm=
}
boot a
remote "set -e; test -b $home_disk; cryptsetup luksFormat --type luks2 --batch-mode --pbkdf-memory 65536 --key-file=- $home_disk" <home.key
unlock_home initial
remote 'set -e; useradd -m tester
    cd /var/home/tester
    install -d -o tester -g tester -m 700 .config .config/MapleOS
    cd .config/MapleOS
    printf "[FieldNotes]\ntext=draft\ncursor=4\n" >notes.ini
    printf "[MapleKeys]\ncomplete=true\ntriangle=hub\nsquare=notes\n" >shortcuts.ini
    printf "[General]\nposition=12500\n" >Music.conf
    printf "Field journal\n" >office-marker
    cd /var/home/tester
    install -d -m 700 .local/share/maplos/hub Documents
    printf "Pending reply\n" >.local/share/maplos/hub/draft-marker
    printf "Birch Grove\n" >Documents/notes.txt
    sha256sum .config/MapleOS/* .local/share/maplos/hub/draft-marker Documents/notes.txt >saved-data.sha256
    chown -R tester:tester .config .local Documents saved-data.sha256'
check_data
if remote 'bootc upgrade' >unsigned.log 2>&1; then
    echo 'Unsigned deployment accepted' >&2
    exit 1
fi
cat unsigned.log
grep -Eiq 'signature|signed' unsigned.log
skopeo standalone-sign --output "signatures/maplos@sha256=$hash/signature-1" manifest "$target" "$fingerprint"
skopeo standalone-verify manifest "$target" "$fingerprint" "signatures/maplos@sha256=$hash/signature-1"
# Interrupt the update client, then verify a new boot kept A and the data.
remote 'timeout -k 10 1 bootc upgrade --download-only; test "$?" = 124'
shutdown_vm
boot a
unlock_home again
check_data
if [[ $(uname -m) == aarch64 ]]; then
    # TCG can take many minutes to commit a deployment. Let systemd report
    # the result before losing the guest journal during shutdown. The longer
    # stop deadline exists in /run on the test guest only.
    remote 'set -e
        unit=ostree-finalize-staged.service
        mkdir -p "/run/systemd/system/$unit.d"
        printf "[Service]\nTimeoutStopSec=30min\n" >"/run/systemd/system/$unit.d/emulation.conf"
        systemctl daemon-reload
        bootc upgrade --download-only
        bootc upgrade --from-downloaded
        bootc status
        systemctl is-active "$unit"
        systemctl stop "$unit" || { journalctl -u "$unit" -n 50; exit 1; }
        journalctl -u "$unit" -n 20
        test "$(systemctl show "$unit" -p Result --value)" = success
        ostree admin status'
else
    # Exercise the extra reboot between download and activation on x86-64.
    remote 'bootc upgrade --download-only'
    shutdown_vm
    boot a
    unlock_home again
    check_data
    remote 'bootc upgrade'
fi
shutdown_vm
podman stop "$registry" >/dev/null
kill "$server"
server=
boot b
unlock_home again
check_data
remote 'bootc rollback'
shutdown_vm
boot a
unlock_home again
check_data
shutdown_vm
echo 'PASS interrupted download, signed update and offline rollback with LUKS2 home'

#!/bin/sh
# Build only into a fresh directory. Never write to a real block device.
set -eu
cd "$(dirname "$0")/../.."
if [ "$(id -u)" != 0 ]; then
    echo 'The bootc image builder requires rootful Podman on the build host.' >&2
    exit 1
fi
case "$(uname -m)" in
    x86_64|aarch64) arch=$(uname -m);;
    *) echo 'Use an x86-64 or ARM64 build host.' >&2; exit 1;;
esac
image=localhost/maplos:candidate
builder=${MAPL_BUILDER:-quay.io/centos-bootc/bootc-image-builder:latest}
mkdir -p out
out=$(mktemp -d "$PWD/out/installer-$arch-XXXXXXXX")
chmod 755 "$out"
echo "Installer staging in $out"
podman build --format oci --label "org.opencontainers.image.revision=${MAPL_REVISION:-local}" \
    --label org.opencontainers.image.source=https://github.com/hayliewordsman/MapleOS -f image/atomic/Containerfile -t "$image" .
# Check the installed shell in the actual payload before wrapping it in an ISO.
(
    cd shell
    sha256sum MapleUI/Wordmark.qml MapleUI/Style.qml MapleUI/fonts/mapl-Serif-SemiBold.ttf \
        MapleUI/fonts/mapl-Sans-Medium.ttf maple.svg Greeter.qml Preview.qml SessionReview.qml \
        SuiteHome.qml Office.qml TabletHome.qml Notes.qml NoteLibrary.qml NoteImport.qml MobilePages.qml \
        Files.qml FontViewer.qml Music.qml HubInbox.qml HubReply.qml AppMarket.qml UpdateChannels.qml Dock.qml EthernetSetup.qml SettingsApp.qml SettingsDetails.qml ControlCenter.qml MapleUI/Preferences.qml TaskList.qml
    sha256sum ../image/atomic/input_method.py ../image/atomic/typing_policy.py ../image/atomic/touch.py ../image/atomic/touch_panel.py ../image/session/SessionState.qml ../image/atomic/documents.py ../image/atomic/office.py ../image/atomic/suite.py \
        ../image/atomic/Continuity.qml ../image/atomic/devices.py | sed 's|  .*/|  |'
    (cd ../image/atomic && sha256sum session.py music.py ethernet.py services.py fileops.py fontviewer.py notifications.py communications.py bridge.py android.py updates.py software.py terminal.py start-session greeter.py start-greeter run-greeter greeter.conf)
    (cd ../image/atomic && sha256sum themes/*/gtk-3.0/gtk.css themes/authorisation.qss themes/browser.css themes/newtab.css themes/compact.css)
) >"$out/shell.sha256"
podman run --rm -i --network none --workdir /usr/share/mapleos \
    --entrypoint /usr/bin/sha256sum "$image" -c - <"$out/shell.sha256"
podman run --rm --network none --entrypoint /usr/bin/cat "$image" /etc/issue >"$out/issue"
cmp image/atomic/issue "$out/issue"
podman run --rm --network none --entrypoint /usr/bin/cat "$image" /etc/greetd/config.toml >"$out/greetd.toml"
cmp image/atomic/greetd.toml "$out/greetd.toml"
podman run --rm --network none --entrypoint /bin/sh "$image" -ec '
    test -s /usr/share/applications/org.mapl.Fonts.desktop
    for tool in nmcli ip getent; do command -v "$tool" >/dev/null || exit 1; done
    test -x /usr/bin/fc-list
    test -x /usr/libexec/mapl-sway
    test -f /usr/share/polkit-1/actions/org.mapl.android.policy
    grep -Eh "(binder_linux|rust_binder)[.]ko" /usr/lib/modules/*/modules.dep /usr/lib/modules/*/modules.builtin || echo "No Binder module found"
    test -s /usr/share/waydroid-extra/images/system.img
    test -s /usr/share/waydroid-extra/images/vendor.img
    test -s /usr/share/mapleos/android/org.fdroid.fdroid.apk
    test -s /usr/share/mapleos/android/com.aurora.store.apk
    test -x /usr/libexec/maplos-admin
    test -x /usr/libexec/mapl-remote-admin
    test -s /usr/share/mapleos/remote_session.py
    test -s /usr/share/novnc/vnc.html
    test -x /usr/bin/wayvnc
    if systemctl is-enabled --quiet waydroid-container.service; then exit 1; fi
    test -x /usr/sbin/chpasswd
    test -x /usr/sbin/useradd
    test -x /usr/bin/thunderbird
    test -x /usr/share/mapleos/thunderbird/host.py
    test -s /usr/share/mapleos/thunderbird/hub.xpi
    test -s /usr/share/applications/org.mapl.Browser.desktop
    test -x /usr/bin/mapl-browser
    test -s /usr/share/mapleos/lxqt/themes/mapl-dark/lxqt-policykit-agent.qss
    test -s /usr/share/mapleos/lxqt/themes/mapl-light/lxqt-policykit-agent.qss
    grep -q NoDefaultBookmarks /usr/lib64/firefox/distribution/policies.json
    test -s /usr/share/icons/hicolor/128x128/apps/thunderbird.png
    for module in writer calc impress draw base math; do
        test -s /usr/share/mapleos/MapleUI/office/$module.svg
        grep -qx "Icon=mapl-office-$module" /usr/share/applications/libreoffice-$module.desktop
    done
    grep -q GTK_CSD=1 /usr/lib64/libreoffice/program/soffice
    test -s /usr/lib64/libreoffice/program/intro.png
    test -s /usr/lib64/mozilla/native-messaging-hosts/org.maplos.hub.json
    test -s /usr/lib64/thunderbird/distribution/policies.json'
podman pull "$builder"
podman image inspect --format '{{.ID}}' "$image" "$builder" >"$out/images.txt"
podman run --rm --privileged --security-opt label=disable \
    -v /var/lib/containers/storage:/var/lib/containers/storage \
    -v "$out:/output" "$builder" --type anaconda-iso --rootfs ext4 "$image"
cd "$out"
iso=$(find . -type f -name '*.iso' -print)
[ -n "$iso" ] && [ -s "$iso" ] || { echo 'Expected one installer ISO' >&2; exit 1; }
python3 ../../image/installer/brand.py "$iso"
sha256sum "$iso" >SHA256SUMS
sha256sum -c SHA256SUMS

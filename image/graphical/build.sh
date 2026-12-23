#!/bin/sh
# Build inside a disposable Alpine 3.23 x86-64 container with the repo mounted at /src.
set -eu
base=/src/out/MapleOS-0.1-dev-x86_64.iso
cd /src/out
sha256sum -c MapleOS-0.1-dev-x86_64.iso.sha256
cd /
kver=$(basename /lib/modules/*)
tmp=$(mktemp -d)
output=$(mktemp -d /job/.maple.XXXXXX)
trap 'rm -rf -- "$tmp" "$output"' EXIT
root=$tmp/root
mkdir -p "$root/maple" "$root/usr/lib" "$root/lib/modules/$kver" "$root/etc"
mkdir -p "$root/etc/fonts"
printf '<fontconfig><dir>/maple/MapleUI/fonts</dir><cachedir>/tmp/fonts</cachedir></fontconfig>\n' > "$root/etc/fonts/fonts.conf"
cp -R /src/shell/. "$root/maple/"
sh /src/image/graphical/strip-keymap.sh > "$root/maple/strip.qmap"
cp /src/image/graphical/init "$root/maple-init"
chmod +x "$root/maple-init"
printf 'ID=mapleos\nNAME=MapleOS\nVERSION_ID=0.2-dev\n' > "$root/etc/os-release"
for driver in evdev psmouse bochs; do
    modprobe -S "$kver" --show-depends "$driver" | awk '$1=="insmod"{print $2}'
done | sort -u | while read -r driver; do cp --parents "$driver" "$root"; done
cp /lib/modules/"$kver"/modules.* "$root/lib/modules/$kver/"
mv "$root/lib/modules" "$root/usr/lib/"
rmdir "$root/lib"
qt=/usr/lib/qt6
for file in "$qt"/bin/qmlscene "$qt"/plugins/platforms/libqlinuxfb.so \
    "$qt"/plugins/generic/libqevdev* "$qt"/plugins/imageformats/libqjpeg.so \
    "$qt"/plugins/imageformats/libqsvg.so "$qt"/qml/QtCore "$qt"/qml/QtQml "$qt"/qml/QtQuick/Layouts \
    "$qt"/qml/QtQuick/Templates "$qt"/qml/QtQuick/Window "$qt"/qml/QtQuick/Controls/Basic \
    "$qt"/qml/QtQuick/Controls/impl "$qt"/qml/QtQuick/*.* "$qt"/qml/QtQuick/qmldir \
    "$qt"/qml/QtQuick/Controls/*.* "$qt"/qml/QtQuick/Controls/qmldir; do
    cp -R --parents "$file" "$root/"
done
# Resolve only the dependencies of the runtime plugins included above.
find "$root/usr/lib/qt6" -type f \( -name '*.so' -o -name qmlscene \) -exec ldd {} \; \
    | awk '$2=="=>" && $3 ~ /^\// { print $1 }' | sort -u > "$tmp/libraries"
while read -r lib; do
    if [ -f "/usr/lib/$lib" ]; then ln "$(readlink -f "/usr/lib/$lib")" "$root/usr/lib/$lib"
    elif [ -f "/usr/lib/libproxy/$lib" ]; then cp --parents "/usr/lib/libproxy/$lib" "$root/"
    elif [ -f "/lib/$lib" ]; then ln "$(readlink -f "/lib/$lib")" "$root/usr/lib/$lib"
    else echo "Missing library $lib" >&2; exit 1; fi
done < "$tmp/libraries"
cp /boot/initramfs-virt "$tmp/initrd"
(cd "$root" && find . -mindepth 1 | cpio -o -H newc --owner=0:0 | gzip -1) >> "$tmp/initrd"
args="quiet rdinit=/maple-init console=tty0 console=ttyS0,115200"
case "${MAPLE_PROFILE:-generic}" in
    generic) args="$args video=1440x900"; name=MapleOS-0.2-dev-x86_64.iso ;;
    keys) args="$args video=720x720 maple.profile=keys"; name=MapleOS-0.2-keys-x86_64.iso ;;
    *) echo "Expected MAPLE_PROFILE=generic or keys" >&2; exit 2 ;;
esac
printf 'DEFAULT maple\nLABEL maple\n KERNEL /boot/vmlinuz-virt\n INITRD /boot/initramfs-virt\n APPEND %s\n' "$args" > "$tmp/syslinux.cfg"
printf 'set timeout=0\nmenuentry "MapleOS 0.2 dev" {\n linux /boot/vmlinuz-virt %s\n initrd /boot/initramfs-virt\n}\n' "$args" > "$tmp/grub.cfg"
xorriso -abort_on FAILURE -indev "$base" -outdev "$output/$name" \
    -rm_r /boot/config-6.18.60-0-virt /boot/System.map-6.18.60-0-virt -- \
    -map /boot/vmlinuz-virt /boot/vmlinuz-virt -map "$tmp/initrd" /boot/initramfs-virt \
    -map "$tmp/grub.cfg" /boot/grub/grub.cfg -map "$tmp/syslinux.cfg" /boot/syslinux/syslinux.cfg \
    -boot_image any replay -commit -end
mv "$output/$name" /job/
cd /job && sha256sum "$name" > "$name.sha256"

#!/bin/sh
# Run only inside the disposable Fedora builder stage.
set -eu
dnf -y --setopt=install_weak_deps=False install gcc meson ninja-build patch tar gzip /usr/bin/curl \
    'pkgconfig(wlroots-0.19)' json-c-devel pcre2-devel wayland-devel wayland-protocols-devel \
    libxkbcommon-devel cairo-devel pango-devel pixman-devel libevdev-devel libinput-devel \
    libxcb-devel libdrm-devel systemd-devel xcb-util-wm-devel
curl -fLsS --retry 3 https://codeload.github.com/swaywm/sway/tar.gz/refs/tags/1.11 -o sway.tar.gz
echo '034ec4519326d6af5275814700dde46e852c5174614109affe4c86b2fbee062a  sway.tar.gz' | sha256sum -c -
tar -xzf sway.tar.gz
cd sway-1.11
patch -p1 < ../workarea.patch
patch -p1 < ../minimize.patch
cp ../workarea.c sway/tree/
meson setup build --wrap-mode=nofallback --buildtype=release -Dswaybar=false -Dswaynag=false -Dman-pages=disabled -Dtray=disabled
ninja -C build sway/sway
install -Dm755 build/sway/sway /out/mapl-sway
install -m644 LICENSE /out/LICENSE

FROM localhost/mapl-sway
RUN dnf -y --setopt=install_weak_deps=False install sway python3-pyside6 qt6-qtwayland qt6-qtsvg qt6-qtmultimedia grim util-linux wtype dbus-daemon dejavu-sans-fonts python3-gobject gobject-introspection gtk3 vte291 wayvnc novnc python3-aiohttp tigervnc xorg-x11-server-Xvfb systemd dbus-broker openssh-server openssh-clients polkit lxqt-policykit shadow-utils ImageMagick chromium-headless && \
    install -m755 /out/mapl-sway /usr/libexec/mapl-sway && useradd -m birch && useradd -m cedar
COPY shell/ /usr/share/mapleos/
COPY image/atomic/*.py image/atomic/Continuity.qml image/session/SessionState.qml image/atomic/start-session image/atomic/run-shell image/atomic/sway.conf /usr/share/mapleos/
RUN chmod +x /usr/share/mapleos/{start-session,run-shell} && test -s /usr/share/novnc/vnc.html
COPY image/atomic/remote_admin.py /usr/libexec/mapl-remote-admin
RUN chmod 755 /usr/libexec/mapl-remote-admin

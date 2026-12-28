"""Exercise real xdg-shell requests on the image compositor with no display."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickWindow as QWindow
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt


def sway(*args):
    return json.loads(subprocess.check_output(["swaymsg", "-r", *args]))


def rect(name):
    def walk(node):
        if node.get("name") == name:
            assert not node["fullscreen_mode"], node
            return node["rect"]
        for child in node["nodes"] + node["floating_nodes"]:
            found = walk(child)
            if found:
                return found
    return walk(sway("-t", "get_tree"))


def check(name, zoom=False):
    QTest.qWait(500)
    area = rect(name)
    print(name, area, flush=True)
    assert area["y"] >= 48 and area["y"] + area["height"] <= 658
    if zoom:
        assert area["height"] == 610 and area["width"] == 1024


with tempfile.TemporaryDirectory() as base:
    os.environ.update(XDG_RUNTIME_DIR=base, WLR_BACKENDS="headless", WLR_RENDERER="pixman",
                      WLR_LIBINPUT_NO_DEVICES="1", QT_QPA_PLATFORM="wayland",
                      QT_QUICK_BACKEND="software")
    config = Path(base) / "sway.conf"
    config.write_text("output * mode 1024x768\n" + "\n".join(
        line for line in Path("image/atomic/sway.conf").read_text().splitlines()
        if not line.startswith("exec ")))
    process = subprocess.Popen(["/out/mapl-sway", "-c", str(config)])
    try:
        for _ in range(50):
            time.sleep(.1)
            sockets = list(Path(base).glob("sway-ipc*.sock"))
            if sockets:
                break
        os.environ["SWAYSOCK"] = str(sockets[0])
        os.environ["WAYLAND_DISPLAY"] = next(p.name for p in Path(base).glob("wayland-*") if p.is_socket())
        app = QGuiApplication([])
        app.setDesktopFileName("org.example.Outside")
        main = QWindow()
        main.setTitle("External")
        main.resize(640, 420)
        main.show()
        check("External")
        for y in (-200, 580):
            sway(f'[title="^External$"] move absolute position 15 {y}')
            check("External")
        main.showMaximized()
        check("External", True)
        main.showNormal()
        check("External")
        assert rect("External")["height"] == 420
        main.showFullScreen()
        check("External", True)
        dialog = QWindow()
        dialog.setTransientParent(main)
        dialog.setFlags(Qt.Dialog)
        dialog.setTitle("Dialog")
        dialog.resize(600, 920)
        dialog.show()
        check("Dialog")
        print("PASS external window, move, maximize, restore, fullscreen and transient dialog")
        terminal = subprocess.Popen(["python3", "image/atomic/terminal.py"])
        QTest.qWait(1800)
        assert terminal.poll() is None, "Fedora Terminal exited at startup"
        marker = Path(base) / "terminal-check"
        subprocess.run(["wtype", "touch " + str(marker)], check=True)
        subprocess.run(["wtype", "-k", "Return"], check=True)
        QTest.qWait(400)
        assert marker.is_file(), "Terminal did not accept keyboard input"
        subprocess.run(["wtype", "exit", "-k", "Return"], check=True)
        assert terminal.wait(timeout=4) == 0
        print("PASS Fedora Terminal, shell input and exit")
    finally:
        process.terminate()
        process.wait(timeout=8)

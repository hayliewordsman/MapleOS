"""Exercise real xdg-shell requests on the image compositor with no display."""
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickWindow as QWindow
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt, QObject
from PySide6.QtQml import QQmlApplicationEngine
from PIL import Image, ImageChops
from wayland_pointer import Pointer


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


def screen():
    QTest.qWait(450)
    return Image.open(BytesIO(subprocess.check_output(["grim", "-"]))).convert("RGB")


def check_menu(name, launch):
    before = screen()
    launch()
    after = screen()
    before.save("/review/" + name + "-before.png")
    after.save("/review/" + name + "-after.png")
    print("Window state", [(w.title(), w.width(), w.height(), w.isVisible(), w.isActive()) for w in app.allWindows()], flush=True)
    box = ImageChops.difference(before, after).crop((0, 40, 1024, 665)).getbbox()
    print(name, box, flush=True)
    assert box and box[2] - box[0] >= 240
    assert abs(box[0] + box[2] - 1024) < 8 and abs(box[1] + box[3] + 80 - 706) < 12
    assert before.crop((0, 665, 1024, 768)) == after.crop((0, 665, 1024, 768))
    subprocess.run(["wtype", "-k", "Escape"], check=True)
    QTest.qWait(300)


with tempfile.TemporaryDirectory() as base:
    runtime = Path(base) / "run"
    runtime.mkdir(mode=0o700)
    os.environ.update(MAPLE_TEST_BASE=base, XDG_RUNTIME_DIR=str(runtime), WLR_BACKENDS="headless", WLR_RENDERER="pixman",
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
            sockets = list(runtime.glob("sway-ipc*.sock"))
            if sockets:
                break
        os.environ["SWAYSOCK"] = str(sockets[0])
        os.environ["WAYLAND_DISPLAY"] = next(p.name for p in runtime.glob("wayland-*") if p.is_socket())
        # Keep a seat keyboard present between individual wtype commands.
        # GTK and Qt discover the keyboard capability when their windows map.
        keyboard = subprocess.Popen(["wtype", "-s", "45000"])
        time.sleep(.3)
        assert any(row["type"] == "keyboard" for row in sway("-t", "get_inputs"))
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
        main.showMinimized()
        QTest.qWait(450)
        scratch = next(n for n in sway("-t", "get_tree")["nodes"] if n["name"] == "__i3")
        assert scratch["name"] == "__i3" and "External" in json.dumps(scratch)
        sway('[title="^External$"] scratchpad show, focus')
        check("External")
        assert main.isActive()
        print("PASS client minimize and Dock restore")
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
        main.hide()
        dialog.hide()
        QTest.qWait(300)
        terminal = subprocess.Popen(["python3", "image/atomic/terminal.py"])
        QTest.qWait(1800)
        assert terminal.poll() is None, "Fedora Terminal exited at startup"
        marker = Path(base) / "terminal-check"
        subprocess.run(["wtype", "-s", "200", "-d", "30", "touch " + str(marker)], check=True)
        subprocess.run(["wtype", "-k", "Return"], check=True)
        QTest.qWait(400)
        assert marker.is_file(), "Terminal did not accept keyboard input"
        subprocess.run(["wtype", "exit", "-k", "Return"], check=True)
        assert terminal.wait(timeout=4) == 0
        print("PASS Fedora Terminal, shell input and exit")
        app.setDesktopFileName("org.mapleos.Session")
        engine = QQmlApplicationEngine()
        engine.setInitialProperties(dict(title="Maple Handset", liveSession=True,
                                         shellOnly=True, minimized=True, overlayOpen=False))
        engine.load(str(Path("shell/Preview.qml").resolve()))
        desktop, = engine.rootObjects()
        QTest.qWait(700)
        assert desktop.width() == 1024
        def launch_apps():
            subprocess.run(["wtype", "-M", "alt", "-k", "F3", "-m", "alt"], check=True)
        check_menu("Apps", launch_apps)
        pointer = Pointer()
        check_menu("System", lambda: pointer.press(45, 18, 1024, 768))
        desktop.openPersonal("App Market")
        QTest.qWait(500)
        field = desktop.findChild(QObject, "searchMarket")
        subprocess.run(["wtype", "app"], check=True)
        QTest.qWait(350)
        assert field.property("text") == "app", "Market missed seat keyboard input"
        print("PASS centred Wayland menus and keyboard input in App Market")
    finally:
        if "keyboard" in locals():
            keyboard.terminate()
            keyboard.wait(timeout=4)
        process.terminate()
        process.wait(timeout=8)

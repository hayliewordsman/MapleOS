"""Launch the desktop apps in the disposable Fedora compositor test."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
sys.path.insert(0, "image/atomic")
import suite
from tasks import records

def windows():
    tree = json.loads(subprocess.check_output(["swaymsg", "-rt", "get_tree"]))
    return list(records(tree, -1))

def launch(name, args, env):
    print("Opening", name, flush=True)
    job = subprocess.Popen(args, env=env)
    try:
        for _ in range(80):
            if windows():
                break
            time.sleep(.25)
        time.sleep(5 if name in ("light", "dark", "reopened", "upgrade") else 3)
        rows = windows()
        assert rows, name
        print("WINDOWS", name, [(row["key"],row["title"]) for row in rows], flush=True)
        subprocess.run(["grim", "/review/" + name + ".png"], check=True)
        if name in ("dark", "light", "reopened"):
            assert any(row["label"] == "mapl Browser" and row["title"] == "New Tab"
                       for row in rows), rows
            subprocess.run(["wtype", "-M", "ctrl", "-k", "l", "-m", "ctrl", "-s", "250", "https://example.org"], check=True)
            time.sleep(1)
            subprocess.run(["grim", "/review/" + name + "-address.png"], check=True)
            subprocess.run(["wtype", "-k", "Escape"], check=True)
        assert not any("crash" in row["title"].lower() for row in rows), name
    finally:
        if name in ("light", "dark", "reopened", "upgrade") and windows():
            subprocess.run(["wtype", "-M", "ctrl", "-k", "q", "-m", "ctrl"])
            time.sleep(2)
        for row in windows():
            subprocess.run(["swaymsg", f'[con_id={row["id"]}] kill'])
        try:
            job.wait(timeout=6)
        except subprocess.TimeoutExpired:
            job.terminate()
        time.sleep(.6)

with tempfile.TemporaryDirectory() as base:
    runtime=Path(base)
    os.environ.update(XDG_RUNTIME_DIR=base, WLR_BACKENDS="headless", WLR_RENDERER="pixman",
                      WLR_LIBINPUT_NO_DEVICES="1", MOZ_ENABLE_WAYLAND="1", XDG_SESSION_TYPE="wayland")
    config=runtime / "sway.conf"
    config.write_text("output * mode 1280x900\n" + "\n".join(
        line for line in Path("image/atomic/sway.conf").read_text().splitlines()
        if not line.startswith("exec ")))
    server=subprocess.Popen(["/out/mapl-sway","-c",str(config)])
    try:
        for _ in range(50):
            time.sleep(.1)
            sockets=list(runtime.glob("sway-ipc*.sock"))
            if sockets:
                break
        os.environ["SWAYSOCK"]=str(sockets[0])
        os.environ["WAYLAND_DISPLAY"]=next(p.name for p in runtime.glob("wayland-*") if p.is_socket())
        keyboard=subprocess.Popen(["wtype","-s","130000"])
        if os.getenv("MAPL_TEST_UPGRADE"):
            os.environ["XDG_DATA_HOME"] = base
            launch("upgrade", ["python3", "-c",
                "import sys; sys.path.insert(0,'image/atomic'); import software; software.browser()"], os.environ)
            sys.exit(0)
        for module in suite.MODULES:
            launch(module, *suite.command(module, False, False))
        for name, light in (("dark", False), ("light", True), ("reopened", False)):
            launch(name, ["python3", "-c",
                f"import sys; sys.path.insert(0,'image/atomic'); import software; software.browser({light})"], os.environ)
    finally:
        server.terminate()
        server.wait(timeout=10)

import sqlite3
profile = Path.home() / ".local/share/maplos/browser"
assert 'user_pref("browser.startup.couldRestoreSession.count", 2);' in (profile / "prefs.js").read_text()
print("PASS browser recorded the session restore tip as seen")
with sqlite3.connect(f"file:{profile}/places.sqlite?mode=ro", uri=True) as db:
    seeded = db.execute("""SELECT b.title FROM moz_bookmarks b
        LEFT JOIN moz_places u ON u.id=b.fk
        WHERE lower(u.url) LIKE '%fedora%' OR lower(b.title) LIKE '%fedora%'""").fetchall()
    assert not seeded, seeded
    print("PASS no Fedora bookmarks after first launch and two restarts")

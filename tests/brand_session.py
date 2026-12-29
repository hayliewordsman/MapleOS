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
        time.sleep(5 if True else 3)
        rows = windows()
        assert rows, name
        print("WINDOWS", name, [(row["key"],row["title"]) for row in rows], flush=True)
        subprocess.run(["grim", "/review/" + name + ".png"], check=True)
        return not any("crash" in row["title"].lower() for row in rows)
    finally:
        if True and windows():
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
        keyboard=subprocess.Popen(["wtype","-s","200000"])
        for module in []:
            launch(module, *suite.command(module, False, False))
        for case, page in (("control",3), ("themed",3), ("home",1), ("nocache",3)):
            env=dict(os.environ, XDG_DATA_HOME=str(runtime/case))
            profile=runtime / case / "maplos/browser"
            profile.mkdir(parents=True)
            (profile/"user.js").write_text('user_pref("browser.aboutwelcome.enabled", false);\nuser_pref("browser.shell.checkDefaultBrowser", false);\nuser_pref("browser.startup.page", 3);\n')
            if case=="nocache":
                (profile/"user.js").write_text('user_pref("browser.startup.homepage.abouthome_cache.enabled", false);\n')
            for n in range(3):
                command=["firefox", "--profile", str(profile)]
                if case!="control":
                    command=["python3","-c", "import sys;sys.path.insert(0,'image/atomic');import software;import os;"
                        "old=os.execvp;"
                        "os.execvp=lambda key,argv: (p.write_text(p.read_text().replace('page\", 3','page\", %s')),old(key,argv));"
                        "from pathlib import Path;p=Path(os.environ['XDG_DATA_HOME'])/'maplos/browser/user.js';software.browser(%s)" % (page,n!=1)]
                ok=launch(case+str(n),command,env)
                print('RESULT',case,page,n,ok,flush=True)
    finally:
        server.terminate()
        server.wait(timeout=10)

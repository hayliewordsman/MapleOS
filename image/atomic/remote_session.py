"""One unprivileged Sway desktop. No TCP listeners, including on the shared host."""
import asyncio
from contextlib import suppress
import os
from pathlib import Path
import re
import signal
import socket
import sys

from aiohttp import web, WSMsgType


def browser(runtime):
    # The private Unix listener is reached via the account's SSH tunnel.
    # Defend the forwarded local port against cross-site WebSocket requests.
    @web.middleware
    async def local(request, handler):
        if not re.fullmatch(r"(?:127[.]0[.]0[.]1|localhost):[0-9]{1,5}", request.host):
            raise web.HTTPForbidden()
        if request.headers.get("Sec-Fetch-Site") == "cross-site":
            raise web.HTTPForbidden()
        response = await handler(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    async def index(request):
        raise web.HTTPFound("/vnc.html?autoconnect=1&resize=scale")

    async def tunnel(request):
        if request.headers.get("Origin") != "http://" + request.host:
            raise web.HTTPForbidden()
        ws = web.WebSocketResponse(protocols=("binary",), compress=False, heartbeat=40)
        await ws.prepare(request)
        reader, writer = await asyncio.open_unix_connection(runtime / "vnc.sock")

        async def receive():
            async for message in ws:
                if message.type != WSMsgType.BINARY:
                    break
                writer.write(message.data)
                await writer.drain()

        async def send():
            while chunk := await reader.read(65536):
                await ws.send_bytes(chunk)

        tasks = [asyncio.create_task(fn()) for fn in (receive, send)]
        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            writer.close()
            await ws.close()
        return ws

    app = web.Application(middlewares=[local])
    app.router.add_get("/", index)
    app.router.add_get("/websockify", tunnel)
    app.router.add_static("/", "/usr/share/novnc", show_index=False)
    return web.AppRunner(app, access_log=None, shutdown_timeout=2)


def ready(address):
    if address:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            sock.connect("\0" + address[1:] if address.startswith("@") else address)
            sock.sendall(b"READY=1")


async def wait_socket(process, runtime, pattern):
    for _ in range(200):
        if process.returncode is not None:
            raise RuntimeError(f"Desktop process exited before creating {pattern}")
        for item in runtime.glob(pattern):
            if item.is_socket():
                return item
        await asyncio.sleep(.1)
    raise TimeoutError(pattern)


async def session(size, web_enabled):
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    info = runtime.stat()
    if os.getuid() == 0 or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise PermissionError("A private per-account runtime directory is required")
    os.umask(0o077)
    notification = os.environ.pop("NOTIFY_SOCKET", None)
    os.environ.update(WLR_BACKENDS="headless", WLR_HEADLESS_OUTPUTS="1",
                      WLR_LIBINPUT_NO_DEVICES="1", WLR_RENDERER="pixman",
                      QT_QUICK_BACKEND="software", MAPL_FORM_FACTOR="desktop",
                      MAPL_REMOTE_SESSION="1")
    processes = []
    runner = None
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)

    async def launch(*command):
        process = await asyncio.create_subprocess_exec(*command)
        processes.append(process)
        return process

    try:
        sway = await launch("/usr/share/mapleos/start-session")
        display = await wait_socket(sway, runtime, "wayland-*")
        ipc = await wait_socket(sway, runtime, "sway-ipc.*.sock")
        os.environ.update(WAYLAND_DISPLAY=display.name, SWAYSOCK=str(ipc))
        mode = await asyncio.create_subprocess_exec("swaymsg", "-q", "output", "HEADLESS-1", "mode", size)
        if await mode.wait():
            raise RuntimeError("Could not set remote display size")
        # Explicit CLI socket syntax across the WayVNC 0.9 / 1.0 transition.
        help_proc = await asyncio.create_subprocess_exec("wayvnc", "--help",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        help_text, _ = await help_proc.communicate()
        path = str(runtime / "vnc.sock")
        if b"--unix-socket" in help_text:
            bind = ["--unix-socket", path]
        elif b"--desktop" in help_text or b"address..." in help_text:
            bind = ["unix:" + path]
        else:
            raise RuntimeError("Unsupported WayVNC socket syntax")
        vnc = await launch("wayvnc", "-C", "/dev/null", "-f", "30", "-R", *bind)
        await wait_socket(vnc, runtime, "vnc.sock")
        if web_enabled:
            runner = browser(runtime)
            await runner.setup()
            await web.UnixSite(runner, str(runtime / "web.sock")).start()
        ready(notification)
        print("Ready", display.name, size, "web" if web_enabled else "viewer", flush=True)
        tasks = [asyncio.create_task(p.wait()) for p in processes] + [asyncio.create_task(stop.wait())]
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        if not stop.is_set() and vnc.returncode is not None:
            raise RuntimeError("WayVNC exited")
    finally:
        if runner:
            await runner.cleanup()
        for child in reversed(processes):
            if child.returncode is None:
                with suppress(ProcessLookupError):
                    child.terminate()
                try:
                    await asyncio.wait_for(child.wait(), 4)
                except TimeoutError:
                    child.kill()
                    await child.wait()


if __name__ == "__main__":
    asyncio.run(session(sys.argv[1], sys.argv[2] == "web"))

"""Isolated 7-Zip study compositor. Only for this trusted shm test client."""

import functools
import json
import mmap
import os
import select
import socket
import struct
import subprocess
import sys
import threading
from pathlib import Path

from controls import Controller
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen


@functools.lru_cache(maxsize=32)
def render(width, full, title):
    request = dict(width=width, expanded=full, document=title)
    data = subprocess.check_output(
        [sys.executable, str(Path(__file__).with_name("header.py"))],
        input=json.dumps(request).encode(),
        timeout=5,
        env=dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software"),
    )
    return data[0], QImage.fromData(data[1:], "PNG")


def pack(*u):
    return struct.pack("=" + len(u) * "I", *u)


def uint(p, i=0):
    return struct.unpack_from("=I", p, i)[0]


def msg(obj, op, p):
    return pack(obj, ((len(p) + 8) << 16) | op) + p


def send(s, data, fds):
    ancillary = [(socket.SOL_SOCKET, socket.SCM_RIGHTS, pack(*fds))] if fds else []
    n = s.sendmsg([data], ancillary)
    if n < len(data):
        s.sendall(data[n:])
    for fd in fds:
        os.close(fd)


class Pool:
    def __init__(self, fd, size):
        if not 0 < size <= 128 * 1024 * 1024:
            raise ValueError("Unsupported pool size")
        self.src = mmap.mmap(fd, size, access=mmap.ACCESS_READ)
        self.copy = os.memfd_create("maple-study")
        os.ftruncate(self.copy, size)
        self.dst = mmap.mmap(self.copy, size)

    def paint(self, buf, frame, full, title):
        _, offset, w, h, stride, fmt = buf
        if fmt not in (0, 1) or stride < 4 * w or offset + stride * h > len(self.src):
            raise ValueError("Unsupported buffer")
        n = stride * h
        self.dst[offset : offset + n] = self.src[offset : offset + n]
        if fmt != 1:
            return
        if frame:
            ww, hh = frame
            if hh > h or ww > w or ww < 320 or hh < 120 or ww > 8192:
                frame = None
        if not frame:
            a = memoryview(self.dst)[offset + 3 : offset + n : 4]
            a[:] = b"\xff" * len(a)
            return
        # Use a separate alpha surface for Sway. Keep the guest's buffer intact.
        radius, header = render(ww, full, title)
        opaque = bytearray(self.src[offset : offset + n])
        opaque[3::4] = b"\xff" * (n // 4)
        raw = QImage(opaque, ww, hh, stride, QImage.Format_ARGB32_Premultiplied)
        surf = QImage(
            memoryview(self.dst)[offset : offset + n],
            ww,
            hh,
            stride,
            QImage.Format_ARGB32_Premultiplied,
        )
        surf.fill(0)
        q = QPainter(surf)
        q.setRenderHint(QPainter.Antialiasing)
        outer = QPainterPath()
        rr = 0 if full else radius
        outer.addRoundedRect(QRectF(0, 0, ww, hh), rr, rr)
        q.setClipPath(outer)
        q.fillRect(0, 0, ww, hh, QColor("#221e1f"))
        q.drawImage(
            4,
            header.height(),
            raw,
            4,
            header.height(),
            ww - 8,
            hh - header.height() - 4,
        )
        q.setClipping(False)
        q.setPen(QPen(QColor("#413b3c"), 1))
        q.drawRoundedRect(QRectF(0.5, 0.5, ww - 1, hh - 1), rr, rr)
        q.setCompositionMode(QPainter.CompositionMode_Source)
        q.drawImage(0, 0, header)
        q.end()


def serve(app, upstream):
    sway = socket.socket(socket.AF_UNIX)
    sway.connect(upstream)
    classes = {1: "display"}
    pools = {}
    buffers = {}
    surfaces = {}
    windows = {}
    sizes = {}
    attached = {}
    apps = {}
    names = {}
    inbox = bytearray()
    fds = []
    controller = Controller()
    serverfds = []
    try:
        while True:
            for src in select.select([app, sway], [], [])[0]:
                data, anc, flags, _ = src.recvmsg(65536, socket.CMSG_SPACE(128))
                if not data:
                    return
                got = []
                for lev, typ, b in anc:
                    if typ == socket.SCM_RIGHTS:
                        got.extend(struct.unpack("=" + str(len(b) // 4) + "I", b))
                if src == sway:
                    serverfds.extend(got)
                    raw = controller.dispatch(
                        data, classes, apps, names, sizes, windows
                    )
                    if raw:
                        send(app, raw, serverfds)
                        serverfds = []
                    continue
                inbox.extend(data)
                fds.extend(got)
                while len(inbox) >= 8:
                    oid, szop = struct.unpack_from("II", inbox)
                    op = szop & 65535
                    sz = szop >> 16
                    if sz < 8 or sz % 4:
                        raise ValueError("invalid Wayland request")
                    if len(inbox) < sz:
                        break
                    p = bytes(inbox[8:sz])
                    del inbox[:sz]
                    sendfds = []
                    kind = classes.get(oid)
                    if kind == "display" and op == 1:
                        classes[uint(p)] = "registry"
                    if kind == "registry" and op == 0:
                        classes[uint(p, len(p) - 4)] = p[
                            8 : 8 + uint(p, 4) - 1
                        ].decode()
                    if kind == "wl_seat" and op == 0:
                        classes[uint(p)] = "pointer"
                    if kind == "pointer" and op == 1:
                        classes.pop(oid, None)
                    if kind == "wl_compositor" and op == 0:
                        classes[uint(p)] = "surface"
                    if kind == "wl_shm" and op == 0:
                        pool = uint(p)
                        classes[pool] = "pool"
                        fd = fds.pop(0)
                        poolobj = Pool(fd, uint(p, 4))
                        pools[pool] = poolobj
                        os.close(fd)
                        sendfds.append(poolobj.copy)
                    if kind == "pool":
                        if op == 0:
                            bid, off, w, h, stride, fmt = struct.unpack("6I", p)
                            buffers[bid] = (pools[oid], off, w, h, stride, fmt)
                            classes[bid] = "buffer"
                            if fmt == 1:
                                p = p[:-4] + pack(0)
                        if op == 2:
                            raise ValueError("Resizable shm pools not supported")
                        if op == 1:
                            pools.pop(oid, None)
                            classes.pop(oid, None)
                    if kind == "buffer" and op == 0:
                        buffers.pop(oid, None)
                        classes.pop(oid, None)
                    if kind == "xdg_wm_base" and op == 2:
                        classes[uint(p)] = "xdg_surface"
                        surfaces[uint(p)] = uint(p, 4)
                    if kind == "xdg_surface":
                        if op == 1:
                            classes[uint(p)] = "top"
                            windows[uint(p)] = surfaces[oid]
                        if op == 3:
                            sizes[surfaces[oid]] = (uint(p, 8), uint(p, 12))
                    if kind == "top" and op in (2, 3):
                        v = p[4 : 4 + uint(p) - 1].decode()
                        (names if op == 2 else apps)[windows[oid]] = v

                    if (kind == "top" or kind == "xdg_surface") and op == 0:
                        classes.pop(oid, None)
                    if kind == "surface":
                        if op == 1:
                            attached[oid] = uint(p)
                        if op == 4:
                            p = pack(0)
                        if op == 6:
                            buf = buffers.get(attached.pop(oid, None))
                            if buf:
                                decorate = apps.get(oid) == "7zfm.exe" and names.get(
                                    oid, ""
                                ).startswith("C:")
                                title = (
                                    names.get(oid, "")
                                    .replace(chr(92), "/")
                                    .rstrip("/")
                                    .split("/")[-1]
                                )
                                buf[0].paint(
                                    buf,
                                    sizes.get(oid) if decorate else None,
                                    oid in controller.expanded,
                                    title[:120],
                                )
                        if op == 0:
                            classes.pop(oid, None)
                            for store in [attached, apps, names, sizes]:
                                store.pop(oid, None)
                    send(sway, msg(oid, op, p), sendfds)
    finally:
        for f in fds + serverfds:
            os.close(f)
        app.close()
        sway.close()


def main():
    directory = Path(os.environ["XDG_RUNTIME_DIR"])
    if directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o077:
        raise SystemExit("Use a private XDG_RUNTIME_DIR")
    upstream = str(directory / os.environ["WAYLAND_DISPLAY"])
    addr = directory / "maple-7zip"
    os.umask(0o077)
    with socket.socket(socket.AF_UNIX) as server:
        server.bind(str(addr))
        try:
            server.listen()
            print("Ready for the 7-Zip test on WAYLAND_DISPLAY=maple-7zip", flush=True)
            while True:
                client, _ = server.accept()
                threading.Thread(
                    target=serve, args=(client, upstream), daemon=True
                ).start()
        finally:
            addr.unlink(missing_ok=True)


if __name__ == "__main__":
    main()

"""Exclusive to the one-app, one-output test desktop."""

import os
import struct
import subprocess


def n(p, i=0):
    return struct.unpack_from("I", p, i)[0]


def pack(*a):
    return struct.pack("=" + len(a) * "I", *a)


class Controller:
    def __init__(self):
        self.readbuf = bytearray()
        self.target = None
        self.xy = (-1, -1)
        self.pending = None
        self.expanded = set()

    def hit(self, sizes):
        x, y = self.xy
        w, h = sizes.get(self.target, (0, 0))
        if 10 <= y < 48:
            for name, right in [("zoom", 71), ("hide", 115)]:
                if abs(w - x - right) < 18:
                    return name

    def dispatch(self, data, classes, apps, names, sizes, windows):
        self.readbuf.extend(data)
        out = bytearray()
        while len(self.readbuf) >= 8:
            oid, code = struct.unpack_from("II", self.readbuf)
            length, op = code >> 16, code & 65535
            if length < 8 or length % 4:
                raise ValueError("invalid Wayland event")
            if len(self.readbuf) < length:
                break
            p = bytes(self.readbuf[8:length])
            del self.readbuf[:length]
            kind = classes.get(oid)
            if kind == "pointer":
                if op == 0:
                    self.target = n(p, 4)
                    self.xy = (n(p, 8) / 256, n(p, 12) / 256)
                elif op == 1:
                    self.target = None
                elif op == 2:
                    self.xy = (n(p, 4) / 256, n(p, 8) / 256)
                elif op == 3 and n(p, 8) == 272:
                    if n(p, 12) == 1:
                        if apps.get(self.target) == "7zfm.exe" and names.get(
                            self.target, ""
                        ).startswith("C:"):
                            self.pending = self.hit(sizes)
                            if self.pending:
                                continue
                    elif self.pending:
                        hit = self.pending
                        self.pending = None
                        if hit == self.hit(sizes):
                            cmd = (
                                "fullscreen toggle"
                                if hit == "zoom"
                                else "move scratchpad"
                            )

                            subprocess.run(
                                [
                                    "swaymsg",
                                    "-q",
                                    f'[pid={os.getpid()} app_id="^7zfm[.]exe$" con_id=__focused__] '
                                    + cmd,
                                ],
                                timeout=3,
                            )
                        continue
                elif op == 5 and self.pending:
                    continue
            if kind == "top" and op == 0:
                w, h, extra = struct.unpack_from("III", p)
                surf = windows.get(oid)
                old = sizes.get(surf)
                states = [n(p, k) for k in range(12, 12 + extra, 4)]
                if 2 in states:
                    self.expanded.add(surf)
                else:
                    self.expanded.discard(surf)
                if (
                    old
                    and w > 0
                    and h > 0
                    and old != (w, h)
                    and 2 not in states
                    and 3 not in states
                ):
                    p = pack(w, h, extra + 4, *states, 3)

            out += pack(oid, (len(p) + 8) << 16 | op) + p
        return out

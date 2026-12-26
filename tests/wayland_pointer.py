"""Virtual pointer for integration tests inside the isolated headless Sway seat."""
import os
import socket
import struct
import time

from PySide6.QtTest import QTest


class Pointer:
    def __init__(self):
        assert os.environ.get("WLR_BACKENDS") == "headless"
        assert os.environ["XDG_RUNTIME_DIR"] == os.path.join(os.environ["MAPLE_TEST_BASE"], "run")
        self.socket = socket.socket(socket.AF_UNIX)
        self.socket.settimeout(3)
        self.socket.connect(os.path.join(os.environ["XDG_RUNTIME_DIR"], os.environ["WAYLAND_DISPLAY"]))
        self.send(1, 1, 2)  # wl_display.get_registry
        self.send(1, 0, 3)  # wl_display.sync
        stream = self.socket.makefile("rb")
        while True:
            ident, header = struct.unpack("II", stream.read(8))
            data = stream.read((header >> 16) - 8)
            if ident == 3:
                raise AssertionError("Sway did not advertise the virtual pointer protocol")
            if ident != 2:
                continue
            name, size = struct.unpack("II", data[:8])
            interface = data[8:8 + size]
            if interface == b"zwlr_virtual_pointer_manager_v1\0":
                self.send(2, 0, name, size, interface, 1, 4)  # bind v1
                self.send(4, 0, 0, 5)  # default test seat
                break
        QTest.qWait(200)

    def send(self, ident, op, *args):
        data = b"".join(struct.pack("I", x) if isinstance(x, int)
                        else x + bytes(-len(x) % 4) for x in args)
        self.socket.sendall(struct.pack("II", ident, ((len(data) + 8) << 16) | op) + data)

    def event(self, op, *args):
        self.send(5, op, int(time.monotonic()*1000) % (2**32), *args)
        self.send(5, 4)
        QTest.qWait(55)

    def press(self, x, y, width=390, height=844, dx=0, dy=0, hold=0):
        self.event(1, x, y, width, height)
        self.event(2, 272, 1)
        if hold:
            QTest.qWait(hold)
        if dx or dy:
            for step in range(1, 9):
                self.event(1, x + dx*step//8, y + dy*step//8, width, height)
        self.event(2, 272, 0)
        QTest.qWait(130)

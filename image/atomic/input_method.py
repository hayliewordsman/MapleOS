"""Single-seat Wayland input-method-v2 client for the maplOS touch session.

This dedicated socket implements the wlroots input-method-unstable-v2
and virtual-keyboard-unstable-v1 requests used below. No keyboard grab.
Only the virtual keymap request sends a file descriptor.
"""
import os
from pathlib import Path
import socket
import struct
import time

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalSocket


# Keep GTK's keyboard capability available even on touch-only seats. Text
# goes via commit_string. Only these three actions need actual key events.
SPECIAL = {"esc": 1, "⌫": 14, "↵": 28}
KEYMAP = b"""xkb_keymap {
    xkb_keycodes "mapl" { minimum=8; maximum=255;
        <ESC>=9; <BKSP>=22; <RTRN>=36; };
    xkb_types "mapl" { type "ONE_LEVEL" { modifiers=None; level_name[Level1]="Any"; }; };
    xkb_compatibility "mapl" {};
    xkb_symbols "mapl" { key <ESC> { [ Escape ] };
        key <BKSP> { [ BackSpace ] }; key <RTRN> { [ Return ] }; };
};\0"""


def string(value):
    data = value.encode("utf-8") + b"\0"
    return struct.pack("I", len(data)) + data + bytes(-len(data) % 4)


class InputMethod(QObject):
    changed = Signal()
    REGISTRY, SEAT, MANAGER, METHOD = 2, 3, 4, 5
    SYNC, VIRTUAL_MANAGER, VIRTUAL = 6, 7, 8
    INTERFACES = {b"wl_seat": SEAT, b"zwp_input_method_manager_v2": MANAGER}

    def __init__(self, parent):
        super().__init__(parent)
        self.socket = QLocalSocket(self)
        self.socket.connected.connect(lambda: self.send(1, 1, struct.pack("I", self.REGISTRY)))
        self.socket.readyRead.connect(self.read)
        self.socket.disconnected.connect(self.reset)
        self.wanted = False
        self.epoch = 0
        self.reset()

    def reset(self):
        self.bound = {}
        self.buffer = bytearray()
        self.virtual_name = None
        self.virtual = False
        self.serial = 0
        self.pending = self.active = False
        self.pending_hint = self.pending_purpose = 0
        self.hint = self.purpose = 0
        self.empty = self.pending_empty = False
        self.new_field = False
        if self.epoch:
            self.epoch += 1
            self.changed.emit()

    def enable(self, wanted):
        if wanted == self.wanted:
            return
        self.wanted = wanted
        if wanted:
            display = os.getenv("WAYLAND_DISPLAY", "wayland-0")
            self.socket.connectToServer(str(Path(os.environ["XDG_RUNTIME_DIR"]) / display))
        else:
            self.socket.abort()

    def send(self, obj, opcode, data):
        self.socket.write(struct.pack("II", obj, (len(data) + 8) << 16 | opcode) + data)

    def read(self):
        self.buffer.extend(bytes(self.socket.readAll()))
        while len(self.buffer) >= 8:
            obj, header = struct.unpack_from("II", self.buffer)
            size, op = header >> 16, header & 65535
            if size < 8 or size % 4:
                self.socket.abort()
                return
            if len(self.buffer) < size:
                return
            payload = self.buffer[8:size]
            del self.buffer[:size]
            if obj == self.REGISTRY:
                self.registry(op, payload)
            elif obj == self.SYNC:
                # Round trip after get_input_method. In case of a competing
                # IME, unavailable arrives before this callback.
                if self.virtual_name is not None:
                    self.create_keyboard()
            elif obj == self.METHOD:
                self.event_data(op, payload)
            elif obj == 1 and op == 0:
                self.socket.abort()
                return

    def registry(self, op, data):
        name, = struct.unpack_from("I", data)
        if op == 1:
            if name in self.bound.values():
                self.socket.abort()
            return
        length, = struct.unpack_from("I", data, 4)
        interface = bytes(data[8:7 + length])
        if interface == b"zwp_virtual_keyboard_manager_v1":
            self.virtual_name = name
        obj = self.INTERFACES.get(interface)
        if obj and obj not in self.bound:
            self.bound[obj] = name
            if len(self.bound) == 2:
                # Object IDs must be allocated consecutively regardless of global order.
                for kind, ident in self.INTERFACES.items():
                    self.send(self.REGISTRY, 0, struct.pack("I", self.bound[ident])
                              + string(kind.decode()) + struct.pack("II", 1, ident))
                self.send(self.MANAGER, 0, struct.pack("II", self.SEAT, self.METHOD))
                self.send(1, 0, struct.pack("I", self.SYNC))

    def create_keyboard(self):
        self.send(self.REGISTRY, 0, struct.pack("I", self.virtual_name)
                  + string("zwp_virtual_keyboard_manager_v1") + struct.pack("II", 1, self.VIRTUAL_MANAGER))
        self.send(self.VIRTUAL_MANAGER, 0, struct.pack("II", self.SEAT, self.VIRTUAL))
        self.socket.flush()
        if self.socket.bytesToWrite():
            self.socket.abort()
            return
        # QLocalSocket lacks sendmsg. Send one keymap on a duplicate of its
        # descriptor after all earlier requests have left Qt's buffer.
        message = struct.pack("IIII", self.VIRTUAL, 16 << 16, 1, len(KEYMAP))
        try:
            fd = os.memfd_create("mapl-keymap")
            try:
                os.write(fd, KEYMAP)
                with socket.fromfd(self.socket.socketDescriptor(), socket.AF_UNIX, socket.SOCK_STREAM) as sock:
                    sent = sock.sendmsg([message], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, struct.pack("i", fd))])
                if sent != len(message):
                    self.socket.abort()
                    return
            finally:
                os.close(fd)
        except OSError:
            self.socket.abort()
            return
        self.virtual = True

    def special(self, key):
        if not self.virtual or key not in SPECIAL:
            return False
        now = int(time.monotonic() * 1000) & 0xffffffff
        for pressed in (1, 0):
            self.send(self.VIRTUAL, 1, struct.pack("III", now, SPECIAL[key], pressed))
        return True

    def event_data(self, op, data):
        if op in (0, 1):  # activate / deactivate
            self.pending = op == 0
            self.new_field = True
            self.pending_hint = self.pending_purpose = 0
            self.pending_empty = False
        elif op == 2:
            # Surrounding text is optional. Never decode, log or forward it.
            self.pending_empty = struct.unpack_from("I", data)[0] == 1
        elif op == 4:
            self.pending_hint, self.pending_purpose = struct.unpack("II", data)
        elif op == 5:  # done atomically publishes the pending state
            self.serial = (self.serial + 1) & 0xffffffff
            if self.new_field or (self.hint, self.purpose) != (self.pending_hint, self.pending_purpose):
                self.epoch += 1
                self.active = self.pending
                self.hint, self.purpose = self.pending_hint, self.pending_purpose
                self.empty = self.pending_empty
                self.new_field = False
                self.changed.emit()
        elif op == 6:  # unavailable, e.g. a different input method owns the seat
            self.socket.abort()

    def commit(self, epoch, text):
        if self.active and epoch == self.epoch and self.wanted:
            if self.special(text):
                return
            self.send(self.METHOD, 0, string(text))
            self.send(self.METHOD, 3, struct.pack("I", self.serial))

#!/usr/bin/python3
"""Relay Firefox-style native messaging frames to this user's running maplOS Hub."""

import json
import os
import select
import socket
import struct
import sys


def relay(stream):
    inbound = bytearray()
    outbound = bytearray()
    while True:
        for source in select.select([0, stream], [], [])[0]:
            data = os.read(0, 16384) if source == 0 else stream.recv(16384)
            if not data:
                return
            if source == 0:
                inbound.extend(data)
                while len(inbound) >= 4:
                    size = struct.unpack_from("=I", inbound)[0]
                    if not 0 < size <= 16384:
                        return
                    if len(inbound) < 4 + size:
                        break
                    packet = json.loads(inbound[4 : 4 + size])
                    del inbound[: 4 + size]
                    stream.sendall(json.dumps(packet).encode() + b"\n")
            else:
                outbound.extend(data)
                while b"\n" in outbound:
                    packet, _, outbound = outbound.partition(b"\n")
                    sys.stdout.buffer.write(struct.pack("=I", len(packet)) + packet)
                    sys.stdout.buffer.flush()
                if len(outbound) > 256 * 1024:
                    return


if __name__ == "__main__":
    try:
        with socket.socket(socket.AF_UNIX) as connection:
            connection.connect(os.path.join(os.environ["XDG_RUNTIME_DIR"], "maplos-hub.sock"))
            relay(connection)
    except (OSError, ValueError, KeyError):
        sys.exit(1)

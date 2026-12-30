"""Exercise noVNC's static resources, WebSocket boundary and a real RFB handshake."""
import asyncio
import struct
import sys
from pathlib import Path

import aiohttp


async def check(root):
    address = "http://127.0.0.1:6080"
    async with aiohttp.ClientSession(connector=aiohttp.UnixConnector(path=str(root/"web.sock"))) as c:
        for path in ("/", "/core/rfb.js", "/app/ui.js"):
            async with c.get(address + path) as response:
                assert response.status == 200 and await response.read(), path
        async with c.get(address, headers={"Host":"another.invalid"}) as bad:
            assert bad.status == 403
        async with c.get(address + "/websockify", headers={"Origin":"https://another.invalid"}) as bad:
            assert bad.status == 403
        for _ in range(2):
            async with c.ws_connect(address + "/websockify", origin=address, protocols=("binary",)) as ws:
                data = bytearray()
                async def read(n):
                    while len(data) < n:
                        data.extend(await asyncio.wait_for(ws.receive_bytes(), 5))
                    part = bytes(data[:n])
                    del data[:n]
                    return part
                assert await read(12) == b"RFB 003.008\n"
                await ws.send_bytes(b"RFB 003.008\n")
                assert 1 in await read((await read(1))[0])
                await ws.send_bytes(bytes([1]))
                assert await read(4) == bytes(4)
                await ws.send_bytes(bytes([1]))
                assert struct.unpack(">HH", await read(4)) == (1280,720)
    print("PASS noVNC assets, origin rejection, handshake, display size and reconnect")


asyncio.run(check(Path(sys.argv[1])))

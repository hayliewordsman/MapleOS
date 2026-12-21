"""Boot the actual ISO, exercise the serial shell and require a clean shutdown."""

import os
import selectors
import subprocess
import sys
import time

arch = sys.argv[1]
deadline = time.monotonic() + 120
with subprocess.Popen(["bash", "image/run.sh", arch], stdin=subprocess.PIPE,
                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as vm:
    try:
        output = bytearray()
        sent = False
        with selectors.DefaultSelector() as selector:
            selector.register(vm.stdout, selectors.EVENT_READ)
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not selector.select(remaining):
                    sys.exit("Timed out waiting for MapleOS")
                data = os.read(vm.stdout.fileno(), 8192)
                if not data:
                    break
                sys.stdout.buffer.write(data)
                sys.stdout.buffer.flush()
                output.extend(data)
                if not sent and b"maple# " in output:
                    vm.stdin.write(b"cat /etc/os-release\nexit\n")
                    vm.stdin.flush()
                    sent = True
        if (vm.wait(timeout=10) or not sent or b"ID=mapleos" not in output
                or f"MapleOS ready on {arch}".encode() not in output
                or b"Kernel panic" in output or b"FAIL " in output):
            sys.exit("MapleOS boot check failed")
    finally:
        if vm.poll() is None:
            vm.kill()

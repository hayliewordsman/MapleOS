"""Extract an ARM64 Image from the Alpine EFI zboot wrapper for QEMU direct boot."""
import gzip
from pathlib import Path
import struct
import sys

kernel = Path(sys.argv[1]).read_bytes()
if kernel[4:8] == b"zimg":
    start, size = struct.unpack_from("<II", kernel, 8)
    if kernel[24:28] != b"gzip" or start + size > len(kernel):
        raise ValueError("Unsupported EFI zboot payload")
    kernel = gzip.decompress(kernel[start:start + size])
if kernel[56:60] != b"ARM\x64":
    raise ValueError("Missing ARM64 Image magic")
Path(sys.argv[2]).write_bytes(kernel)

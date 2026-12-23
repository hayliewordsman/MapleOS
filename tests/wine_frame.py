"""Render the real header onto an XRGB buffer and check all four corners."""

import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/wine"))
from frame import Pool, render


def verify():
    width, height = 784, 546
    stride = width * 4
    size = stride * height
    fd = os.memfd_create("window-test")
    try:
        os.ftruncate(fd, size)
        pool = Pool(fd, size)
    finally:
        os.close(fd)
    os.close(pool.copy)
    args = (pool, 0, width, height, stride, 1)
    title = "Weekend.zip"
    radius, header = render(width, False, title)
    assert radius == 21 and header.height() == 59

    def alpha(x, y):
        return pool.dst[y * stride + x * 4 + 3]

    with pool.src, pool.dst:
        for expanded in (False, True, False):
            pool.paint(args, (width, height), expanded, title)
            for x in (1, width - 2):
                for y in (1, height - 2):
                    assert alpha(x, y) == (255 if expanded else 0), (x, y, expanded)
            assert alpha(radius, 5) == alpha(width // 2, height // 2) == 255
            assert pool.src[:] == bytes(size)
    print("PASS 7-Zip frame, rounded to fullscreen and back, source unchanged")


if __name__ == "__main__":
    verify()

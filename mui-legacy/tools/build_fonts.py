#!/usr/bin/env python3
"""Instantiate static Android 4.2.2 (API 17) TTF fonts from MapleOS variable fonts.

Android 4.2.2 ships FreeType 2.4 / Skia without OpenType Variable Font (fvar)
support. This script freezes DM Sans and Fraunces into static TTF instances
matching MapleOS and mUI legacy typography guidelines:
  - mapl product wordmark stem: Fraunces SemiBold (wght=600)
  - product name suffix:        DM Sans Medium (wght=500)
  - system UI body / headings:  DM Sans Regular / Medium / SemiBold / Bold
  - editorial / note titles:    Fraunces Regular / Medium / SemiBold / Bold
"""

from pathlib import Path
import shutil
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "shell" / "MapleUI" / "fonts"
OUT_DIR = REPO_ROOT / "mui-legacy" / "vendor" / "mapl" / "fonts"

INSTANCES = [
    ("DMSans.ttf", "DMSans-Regular.ttf", {"wght": 400, "opsz": 14}),
    ("DMSans.ttf", "DMSans-Medium.ttf", {"wght": 500, "opsz": 16}),
    ("DMSans.ttf", "DMSans-SemiBold.ttf", {"wght": 600, "opsz": 18}),
    ("DMSans.ttf", "DMSans-Bold.ttf", {"wght": 700, "opsz": 20}),
    ("Fraunces.ttf", "Fraunces-Regular.ttf", {"wght": 400, "opsz": 36, "SOFT": 25, "WONK": 0}),
    ("Fraunces.ttf", "Fraunces-Medium.ttf", {"wght": 500, "opsz": 36, "SOFT": 25, "WONK": 0}),
    ("Fraunces.ttf", "Fraunces-SemiBold.ttf", {"wght": 600, "opsz": 44, "SOFT": 25, "WONK": 0}),
    ("Fraunces.ttf", "Fraunces-Bold.ttf", {"wght": 700, "opsz": 44, "SOFT": 25, "WONK": 0}),
]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for src_name, dst_name, coords in INSTANCES:
        font = TTFont(SRC_DIR / src_name)
        static = instancer.instantiateVariableFont(font, coords, inplace=False)
        for tbl in ("fvar", "avar", "gvar", "STAT", "HVAR", "MVAR"):
            if tbl in static:
                del static[tbl]
        out_path = OUT_DIR / dst_name
        static.save(out_path)
        check = TTFont(out_path)
        assert "fvar" not in check, f"{dst_name} still contains fvar!"
        print(f"Generated {dst_name} ({out_path.stat().st_size // 1024} KB)")

    for lic in ("DMSans-LICENSE.txt", "Fraunces-LICENSE.txt"):
        shutil.copy2(SRC_DIR / lic, OUT_DIR / lic)
    print("Static API-17 fonts ready in", OUT_DIR)


if __name__ == "__main__":
    main()

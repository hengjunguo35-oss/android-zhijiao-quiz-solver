#!/usr/bin/env python3
"""OCR text rows + completion check circles -> which course-tree rows have a check.

Usage:
    python zj_map.py work/shot.png
    python zj_map.py work/shot.png --only-unchecked

Output example:
     y   x   mark  text
   1303 230   OK   1.1在线作业
   1423 229   --   1.1函数（上）      <- 可能被右侧 AI 助手遮挡，滚一点再截

Caveats: OCR occasionally garbles a leading icon character or a middle dot; treat
the text as a fuzzy key and re-check by eye before acting. A line with "--" can
also simply be hidden by the floating AI-assistant button.
"""
from __future__ import annotations

import argparse
import sys

import zj_ocr
from zj_checks import check_circles


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("png")
    ap.add_argument("--only-unchecked", action="store_true")
    ap.add_argument("--y-min", type=int, default=120)
    a = ap.parse_args()

    lines = zj_ocr.ocr(a.png)
    circles = check_circles(a.png)
    print(f"rows={len(lines)}  circles={len(circles)}")
    for y, x, t in lines:
        if y < a.y_min or x >= 900:
            continue
        tt = t.strip()
        if len(tt) < 2:
            continue
        near = [c for c in circles if abs(c["cy"] - (y + 25)) < 60]
        mark = "OK" if near else "--"
        if a.only_unchecked and near:
            continue
        print(f"{y:5d} {x:4d}  {mark}  {tt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

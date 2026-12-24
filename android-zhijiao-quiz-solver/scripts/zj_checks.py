#!/usr/bin/env python3
"""Find the blue/purple "completed" check circles in a 智慧职教+ course-tree screenshot.

A completed leaf in the 课件 tree shows a filled blue circle with a white check
on the far right (about RGB(91,107,243) in a 1080x1920 screenshot).  The circle
is what the page uses to say "done"; rows without it are candidates for
unfinished tasks.  NOTE: a floating AI-assistant bubble can hide the circle —
scroll a little and re-check before concluding a row is unfinished.

Usage:
    python zj_checks.py path/to/shot.png
    python zj_checks.py path/to/shot.png --json
"""
from __future__ import annotations

import argparse
import json
import sys

try:
    from PIL import Image
    import numpy as np
except Exception as e:  # pragma: no cover
    print("needs Pillow + numpy: python -m pip install -r requirements.txt", file=sys.stderr)
    raise

MIN_AREA_FRAC = 0.00015  # ~311 px on a 1080x1920 screenshot


def check_circles(png, x_min_frac: float = 0.80):
    """Return list of {'cx','cy','x1','y1','x2','y2','area'} for check circles."""
    im = Image.open(png).convert("RGB")
    a = np.asarray(im).astype(int)
    h, w = a.shape[:2]
    m = (a[:, :, 2] > 220) & (a[:, :, 0] < 140) & (a[:, :, 1] < 160)
    m[:, : int(w * x_min_frac)] = False

    visited = np.zeros((h, w), bool)
    out = []
    min_area = max(150, int(MIN_AREA_FRAC * w * h))
    for y in range(0, h, 2):
        for x in range(int(w * x_min_frac), w, 2):
            if m[y, x] and not visited[y, x]:
                stack = [(y, x)]
                visited[y, x] = 1
                xs = []
                ys = []
                while stack:
                    cy, cx = stack.pop()
                    xs.append(cx)
                    ys.append(cy)
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and m[ny, nx]:
                            visited[ny, nx] = 1
                            stack.append((ny, nx))
                if len(ys) >= min_area:
                    out.append(
                        dict(
                            cx=(min(xs) + max(xs)) // 2,
                            cy=(min(ys) + max(ys)) // 2,
                            x1=min(xs), y1=min(ys), x2=max(xs), y2=max(ys),
                            area=len(ys),
                        )
                    )
    out.sort(key=lambda c: c["cy"])
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("png")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--x-min-frac", type=float, default=0.80)
    a = ap.parse_args()
    cs = check_circles(a.png, a.x_min_frac)
    if a.json:
        print(json.dumps(cs, ensure_ascii=False))
    else:
        print(f"check circles: {len(cs)}")
        for c in cs:
            print(f"  cx={c['cx']:4d} cy={c['cy']:4d} area={c['area']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

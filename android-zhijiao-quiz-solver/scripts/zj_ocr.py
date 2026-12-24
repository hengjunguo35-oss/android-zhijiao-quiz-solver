#!/usr/bin/env python3
"""Windows OCR wrapper for screenshots (Windows.Media.Ocr via ocr.ps1).

Usage
-----
    python zj_ocr.py work/current.png
    python zj_ocr.py work/current.png --grep 学习进度

Output format: "<y>\t<x>\t<text>" (sorted by y).  OCR inserts spaces between
Chinese characters; use normalize() when comparing.

Why copy to TEMP?  Windows.Storage.StorageFile.GetFileFromPathAsync failed on
paths containing spaces/CJK; a plain temp path fixes it.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OCR_PS1 = HERE / "ocr.ps1"


def normalize(s: str) -> str:
    """Normalise OCR text for matching: strip spaces, unify dots."""
    return (
        re.sub(r"\s+", "", s)
        .replace("\u3000", "")
        .replace("．", ".")
        .replace("·", ".")
        .replace("。", ".")
    )


def ocr(png: str | Path):
    """Return sorted list of (y, x, text) from a screenshot."""
    png = Path(png)
    tmpdir = Path(tempfile.gettempdir()) / "zj_ocr"
    tmpdir.mkdir(parents=True, exist_ok=True)
    dst = tmpdir / "shot.png"
    shutil.copyfile(png, dst)

    r = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(OCR_PS1), "-Path", str(dst)],
        capture_output=True,
    )
    out = r.stdout.decode("utf-8", "replace")
    lines = []
    for ln in out.splitlines():
        parts = ln.split("\t")
        if len(parts) >= 3:
            try:
                lines.append((int(parts[0]), int(parts[1]), "\t".join(parts[2:])))
            except ValueError:
                pass
    if not lines and "LANG=" not in out:
        sys.stderr.write(out[-1000:] + "\n" + r.stderr.decode("utf-8", "replace")[-1000:] + "\n")
        sys.stderr.write("OCR failed (on Windows, needs a zh-Hans OCR language pack).\n")
    lines.sort()
    return lines


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("png")
    ap.add_argument("--grep", help="only print lines containing this substring (normalized)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    lines = ocr(a.png)
    if a.grep:
        g = normalize(a.grep)
        lines = [x for x in lines if g in normalize(x[2])]
    if a.json:
        import json
        print(json.dumps([{"y": y, "x": x, "text": t} for y, x, t in lines], ensure_ascii=False))
    else:
        for y, x, t in lines:
            print(f"{y:5d} {x:5d}  {t}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

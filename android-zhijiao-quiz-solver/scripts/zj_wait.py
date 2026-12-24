#!/usr/bin/env python3
"""Poll the on-screen exam countdown until it reaches a threshold.

智慧职教+ 期末考试 rule (observed): "该考试须作答满15分钟，才能提交试卷！"
The exam timer starts at 02:00:00.  15 minutes are up when it displays <= 01:45:00.

Usage:
    python zj_wait.py --until 01:45:00 [--interval 20] [--timeout 3600]

Prints a line per poll and "READY" when the threshold is reached (exit 0).
Exit 2 when the countdown could not be read for several consecutive polls.
"""
from __future__ import annotations

import argparse
import re
import sys
import time

import zj_ui
import zj_ocr

TIME_RE = re.compile(r"(?<!\d)(\d{1,2}):(\d{2}):(\d{2})(?!\d)")


def parse_hms(s: str) -> int:
    h, m, sec = map(int, s.split(":"))
    return h * 3600 + m * 60 + sec


def read_timer(png):
    """Return (seconds, raw_text) from a screenshot, or (None, None)."""
    ls = zj_ocr.ocr(png)
    for _, _, t in ls:
        s = zj_ocr.normalize(t).replace("：", ":")
        m = TIME_RE.search(s)
        if m:
            return (
                int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)),
                s,
            )
    return None, None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", default="01:45:00", help="threshold, HH:MM:SS")
    ap.add_argument("--interval", type=int, default=20, help="seconds between polls")
    ap.add_argument("--timeout", type=int, default=3600, help="total wait budget (s)")
    ap.add_argument("--out", default="work/wait_timer.png")
    a = ap.parse_args()

    target = parse_hms(a.until)
    start = time.time()
    misses = 0

    while time.time() - start < a.timeout:
        p = zj_ui.take_shot(a.out)
        sec, raw = read_timer(p)
        now = time.strftime("%H:%M:%S")
        if sec is None:
            misses += 1
            print(f"[{now}] timer not found ({misses})", flush=True)
            if misses >= 6:
                print("ERROR: countdown not found 6 polls in a row — look at the screen.", flush=True)
                return 2
        else:
            misses = 0
            print(f"[{now}] timer={sec//3600:02d}:{sec%3600//60:02d}:{sec%60:02d}  raw={raw}", flush=True)
            if sec <= target:
                print("READY", flush=True)
                return 0
        time.sleep(a.interval)

    print("TIMEOUT", flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

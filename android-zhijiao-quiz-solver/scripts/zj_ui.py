#!/usr/bin/env python3
"""ADB helper for 智慧职教+ (com.zhjy.study).

Environment
-----------
ZHIJIAO_SERIAL or ANDROID_SERIAL : target device serial (recommended when >1 device)
ADB_PATH                         : path to adb (default: adb on PATH)
ZHIJIAO_WORK                     : default directory for screenshots (default: ./work)

Examples
--------
    python zj_ui.py devices
    python zj_ui.py start
    python zj_ui.py shot work/current.png
    python zj_ui.py tap 540 1000
    python zj_ui.py swipe 540 1500 540 800 400
    python zj_ui.py focus
    python zj_ui.py ui
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

PKG = "com.zhjy.study"


def adb_exe() -> str:
    return os.environ.get("ADB_PATH") or shutil.which("adb") or "adb"


def serial() -> str:
    return os.environ.get("ZHIJIAO_SERIAL") or os.environ.get("ANDROID_SERIAL") or ""


def _cmd(args: list[str]) -> list[str]:
    cmd = [adb_exe()]
    s = serial()
    if s:
        cmd += ["-s", s]
    return cmd + args


def run(args: list[str], timeout: int = 60, binary: bool = False):
    """Run adb with optional -s. Returns CompletedProcess."""
    r = subprocess.run(_cmd(args), capture_output=True, timeout=timeout)
    if binary:
        return r
    r.out = r.stdout.decode("utf-8", "replace")
    r.err = r.stderr.decode("utf-8", "replace")
    return r


def shell(*args, timeout: int = 60) -> str:
    """adb shell <args...> -> stdout text."""
    r = run(["shell", *[str(a) for a in args]], timeout=timeout)
    out = getattr(r, "out", "")
    err = getattr(r, "err", "")
    if "more than one device" in (out + err):
        raise SystemExit(
            "adb: more than one device. Set ZHIJIAO_SERIAL or ANDROID_SERIAL first."
        )
    return out


def take_shot(path: str | Path = "work/shot.png", timeout: int = 60) -> Path:
    """Save a PNG screenshot locally. Uses exec-out screencap, with fallback."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    r = run(["exec-out", "screencap", "-p"], timeout=timeout, binary=True)
    data = r.stdout
    if not data.startswith(b"\x89PNG"):
        shell("screencap", "-p", "/sdcard/zj_shot.png", timeout=timeout)
        r2 = subprocess.run(
            _cmd(["exec-out", "cat", "/sdcard/zj_shot.png"]),
            capture_output=True,
            timeout=timeout,
        )
        data = r2.stdout
    if not data.startswith(b"\x89PNG"):
        raise SystemExit("screenshot failed: adb returned no PNG bytes")
    path.write_bytes(data)
    return path


def tap(x: int, y: int) -> None:
    shell("input", "tap", str(int(x)), str(int(y)))


def swipe(x1: int, y1: int, x2: int, y2: int, ms: int = 400) -> None:
    shell("input", "swipe", str(int(x1)), str(int(y1)), str(int(x2)), str(int(y2)), str(int(ms)))


def key(code: str) -> None:
    shell("input", "keyevent", str(code))


def start_app() -> None:
    shell("monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")


def stop_app() -> None:
    shell("am", "force-stop", PKG)


def focus_text() -> str:
    out = shell("dumpsys", "window")
    lines = [ln.strip() for ln in out.splitlines() if "mCurrentFocus" in ln]
    return lines[0] if lines else ""


_BOUNDS = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")


def parse_ui_xml(xml: str):
    """Return list of dicts: text, desc, cls, rid, clickable, cx, cy."""
    nodes = []
    try:
        root = ET.fromstring(xml[xml.index("<"):])
    except Exception:
        return nodes
    for n in root.iter("node"):
        a = n.attrib
        m = _BOUNDS.match(a.get("bounds", ""))
        if not m:
            continue
        x1, y1, x2, y2 = map(int, m.groups())
        nodes.append(
            dict(
                text=a.get("text", ""),
                desc=a.get("content-desc", ""),
                cls=a.get("class", "").split(".")[-1],
                rid=a.get("resource-id", ""),
                clickable=a.get("clickable") == "true",
                checked=a.get("checked") == "true",
                x1=x1, y1=y1, x2=x2, y2=y2,
                cx=(x1 + x2) // 2, cy=(y1 + y2) // 2,
            )
        )
    return nodes


def dump_ui(show: bool = True, all_nodes: bool = False):
    """uiautomator dump + parse. X5 WebView pages often return an empty tree."""
    shell("uiautomator", "dump", "/sdcard/zj_ui.xml")
    xml = shell("cat", "/sdcard/zj_ui.xml")
    nodes = parse_ui_xml(xml)
    if show:
        for i, n in enumerate(nodes):
            t = n["text"].strip().replace("\n", " ")
            d = n["desc"].strip().replace("\n", " ")
            if not all_nodes and not (t or d):
                continue
            print(
                f"{i:3d} [{n['cx']:4d},{n['cy']:4d}] {n['cls']:12s} "
                f"clk={int(n['clickable'])} "
                f"{('T=' + t[:100]) if t else ''} {('D=' + d[:80]) if d else ''}"
            )
        if not nodes or not any(n["text"].strip() for n in nodes):
            print("(empty / text-less UI tree: normal for this X5 WebView; use a screenshot)")
    return nodes


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="ADB helper for 智慧职教+ (com.zhjy.study)")
    p.add_argument("--serial", help="device serial (overrides env for this call)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("devices", help="adb devices -l")
    sub.add_parser("start", help="launch the app")
    sub.add_parser("stop", help="force-stop the app")
    sub.add_parser("focus", help="show current focused window")

    s = sub.add_parser("shot", help="save screenshot")
    s.add_argument("path", nargs="?", default="work/shot.png")

    s = sub.add_parser("tap", help="tap x y")
    s.add_argument("x", type=int)
    s.add_argument("y", type=int)

    s = sub.add_parser("swipe", help="swipe x1 y1 x2 y2 [ms]")
    s.add_argument("x1", type=int)
    s.add_argument("y1", type=int)
    s.add_argument("x2", type=int)
    s.add_argument("y2", type=int)
    s.add_argument("ms", nargs="?", type=int, default=400)

    s = sub.add_parser("key", help="keyevent (e.g. 4 = back, 3 = home)")
    s.add_argument("code")

    s = sub.add_parser("ui", help="uiautomator dump (often empty on X5 WebView)")
    s.add_argument("--all", action="store_true", help="include nodes without text")

    a = p.parse_args(argv)
    if getattr(a, "serial", None):
        os.environ["ZHIJIAO_SERIAL"] = a.serial

    if a.cmd == "devices":
        r = subprocess.run([adb_exe(), "devices", "-l"], capture_output=True)
        sys.stdout.write(r.stdout.decode("utf-8", "replace"))
    elif a.cmd == "start":
        start_app()
    elif a.cmd == "stop":
        stop_app()
    elif a.cmd == "focus":
        print(focus_text())
    elif a.cmd == "shot":
        print(take_shot(a.path))
    elif a.cmd == "tap":
        tap(a.x, a.y)
    elif a.cmd == "swipe":
        swipe(a.x1, a.y1, a.x2, a.y2, a.ms)
    elif a.cmd == "key":
        key(a.code)
    elif a.cmd == "ui":
        dump_ui(all_nodes=a.all)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

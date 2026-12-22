"""Command line entry point: usable one action at a time or through a script."""

from __future__ import annotations

import argparse
import json
import platform
import sys

from ._win32 import ScreenRect, user32
from .capture import virtual_screen
from .operator import NXOperator, render_markdown
from .window import windows


def _operator(args) -> NXOperator:
    return NXOperator(getattr(args, "window", None) or None)


def _rect(value: str) -> ScreenRect:
    x, y, width, height = (int(part) for part in value.split(","))
    return ScreenRect(x, y, width, height)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nxoperator",
        description="Operate a Windows desktop app (Siemens NX) through its UI.",
    )
    parser.add_argument("--window", "-w", help="target window title substring")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("windows", help="list visible top-level windows")
    sub.add_parser("doctor", help="report platform and desktop facts")

    shot = sub.add_parser("shot", help="capture the target window or screen")
    shot.add_argument("--out", "-o", default="shot.png")
    shot.add_argument("--full", action="store_true", help="capture the whole virtual desktop")
    shot.add_argument("--rect", type=_rect, help="screen rectangle x,y,w,h")

    click = sub.add_parser("click", help="click at screen coordinates")
    click.add_argument("x", type=int)
    click.add_argument("y", type=int)
    click.add_argument("--button", default="left", choices=["left", "right", "middle"])
    click.add_argument("--double", action="store_true")

    drag = sub.add_parser("drag", help="drag between screen points")
    for name in ("x1", "y1", "x2", "y2"):
        drag.add_argument(name, type=int)
    drag.add_argument("--button", default="left", choices=["left", "right", "middle"])

    scroll = sub.add_parser("scroll", help="wheel at the current pointer or --at x,y")
    scroll.add_argument("notches", type=int)
    scroll.add_argument("--at")

    key = sub.add_parser("key", help="press one key or chord, e.g. ctrl+s or enter")
    key.add_argument("chord")

    type_text = sub.add_parser("type", help="type Unicode text")
    type_text.add_argument("text")

    focus = sub.add_parser("focus", help="bring the target window to the foreground")
    focus.add_argument("title", nargs="?")

    search = sub.add_parser("search", help="run an NX command through Ctrl+Space search")
    search.add_argument("name")
    search.add_argument("--settle", type=float, default=0.55)
    search.add_argument("--list", action="store_true",
                        help="print the OCR-read result list instead of invoking the first command")

    ocr = sub.add_parser("ocr", help="read visible labels with RapidOCR or the Windows OCR fallback")
    ocr.add_argument("--rect", type=_rect)
    ocr.add_argument("--full", action="store_true")
    ocr.add_argument("--contains", help="only print lines containing this text")
    ocr.add_argument("--click", action="store_true", help="click the first matching line")

    render = sub.add_parser("render", help="render a recorded timeline as Markdown")
    render.add_argument("timeline")
    render.add_argument("out")
    render.add_argument("--title")

    measure = sub.add_parser("measure", help="measure a captured PNG: colour runs or a colour bounding box")
    measure.add_argument("image")
    measure.add_argument("--region", type=_rect, help="screen rectangle x,y,w,h")
    measure.add_argument("--axis", choices=["rows", "cols"], default="rows",
                         help="runs of dominant colour along y (rows) or x (cols)")
    measure.add_argument("--color", help="r,g,b: print the bounding box of this colour")
    measure.add_argument("--tolerance", type=int, default=8)

    return parser


def main(argv: list[str] | None = None) -> int:
    # A window title can contain glyphs the console code page cannot encode
    # (we hit this with a zero-width space in NX); never let printing crash
    # the command itself.
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(errors="replace")
            except (AttributeError, ValueError):
                pass
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "windows":
        for win in windows():
            print(f"0x{win.handle:X}\t{win.process}\t{win.rect.x},{win.rect.y},"
                  f"{win.rect.width}x{win.rect.height}\t{win.title}")
        return 0

    if args.command == "doctor":
        print("python  ", sys.version.split()[0], "on", platform.platform())
        desktop = virtual_screen()
        print("desktop ", desktop)
        print("cursor  ", end=" ")
        try:
            from .input import position
            print(position())
        except Exception as error:
            print("unavailable:", error)
        print("powershell", NXOperator._find_powershell())
        from . import ocr_rapid
        print("ocr     ", "rapidocr" if ocr_rapid.available() else "windows (RapidOCR not installed)")
        return 0

    if args.command == "render":
        target = render_markdown(args.timeline, args.out, title=args.title)
        print(target)
        return 0

    if args.command == "measure":
        from .measure import col_runs, find_color_box, read_png, row_runs

        image = read_png(args.image)
        region = (args.region.x, args.region.y, args.region.width, args.region.height) if args.region else None
        if args.color:
            color = tuple(int(part) for part in args.color.split(","))
            if len(color) != 3:
                raise SystemExit("--color needs r,g,b")
            box = find_color_box(image, color, tolerance=args.tolerance, region=region)
            if box is None:
                print("not found")
                return 1
            print(f"{box[0]},{box[1]}..{box[2]},{box[3]}  {box[2] - box[0] + 1}x{box[3] - box[1] + 1}")
            return 0
        runs = row_runs(image, region=region) if args.axis == "rows" else col_runs(image, region=region)
        for start, end, color in runs:
            print(f"{args.axis[0]}{start}..{end}  {end - start + 1}px  ({color[0]},{color[1]},{color[2]})")
        return 0

    op = _operator(args)

    if args.command == "shot":
        shot = op.screenshot(args.out, region=args.rect, full_screen=args.full)
        print(f"{shot.path}  {shot.width}x{shot.height}  {shot.rect}")
        return 0

    if args.command == "focus":
        if args.title:
            op.target = args.title
        win = op.focus()
        print(f"foreground: 0x{win.handle:X} {win.title!r}")
        return 0

    if args.command == "click":
        if args.double:
            op.double_click(args.x, args.y)
        else:
            op.click(args.x, args.y, button=args.button)
        print("clicked", args.x, args.y)
        return 0

    if args.command == "drag":
        op.drag(args.x1, args.y1, args.x2, args.y2, button=args.button)
        print("dragged")
        return 0

    if args.command == "scroll":
        at = tuple(int(part) for part in args.at.split(",")) if args.at else None
        op.scroll(args.notches, at=at)
        print("scrolled", args.notches)
        return 0

    if args.command == "key":
        op.chord(args.chord)
        print("pressed", args.chord)
        return 0

    if args.command == "type":
        op.type_text(args.text)
        print("typed", len(args.text), "characters")
        return 0

    if args.command == "search":
        if args.list:
            results = op.search(args.name)
            for result in results:
                print(f"{result.index}\t{result.category or '-'}\t{result.name}")
            op.chord("escape")
            return 0
        popup = op.invoke_search_command(args.name, settle=args.settle)
        print("command search popup:", popup)
        return 0

    if args.command == "ocr":
        lines = op.ocr(region=args.rect, full_screen=args.full)
        selected = [line for line in lines
                    if args.contains is None or args.contains.lower() in line.text.lower()]
        for line in selected:
            print(f"{line.x},{line.y},{line.width}x{line.height}\t{line.text}")
        if args.click:
            if not selected:
                raise SystemExit("no OCR line to click")
            op.click(*selected[0].center)
            print("clicked", selected[0].text)
        return 0

    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

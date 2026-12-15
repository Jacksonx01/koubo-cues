"""Command line interface for koubo-cues."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import (
    PRESETS,
    build_cues,
    check_cues,
    parse_captions,
    render_json,
    render_srt,
    render_vtt,
)

_RENDERERS = {"srt": render_srt, "vtt": render_vtt, "json": render_json}


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8-sig")


def _cmd_build(args: argparse.Namespace) -> int:
    preset = PRESETS[args.preset]
    cues = build_cues(
        _read(args.input),
        max_chars=args.max_chars or preset["max_chars"],
        rate=args.rate or preset["rate"],
        start_at=args.start_at,
        fit_duration=args.duration,
    )
    if not cues:
        print("error: no caption text found in input", file=sys.stderr)
        return 2
    output = _RENDERERS[args.format](cues)
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        total = cues[-1].end - cues[0].start
        print(f"wrote {len(cues)} cues ({total:.1f}s) to {args.output}",
              file=sys.stderr)
    else:
        sys.stdout.write(output)
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    preset = PRESETS[args.preset]
    cues = parse_captions(_read(args.input))
    if not cues:
        print("error: no cues parsed (expected SRT or WebVTT)", file=sys.stderr)
        return 2
    issues = check_cues(cues, max_chars=args.max_chars or preset["max_chars"],
                        max_cps=args.max_cps)
    if args.json:
        print(json.dumps(
            {"cues": len(cues),
             "issues": [vars(i) for i in issues]},
            ensure_ascii=False, indent=2))
    else:
        for issue in issues:
            print(f"cue {issue.cue_index}: {issue.severity} "
                  f"[{issue.code}] {issue.message}")
        errors = sum(1 for i in issues if i.severity == "error")
        warnings = len(issues) - errors
        print(f"{len(cues)} cues, {errors} errors, {warnings} warnings")
    if any(i.severity == "error" for i in issues):
        return 1
    if args.strict and issues:
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="koubo-cues",
        description="Turn a narration script into timed SRT/VTT captions, "
                    "and check existing captions for readability problems.")
    parser.add_argument("--version", action="version",
                        version=f"koubo-cues {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="script (.txt/.md) -> captions")
    build.add_argument("input", help="script file, or - for stdin")
    build.add_argument("-o", "--output", help="output file (default: stdout)")
    build.add_argument("-f", "--format", choices=sorted(_RENDERERS),
                       default="srt")
    build.add_argument("--preset", choices=sorted(PRESETS), default="vertical")
    build.add_argument("--max-chars", type=float,
                       help="max CJK-equivalent units per cue")
    build.add_argument("--rate", type=float,
                       help="speaking rate, units per second")
    build.add_argument("--start-at", type=float, default=0.0,
                       help="first cue start, seconds")
    build.add_argument("--duration", type=float,
                       help="scale timings to fit this total length, seconds")
    build.set_defaults(func=_cmd_build)

    check = sub.add_parser("check", help="check an .srt/.vtt file")
    check.add_argument("input", help="caption file, or - for stdin")
    check.add_argument("--preset", choices=sorted(PRESETS), default="vertical")
    check.add_argument("--max-chars", type=float,
                       help="max CJK-equivalent units per line")
    check.add_argument("--max-cps", type=float, default=9.0,
                       help="max reading speed, units per second")
    check.add_argument("--strict", action="store_true",
                       help="exit 1 on warnings too")
    check.add_argument("--json", action="store_true", help="JSON report")
    check.set_defaults(func=_cmd_check)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

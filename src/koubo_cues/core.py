"""Core logic for koubo-cues: script -> timed captions, and caption checks.

Zero dependencies, standard library only. All timing is an *estimate* based on
a speaking rate; it is meant as a first pass you then nudge in your editor,
not as forced alignment against audio.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field

__all__ = [
    "Cue",
    "Issue",
    "PRESETS",
    "build_cues",
    "check_cues",
    "display_units",
    "parse_captions",
    "render_json",
    "render_srt",
    "render_vtt",
    "split_script",
]

PRESETS = {
    # max_chars is in CJK-equivalent units (a wide character counts as 1,
    # a Latin character as 0.5). rate is spoken units per second.
    "vertical": {"max_chars": 16, "rate": 4.8},
    "horizontal": {"max_chars": 22, "rate": 5.2},
    "podcast": {"max_chars": 28, "rate": 5.0},
}

_SENTENCE_END = "。！？!?…"
_CLAUSE_END = "，,、：:；;"
_STRIP_TRAILING = "，,、：:；;。"
_PAUSE_SENTENCE = 0.35
_PAUSE_CLAUSE = 0.12
_PAUSE_PARAGRAPH = 0.60


@dataclass
class Cue:
    index: int
    start: float
    end: float
    text: str

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass
class Issue:
    cue_index: int
    severity: str  # "error" | "warning"
    code: str
    message: str


@dataclass
class _Clause:
    text: str
    pause_after: float = _PAUSE_CLAUSE


def display_units(text: str) -> float:
    """Width of *text* in CJK-equivalent units."""
    units = 0.0
    for ch in text:
        if ch == " ":
            units += 0.25
        elif unicodedata.east_asian_width(ch) in ("W", "F"):
            units += 1.0
        else:
            units += 0.5
    return units


def _clean_markdown(text: str) -> str:
    lines = []
    for line in text.splitlines():
        line = line.strip()
        line = re.sub(r"^#{1,6}\s+", "", line)          # headings
        line = re.sub(r"^>\s?", "", line)               # blockquotes
        line = re.sub(r"^[-*+]\s+", "", line)           # list markers
        line = re.sub(r"^\d+[.)]\s+", "", line)         # numbered lists
        line = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", line)  # links
        line = line.replace("**", "").replace("__", "").replace("`", "")
        lines.append(line)
    return "\n".join(lines)


def _clauses_of_paragraph(paragraph: str) -> list[_Clause]:
    clauses: list[_Clause] = []
    buf = ""
    i = 0
    while i < len(paragraph):
        ch = paragraph[i]
        buf += ch
        nxt = paragraph[i + 1] if i + 1 < len(paragraph) else ""
        is_decimal = ch == "." and buf[-2:-1].isdigit() and nxt.isdigit()
        if ch in _SENTENCE_END or (ch == "." and not is_decimal and (nxt in " \t" or not nxt)):
            if buf.strip():
                clauses.append(_Clause(buf.strip(), _PAUSE_SENTENCE))
            buf = ""
        elif ch in _CLAUSE_END:
            if buf.strip():
                clauses.append(_Clause(buf.strip(), _PAUSE_CLAUSE))
            buf = ""
        i += 1
    if buf.strip():
        clauses.append(_Clause(buf.strip(), _PAUSE_CLAUSE))
    return clauses


def _hard_split(text: str, max_chars: float) -> list[str]:
    """Split an over-long clause, preferring a space near the limit."""
    parts: list[str] = []
    rest = text
    while display_units(rest) > max_chars:
        units = 0.0
        cut = 0
        last_space = -1
        for pos, ch in enumerate(rest):
            units += display_units(ch)
            if units > max_chars:
                break
            cut = pos + 1
            if ch == " ":
                last_space = pos
        if last_space > cut * 0.5:
            cut = last_space
        piece = rest[:cut].strip()
        if piece:
            parts.append(piece)
        rest = rest[cut:].strip()
        if not rest:
            break
    if rest:
        parts.append(rest)
    return parts


def split_script(text: str, max_chars: float = 16) -> list[tuple[str, float]]:
    """Split a narration script into (cue_text, pause_after_seconds) pairs."""
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    text = _clean_markdown(text)

    def join_lines(block: str) -> str:
        # CJK scripts wrap without spaces; Latin scripts need the space back.
        out = ""
        for line in block.splitlines():
            line = line.strip()
            if not line:
                continue
            if out and out[-1].isascii() and not out[-1].isspace() \
                    and line[0].isascii() and line[0].isalnum():
                out += " "
            out += line
        return out

    paragraphs = [join_lines(p) for p in re.split(r"\n\s*\n", text)]
    cues: list[tuple[str, float]] = []

    for para in paragraphs:
        if not para.strip():
            continue
        current = ""
        current_pause = _PAUSE_CLAUSE
        for clause in _clauses_of_paragraph(para.strip()):
            pieces = _hard_split(clause.text, max_chars)
            for n, piece in enumerate(pieces):
                pause = clause.pause_after if n == len(pieces) - 1 else 0.0
                if current and display_units(current) + display_units(piece) > max_chars:
                    cues.append((current, current_pause))
                    current, current_pause = piece, pause
                else:
                    if current and current[-1].isascii() \
                            and not current[-1].isspace() \
                            and piece[:1].isascii() and piece[:1].isalnum():
                        current += " "
                    current += piece
                    current_pause = pause
                # Never pack the next sentence into the same cue: a cue that
                # contains "。…。" reads badly and times badly.
                if pause == _PAUSE_SENTENCE and current:
                    cues.append((current, current_pause))
                    current, current_pause = "", _PAUSE_CLAUSE
        if current:
            cues.append((current, _PAUSE_PARAGRAPH))

    cleaned: list[tuple[str, float]] = []
    for cue_text, pause in cues:
        cue_text = cue_text.strip().rstrip(_STRIP_TRAILING).strip()
        if cue_text:
            cleaned.append((cue_text, pause))
    return cleaned


def build_cues(
    text: str,
    max_chars: float = 16,
    rate: float = 4.8,
    start_at: float = 0.0,
    min_duration: float = 0.8,
    max_duration: float = 7.0,
    fit_duration: float | None = None,
) -> list[Cue]:
    """Build timed cues from a script.

    rate: spoken CJK-equivalent units per second (4.8 is a calm Chinese
    narration pace; fast talkers are nearer 6). fit_duration scales every
    cue and gap proportionally so the last cue ends at start_at+fit_duration.
    """
    if rate <= 0:
        raise ValueError("rate must be positive")
    pieces = split_script(text, max_chars=max_chars)
    if not pieces:
        return []

    durations = [
        min(max_duration, max(min_duration, display_units(t) / rate))
        for t, _ in pieces
    ]
    gaps = [pause for _, pause in pieces]
    gaps[-1] = 0.0

    if fit_duration is not None:
        if fit_duration <= 0:
            raise ValueError("fit_duration must be positive")
        total = sum(durations) + sum(gaps)
        scale = fit_duration / total
        durations = [d * scale for d in durations]
        gaps = [g * scale for g in gaps]

    cues: list[Cue] = []
    cursor = start_at
    for i, ((cue_text, _), dur, gap) in enumerate(zip(pieces, durations, gaps), 1):
        cues.append(Cue(index=i, start=cursor, end=cursor + dur, text=cue_text))
        cursor += dur + gap
    return cues


def _timestamp(seconds: float, sep: str) -> str:
    ms_total = int(round(seconds * 1000))
    ms = ms_total % 1000
    s = (ms_total // 1000) % 60
    m = (ms_total // 60000) % 60
    h = ms_total // 3600000
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def render_srt(cues: list[Cue]) -> str:
    blocks = [
        f"{c.index}\n{_timestamp(c.start, ',')} --> {_timestamp(c.end, ',')}\n{c.text}"
        for c in cues
    ]
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def render_vtt(cues: list[Cue]) -> str:
    blocks = [
        f"{_timestamp(c.start, '.')} --> {_timestamp(c.end, '.')}\n{c.text}"
        for c in cues
    ]
    return "WEBVTT\n\n" + "\n\n".join(blocks) + ("\n" if blocks else "")


def render_json(cues: list[Cue]) -> str:
    return json.dumps(
        [
            {"index": c.index, "start": round(c.start, 3),
             "end": round(c.end, 3), "text": c.text}
            for c in cues
        ],
        ensure_ascii=False,
        indent=2,
    ) + "\n"


_TIME_RE = re.compile(
    r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})\s*-->\s*"
    r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})"
)


def _to_seconds(h, m, s, ms) -> float:
    return int(h or 0) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000


def parse_captions(text: str) -> list[Cue]:
    """Parse SRT or WebVTT content into cues (format auto-detected)."""
    cues: list[Cue] = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip())
    for block in blocks:
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if not lines or lines[0].startswith("WEBVTT") or lines[0].startswith("NOTE"):
            continue
        time_line = next((ln for ln in lines if "-->" in ln), None)
        if time_line is None:
            continue
        match = _TIME_RE.search(time_line)
        if not match:
            continue
        g = match.groups()
        start = _to_seconds(g[0], g[1], g[2], g[3])
        end = _to_seconds(g[4], g[5], g[6], g[7])
        body = lines[lines.index(time_line) + 1:]
        cues.append(Cue(len(cues) + 1, start, end, "\n".join(body).strip()))
    return cues


def check_cues(
    cues: list[Cue],
    max_chars: float = 16,
    max_cps: float = 9.0,
    min_duration: float = 0.8,
    max_duration: float = 7.0,
    max_lines: int = 2,
) -> list[Issue]:
    """Check parsed cues for readability and timing problems."""
    issues: list[Issue] = []
    prev: Cue | None = None
    for cue in cues:
        if not cue.text:
            issues.append(Issue(cue.index, "error", "empty", "cue has no text"))
        if cue.end <= cue.start:
            issues.append(Issue(cue.index, "error", "bad-range",
                                f"end {cue.end:.2f}s is not after start {cue.start:.2f}s"))
        if prev is not None:
            if cue.start < prev.start:
                issues.append(Issue(cue.index, "error", "out-of-order",
                                    "starts before the previous cue"))
            elif cue.start < prev.end:
                issues.append(Issue(cue.index, "error", "overlap",
                                    f"overlaps previous cue by {prev.end - cue.start:.2f}s"))
        lines = cue.text.splitlines() or [""]
        if len(lines) > max_lines:
            issues.append(Issue(cue.index, "warning", "too-many-lines",
                                f"{len(lines)} lines (max {max_lines})"))
        for line in lines:
            if display_units(line) > max_chars:
                issues.append(Issue(cue.index, "warning", "line-too-long",
                                    f"line is {display_units(line):.0f} units (max {max_chars:.0f})"))
        if 0 < cue.duration < min_duration:
            issues.append(Issue(cue.index, "warning", "too-short",
                                f"on screen {cue.duration:.2f}s (min {min_duration:.2f}s)"))
        if cue.duration > max_duration:
            issues.append(Issue(cue.index, "warning", "too-long",
                                f"on screen {cue.duration:.2f}s (max {max_duration:.2f}s)"))
        if cue.duration > 0:
            cps = display_units(cue.text.replace("\n", "")) / cue.duration
            if cps > max_cps:
                issues.append(Issue(cue.index, "warning", "reading-speed",
                                    f"{cps:.1f} units/s (max {max_cps:.1f})"))
        prev = cue
    return issues

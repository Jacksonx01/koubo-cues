"""koubo-cues: narration script -> timed captions, plus a caption checker."""

from .core import (
    PRESETS,
    Cue,
    Issue,
    build_cues,
    check_cues,
    parse_captions,
    render_json,
    render_srt,
    render_vtt,
    split_script,
)

__version__ = "0.1.0"

__all__ = [
    "PRESETS",
    "Cue",
    "Issue",
    "__version__",
    "build_cues",
    "check_cues",
    "parse_captions",
    "render_json",
    "render_srt",
    "render_vtt",
    "split_script",
]

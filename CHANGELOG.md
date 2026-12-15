# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-15

### Added

- `koubo-cues build`: narration script (`.txt`/`.md`) to SRT, WebVTT, or JSON
  captions, split at clause boundaries with CJK-aware widths.
- Presets for vertical, horizontal, and podcast narration, plus `--rate`,
  `--max-chars`, `--start-at`, and `--duration` (fit to a known length).
- `koubo-cues check`: overlap, ordering, line-length, duration, and
  reading-speed checks for existing SRT/VTT files, with `--strict` and
  `--json` for CI use.
- Library API: `build_cues`, `split_script`, `render_srt`, `render_vtt`,
  `render_json`, `parse_captions`, `check_cues`.
- English and Chinese READMEs, examples, and a zero-dependency test suite.

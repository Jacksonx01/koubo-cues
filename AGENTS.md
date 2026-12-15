# AGENTS.md

Guidance for AI coding agents working in this repository.

## Project

koubo-cues: zero-dependency Python CLI + library that turns narration
scripts into timed SRT/VTT/JSON captions (CJK-aware) and checks existing
captions. Source in `src/koubo_cues/`, tests in `tests/`.

## Commands

```bash
pip install -e .
python -m unittest discover -s tests -v
python -m koubo_cues build examples/script-zh.txt -o /tmp/captions.srt
python -m koubo_cues check /tmp/captions.srt
```

## Rules

- Standard library only. Do not add dependencies.
- Python 3.9+ compatibility; no syntax newer than that.
- Timing is an estimate from speaking rate — never claim audio alignment.
- Every behavior change needs a test with a realistic narration line.
- Keep CLI flags backward compatible.
- Update `CHANGELOG.md` (Unreleased) and both READMEs when behavior changes.

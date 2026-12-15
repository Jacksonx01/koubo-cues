# Contributing

Thanks for helping make captions less painful.

## Report a bad break

The most useful bug report is a **small script** (a few lines) plus the cue
output you got and the break you expected. Real narration lines beat invented
ones — please anonymize anything unreleased.

## Develop

```bash
git clone https://github.com/Jacksonx01/koubo-cues.git
cd koubo-cues
pip install -e .
python -m unittest discover -s tests -v
```

No third-party dependencies, and please keep it that way: the standard
library is a feature. Python 3.9+ must keep working.

## Pull requests

- One change per PR, with a test that fails before and passes after.
- New splitting rules need a before/after example in the PR description.
- Keep the CLI flags backward compatible; deprecate before removing.
- Update `CHANGELOG.md` under "Unreleased".

## Scope

In scope: script splitting, timing estimation, SRT/VTT/JSON output, caption
checking. Out of scope: speech recognition, translation, video rendering —
koubo-cues composes with tools that do those instead of absorbing them.

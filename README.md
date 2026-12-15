# koubo-cues

**Turn a narration script into timed SRT/VTT captions — tuned for CJK
short-form video — and check existing captions for readability problems.**

**把口播稿变成带时间轴的 SRT/VTT 字幕，为中文竖屏短视频调过；也能检查
已有字幕的重叠、行太长、阅读速度太快等问题。**

[中文说明](README.zh-CN.md) · [English](#quick-start)

Most caption tools start from audio. Creators who record from a finished
script (口播, "koubo", in Chinese) already have the exact words; what they
need is a sensible first pass at *where each line breaks and when it shows*.
koubo-cues splits a script at natural clause boundaries, keeps cues short
enough for a vertical phone screen, estimates timing from your speaking
rate, and writes SRT, WebVTT, or JSON you can drop into CapCut/Jianying,
Premiere, Remotion, or any editor that imports subtitles.

It also checks existing `.srt`/`.vtt` files for overlaps, out-of-order cues,
lines that are too long, cues that flash by too fast, and reading speeds
viewers cannot keep up with — so it can gate a caption pipeline in CI.

- Zero dependencies. Python 3.9+, standard library only.
- Offline and deterministic: same input, same output, no API keys.
- CJK-aware widths: a Chinese character counts as 1 unit, a Latin
  character as 0.5, so mixed Chinese/English/number lines break sensibly.
- Never packs two sentences into one cue; decimal numbers (`7.98`) are
  never split.

## Quick start

```bash
pip install koubo-cues        # once published to PyPI
# or from source:
git clone https://github.com/Jacksonx01/koubo-cues.git
cd koubo-cues && pip install -e .
```

```bash
koubo-cues build examples/script-zh.txt -o captions.srt
koubo-cues check captions.srt
```

Input (`examples/script-zh.txt`):

```text
朋友们，今天我们聊一个有意思的生意。
它不卖产品，它卖的是确定性。
```

Output:

```srt
1
00:00:00,000 --> 00:00:00,800
朋友们

2
00:00:00,920 --> 00:00:03,628
今天我们聊一个有意思的生意

3
00:00:03,978 --> 00:00:06,687
它不卖产品，它卖的是确定性
```

## Usage

```bash
# Vertical short-form video (default preset: 16 units/cue, 4.8 units/s)
koubo-cues build script.txt -o captions.srt

# Horizontal video, WebVTT output
koubo-cues build script.txt --preset horizontal -f vtt -o captions.vtt

# You know the final video is 62 seconds: scale timings to fit
koubo-cues build script.txt --duration 62 -o captions.srt

# Your own pace and line length
koubo-cues build script.txt --rate 5.6 --max-chars 18 -o captions.srt

# Check captions someone (or some ASR tool) handed you
koubo-cues check captions.srt --strict
koubo-cues check captions.vtt --json
```

| Preset       | Max units/cue | Speaking rate (units/s) | For                    |
|--------------|---------------|-------------------------|------------------------|
| `vertical`   | 16            | 4.8                     | Douyin/TikTok/Reels    |
| `horizontal` | 22            | 5.2                     | Bilibili/YouTube       |
| `podcast`    | 28            | 5.0                     | Long-form narration    |

`check` exits `1` on errors (overlaps, out-of-order, empty cues), and with
`--strict` on warnings too (line too long, too fast to read, cue too
short/long), so it can run in CI or a pre-publish script.

## Library use

```python
from koubo_cues import build_cues, render_srt, check_cues, parse_captions

cues = build_cues(open("script.txt", encoding="utf-8").read(),
                  max_chars=16, rate=4.8, fit_duration=62)
open("captions.srt", "w", encoding="utf-8").write(render_srt(cues))

issues = check_cues(parse_captions(open("captions.srt").read()))
```

## How timing works (and its limits)

Timing is an **estimate**, not forced alignment: each cue's duration is its
spoken length divided by your speaking rate, plus a short pause after
clauses, sentences, and paragraphs. That lands close enough that nudging in
the editor is quick, and `--duration` rescales everything to a known final
length. If you need frame-exact sync against recorded audio, run a forced
aligner or ASR with word timestamps afterwards — koubo-cues deliberately
does not pretend to listen.

Measure your own rate once: read a script aloud, count CJK-equivalent units,
divide by seconds. Calm Chinese narration is often near 4.8 units/s; fast
talkers reach 6+.

## Roadmap

See [ROADMAP.md](ROADMAP.md). Short version: ASS export with a vertical
safe-area style, a `--align` mode that retimes cues against an existing
rough SRT from ASR, and per-speaker labels.

## Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
Bug reports with a small script that reproduces the bad break are gold.

## License

MIT — see [LICENSE](LICENSE).

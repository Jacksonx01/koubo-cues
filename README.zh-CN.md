# koubo-cues

**把口播稿变成带时间轴的 SRT/VTT 字幕，为中文竖屏短视频调过；也能检查已有字幕的可读性问题。**

**Turn a narration script into timed SRT/VTT captions — tuned for CJK
short-form video — and check existing captions for readability problems.**

[English](README.md) · [中文](#快速开始)

多数字幕工具从音频开始。但照着定稿录口播的创作者，手里已经有准确的词了，
缺的是一个靠谱的第一版：**每句在哪里断、什么时候出现**。koubo-cues 按自然
的标点分句，把每条字幕控制在竖屏手机能舒服读完的长度，按你的语速估算时间，
输出 SRT / WebVTT / JSON，可以直接导入剪映、Premiere、Remotion 等支持字幕
导入的工具。

它也能检查已有的 `.srt`/`.vtt`：时间重叠、顺序错乱、单行太长、闪得太快、
阅读速度跟不上，适合放在发布前的流水线或 CI 里把关。

- 零依赖，Python 3.9+，只用标准库
- 离线、确定性：同样输入同样输出，不要 API Key
- 中英混排感知宽度：汉字算 1 个单位，拉丁字符算 0.5
- 绝不把两句话塞进同一条字幕；`7.98` 这类小数不会被拆开

## 快速开始

```bash
pip install koubo-cues        # 发布到 PyPI 后
# 或从源码：
git clone https://github.com/Jacksonx01/koubo-cues.git
cd koubo-cues && pip install -e .
```

```bash
koubo-cues build examples/script-zh.txt -o captions.srt
koubo-cues check captions.srt
```

## 常用命令

```bash
# 竖屏短视频（默认：每条最多 16 单位，语速 4.8 单位/秒）
koubo-cues build script.txt -o captions.srt

# 横屏 + WebVTT
koubo-cues build script.txt --preset horizontal -f vtt -o captions.vtt

# 已知成片 62 秒：把时间轴整体缩放贴合
koubo-cues build script.txt --duration 62 -o captions.srt

# 按自己的语速和行长
koubo-cues build script.txt --rate 5.6 --max-chars 18 -o captions.srt

# 检查别人（或 ASR 工具）给你的字幕
koubo-cues check captions.srt --strict
```

| 预设         | 每条最大单位 | 语速（单位/秒） | 适用            |
|--------------|--------------|-----------------|-----------------|
| `vertical`   | 16           | 4.8             | 抖音/TikTok/Reels |
| `horizontal` | 22           | 5.2             | B站/YouTube     |
| `podcast`    | 28           | 5.0             | 长口播/播客     |

## 时间是怎么估的（和它的边界）

时间是**估算**，不是强制对齐：每条字幕的时长 = 朗读长度 ÷ 语速，再加上分句、
句末、段落后的短停顿。估出来的轴在剪辑软件里微调很快；`--duration` 可以把
整条轴缩放贴合已知成片长度。需要和录音逐帧对齐时，请在之后用强制对齐或带
词级时间戳的 ASR——koubo-cues 不假装自己能听音频。

测一次自己的语速：把稿子读一遍，数字数（汉字计 1、英文字符计 0.5）除以秒数。
平稳的中文口播常在 4.8 单位/秒附近，快嘴能到 6 以上。

## 路线图与贡献

见 [ROADMAP.md](ROADMAP.md) 和 [CONTRIBUTING.md](CONTRIBUTING.md)。
带一个能复现坏断句的小稿子的 bug 报告最有价值。

## 许可证

MIT，见 [LICENSE](LICENSE)。

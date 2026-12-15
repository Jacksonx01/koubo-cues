import unittest

from koubo_cues import (
    build_cues,
    check_cues,
    parse_captions,
    render_srt,
    render_vtt,
    split_script,
)
from koubo_cues.core import Cue, display_units

SCRIPT = "朋友们，今天我们聊一个有意思的生意。\n\n它不卖产品，它卖的是确定性，你敢信吗？"


class SplitTests(unittest.TestCase):
    def test_splits_on_sentence_punctuation(self):
        cues = split_script(SCRIPT, max_chars=16)
        self.assertTrue(cues)
        self.assertTrue(all(display_units(t) <= 16 for t, _ in cues))

    def test_strips_trailing_clause_punctuation(self):
        cues = split_script("第一句话，第二句话。", max_chars=16)
        self.assertFalse(any(t.endswith(("，", "。")) for t, _ in cues))

    def test_never_packs_two_sentences_into_one_cue(self):
        cues = split_script("第一句话说完了。第二句话也说完了。", max_chars=30)
        self.assertEqual(len(cues), 2)
        self.assertFalse(any("。" in t for t, _ in cues))

    def test_keeps_question_mark(self):
        cues = split_script("你敢信吗？", max_chars=16)
        self.assertTrue(cues[0][0].endswith("？"))

    def test_decimal_number_not_split(self):
        cues = split_script("价格是7.98元一升", max_chars=16)
        self.assertEqual(len(cues), 1)
        self.assertIn("7.98", cues[0][0])

    def test_long_clause_is_hard_split(self):
        cues = split_script("这" * 50, max_chars=16)
        self.assertGreaterEqual(len(cues), 4)
        self.assertTrue(all(display_units(t) <= 16 for t, _ in cues))

    def test_markdown_is_cleaned(self):
        cues = split_script("# 标题\n\n**重点**来了，[链接](https://example.com)。",
                            max_chars=30)
        joined = "".join(t for t, _ in cues)
        self.assertNotIn("#", joined)
        self.assertNotIn("**", joined)
        self.assertNotIn("example.com", joined)

    def test_english_line_wraps_keep_spaces(self):
        cues = split_script("Before you build anything,\nask one question.",
                            max_chars=30)
        self.assertIn("anything, ask", cues[0][0])

    def test_empty_input(self):
        self.assertEqual(split_script("  \n\n "), [])
        self.assertEqual(build_cues(""), [])


class BuildTests(unittest.TestCase):
    def test_cues_are_sequential_and_non_overlapping(self):
        cues = build_cues(SCRIPT)
        for prev, cur in zip(cues, cues[1:]):
            self.assertLessEqual(prev.end, cur.start)
        self.assertEqual([c.index for c in cues],
                         list(range(1, len(cues) + 1)))

    def test_fit_duration(self):
        cues = build_cues(SCRIPT, fit_duration=60)
        self.assertAlmostEqual(cues[-1].end, 60.0, places=6)

    def test_start_at_offset(self):
        cues = build_cues(SCRIPT, start_at=2.5)
        self.assertAlmostEqual(cues[0].start, 2.5)

    def test_invalid_rate_rejected(self):
        with self.assertRaises(ValueError):
            build_cues(SCRIPT, rate=0)


class RenderParseTests(unittest.TestCase):
    def test_srt_round_trip(self):
        cues = build_cues(SCRIPT)
        parsed = parse_captions(render_srt(cues))
        self.assertEqual(len(parsed), len(cues))
        self.assertEqual(parsed[0].text, cues[0].text)
        self.assertAlmostEqual(parsed[0].start, cues[0].start, places=3)

    def test_vtt_header_and_round_trip(self):
        cues = build_cues(SCRIPT)
        text = render_vtt(cues)
        self.assertTrue(text.startswith("WEBVTT"))
        self.assertEqual(len(parse_captions(text)), len(cues))


class CheckTests(unittest.TestCase):
    def test_clean_cues_pass(self):
        cues = build_cues(SCRIPT)
        errors = [i for i in check_cues(cues) if i.severity == "error"]
        self.assertEqual(errors, [])

    def test_overlap_is_error(self):
        cues = [Cue(1, 0.0, 2.0, "第一句"), Cue(2, 1.5, 3.0, "第二句")]
        codes = [i.code for i in check_cues(cues)]
        self.assertIn("overlap", codes)

    def test_reading_speed_warning(self):
        cues = [Cue(1, 0.0, 0.9, "这句话说得实在是太快了观众根本来不及看完")]
        codes = [i.code for i in check_cues(cues)]
        self.assertIn("reading-speed", codes)


if __name__ == "__main__":
    unittest.main()

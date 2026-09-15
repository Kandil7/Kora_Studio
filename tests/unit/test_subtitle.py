"""Tests for Arabic subtitle pipeline (P11).

Covers:
- SubtitleGenerator from script dialogue
- ASS export with Arabic RTL
- SRT export
- Arabic line wrapping
- Edge cases: empty dialogue, long text, mixed scripts
"""

from pathlib import Path

import pytest

from kora.engines.script import EpisodeScript
from kora.engines.subtitle import (
    SubtitleConfig,
    SubtitleGenerator,
    SubtitleTrack,
    TimedSubtitle,
)


class TestSubtitleConfig:
    def test_defaults(self):
        cfg = SubtitleConfig()
        assert cfg.font_name == "Arial"
        assert cfg.font_size == 48
        assert cfg.rtl is True
        assert cfg.max_chars_per_line == 40

    def test_custom(self):
        cfg = SubtitleConfig(font_size=36, bold=False, rtl=False)
        assert cfg.font_size == 36
        assert cfg.bold is False
        assert cfg.rtl is False


class TestTimedSubtitle:
    def test_defaults(self):
        sub = TimedSubtitle(id="s1", text="مرحبا")
        assert sub.id == "s1"
        assert sub.text == "مرحبا"
        assert sub.start_seconds == 0.0
        assert sub.end_seconds == 0.0
        assert sub.style == "default"


class TestSubtitleTrack:
    def test_total_entries(self):
        track = SubtitleTrack(
            episode_id="ep01",
            subtitles=[
                TimedSubtitle(id="s1", text="أ", start_seconds=0, end_seconds=1),
                TimedSubtitle(id="s2", text="ب", start_seconds=1, end_seconds=2),
                TimedSubtitle(id="s3", text="ج", start_seconds=2, end_seconds=3),
            ],
        )
        assert track.total_entries == 3

    def test_duration_seconds(self):
        track = SubtitleTrack(
            episode_id="ep01",
            subtitles=[
                TimedSubtitle(id="s1", text="أ", start_seconds=0, end_seconds=1),
                TimedSubtitle(id="s2", text="ب", start_seconds=1, end_seconds=5),
            ],
        )
        assert track.duration_seconds == 5.0

    def test_empty_track(self):
        track = SubtitleTrack(episode_id="ep01")
        assert track.total_entries == 0
        assert track.duration_seconds == 0.0


class TestSubtitleGenerator:
    def test_empty_script(self):
        gen = SubtitleGenerator()
        script = EpisodeScript(
            episode_id="ep01",
            scenes=[],
            hook="",
            punchline="",
            afterbeat="",
        )
        track = gen.generate_from_script(script)
        assert track.total_entries == 0

    def test_hook_only(self):
        gen = SubtitleGenerator()
        script = EpisodeScript(
            episode_id="ep01",
            scenes=[],
            hook="مرحبا بالجميع",
            punchline="",
        )
        track = gen.generate_from_script(script)
        assert track.total_entries == 1
        assert track.subtitles[0].text == "مرحبا بالجميع"

    def test_scene_dialogue(self):
        from kora.engines.script import SceneScript

        gen = SubtitleGenerator()
        script = EpisodeScript(
            episode_id="ep01",
            scenes=[
                SceneScript(id="s1", dialogue="كوري: السلام عليكم", duration_estimate=3.0),
            ],
            hook="",
            punchline="",
        )
        track = gen.generate_from_script(script)
        assert track.total_entries == 1
        assert track.subtitles[0].text == "السلام عليكم"

    def test_multiple_scenes(self):
        from kora.engines.script import SceneScript

        gen = SubtitleGenerator()
        script = EpisodeScript(
            episode_id="ep01",
            scenes=[
                SceneScript(id="s1", dialogue=" linea 1", duration_estimate=2.0),
                SceneScript(id="s2", dialogue=" linea 2", duration_estimate=2.0),
            ],
            hook="",
            punchline="",
        )
        track = gen.generate_from_script(script)
        assert track.total_entries == 2
        assert track.subtitles[0].text == "linea 1"
        assert track.subtitles[1].text == "linea 2"

    def test_arabic_punchline(self):
        gen = SubtitleGenerator()
        script = EpisodeScript(
            episode_id="ep01",
            scenes=[],
            hook="",
            punchline="هذا النكتة!",
        )
        track = gen.generate_from_script(script)
        assert track.total_entries == 1
        assert track.subtitles[0].text == "هذا النكتة!"


class TestArabicLineWrapping:
    def test_short_line_no_wrap(self):
        gen = SubtitleGenerator()
        lines = gen._split_dialogue("مرحبا بالعالم")
        assert len(lines) == 1
        assert lines[0] == "مرحبا بالعالم"

    def test_long_line_wraps(self):
        cfg = SubtitleConfig(max_chars_per_line=20)
        gen = SubtitleGenerator(config=cfg)
        long_text = "هذا نص طويل جداً يحتاج إلى تقسيم إلى عدة أسطر"
        lines = gen._split_dialogue(long_text)
        assert len(lines) > 1
        for line in lines:
            assert len(line) <= 20

    def test_multiline_dialogue(self):
        gen = SubtitleGenerator()
        dialogue = "سطر الأول\nسطر الثاني"
        lines = gen._split_dialogue(dialogue)
        assert len(lines) == 2

    def test_character_prefix_removed(self):
        gen = SubtitleGenerator()
        lines = gen._split_dialogue("كوري: مرحبا")
        assert lines[0] == "مرحبا"

    def test_empty_lines_skipped(self):
        gen = SubtitleGenerator()
        dialogue = "\n\nمرحبا\n\n"
        lines = gen._split_dialogue(dialogue)
        assert len(lines) == 1


class TestASSExport:
    def test_ass_header(self):
        gen = SubtitleGenerator()
        track = SubtitleTrack(
            episode_id="ep01",
            subtitles=[TimedSubtitle(id="s1", text="مرحبا", start_seconds=0, end_seconds=2)],
        )
        ass = gen.to_ass(track)
        assert "[Script Info]" in ass
        assert "ScriptType: v4.00+" in ass
        assert "[V4+ Styles]" in ass
        assert "[Events]" in ass

    def test_ass_rtl_override(self):
        gen = SubtitleGenerator()
        track = SubtitleTrack(
            episode_id="ep01",
            subtitles=[
                TimedSubtitle(id="s1", text="مرحبا بالعالم", start_seconds=0, end_seconds=2)
            ],
        )
        ass = gen.to_ass(track)
        assert "{\\rtl}" in ass

    def test_ass_timing_format(self):
        gen = SubtitleGenerator()
        track = SubtitleTrack(
            episode_id="ep01",
            subtitles=[TimedSubtitle(id="s1", text="test", start_seconds=65.5, end_seconds=67.0)],
        )
        ass = gen.to_ass(track)
        # ASS format: H:MM:SS.CC
        assert "0:01:05.50" in ass
        assert "0:01:07.00" in ass

    def test_ass_save_file(self, tmp_path):
        gen = SubtitleGenerator()
        track = SubtitleTrack(
            episode_id="ep01",
            subtitles=[TimedSubtitle(id="s1", text="مرحبا", start_seconds=0, end_seconds=1)],
        )
        out = tmp_path / "subs.ass"
        result = gen.save_ass(track, out)
        assert result.exists()
        content = result.read_text(encoding="utf-8-sig")
        assert "[Events]" in content


class TestSRTExport:
    def test_srt_format(self):
        gen = SubtitleGenerator()
        track = SubtitleTrack(
            episode_id="ep01",
            subtitles=[
                TimedSubtitle(id="s1", text="مرحبا", start_seconds=0, end_seconds=2),
                TimedSubtitle(id="s2", text="عالم", start_seconds=2, end_seconds=4),
            ],
        )
        srt = gen.generate_srt(track)
        assert "00:00:00,000 --> 00:00:02,000" in srt
        assert "مرحبا" in srt
        assert "00:00:02,000 --> 00:00:04,000" in srt

    def test_srt_save_file(self, tmp_path):
        gen = SubtitleGenerator()
        track = SubtitleTrack(
            episode_id="ep01",
            subtitles=[TimedSubtitle(id="s1", text="test", start_seconds=0, end_seconds=1)],
        )
        out = tmp_path / "subs.srt"
        result = gen.save_srt(track, out)
        assert result.exists()
        content = result.read_text(encoding="utf-8")
        assert "00:00:00,000" in content


class TestArabicEdgeCases:
    def test_mixed_arabic_english(self):
        from kora.engines.script import SceneScript

        gen = SubtitleGenerator()
        script = EpisodeScript(
            episode_id="ep01",
            scenes=[SceneScript(id="s1", dialogue="مرحبا world", duration_estimate=2.0)],
            hook="",
            punchline="",
        )
        track = gen.generate_from_script(script)
        assert track.total_entries == 1
        assert "مرحبا" in track.subtitles[0].text
        assert "world" in track.subtitles[0].text

    def test_emoji_in_dialogue(self):
        from kora.engines.script import SceneScript

        gen = SubtitleGenerator()
        script = EpisodeScript(
            episode_id="ep01",
            scenes=[SceneScript(id="s1", dialogue="مرحبا 😊", duration_estimate=2.0)],
            hook="",
            punchline="",
        )
        track = gen.generate_from_script(script)
        assert track.total_entries == 1

    def test_numbers_in_dialogue(self):
        from kora.engines.script import SceneScript

        gen = SubtitleGenerator()
        script = EpisodeScript(
            episode_id="ep01",
            scenes=[SceneScript(id="s1", dialogue=" الحلقة ١٥", duration_estimate=2.0)],
            hook="",
            punchline="",
        )
        track = gen.generate_from_script(script)
        assert track.total_entries == 1

    def test_diacritics_preserved(self):
        from kora.engines.script import SceneScript

        gen = SubtitleGenerator()
        script = EpisodeScript(
            episode_id="ep01",
            scenes=[SceneScript(id="s1", dialogue="بِسْمِ اللَّهِ الرَّحْمَنِ الرَّحِيمِ", duration_estimate=3.0)],
            hook="",
            punchline="",
        )
        track = gen.generate_from_script(script)
        assert "بِسْمِ" in track.subtitles[0].text

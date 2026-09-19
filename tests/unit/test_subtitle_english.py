"""Tests for subtitle_english engine."""

from pathlib import Path

from kora.engines.subtitle_english import (
    EnglishSubtitleConfig,
    EnglishSubtitleEngine,
    EnglishSubtitleTrack,
    TranslatedSubtitle,
)


class TestEnglishSubtitleConfig:
    def test_default_config(self):
        config = EnglishSubtitleConfig()
        assert config.font_name == "Arial"
        assert config.font_size == 48
        assert config.bold is True
        assert config.rtl is False

    def test_custom_config(self):
        config = EnglishSubtitleConfig(font_size=36, bold=False, max_chars_per_line=40)
        assert config.font_size == 36
        assert config.bold is False
        assert config.max_chars_per_line == 40


class TestTranslatedSubtitle:
    def test_subtitle_model(self):
        sub = TranslatedSubtitle(
            id="en_001",
            arabic_text="مرحبا",
            english_text="Hello",
            start_seconds=0.0,
            end_seconds=2.5,
        )
        assert sub.id == "en_001"
        assert sub.english_text == "Hello"
        assert sub.confidence == 1.0


class TestEnglishSubtitleTrack:
    def test_empty_track(self):
        track = EnglishSubtitleTrack(episode_id="ep_01")
        assert track.total_duration == 0.0
        assert track.average_confidence == 0.0

    def test_track_duration(self):
        track = EnglishSubtitleTrack(
            episode_id="ep_01",
            subtitles=[
                TranslatedSubtitle(
                    id="1", arabic_text="", english_text="A", start_seconds=0, end_seconds=5
                ),
                TranslatedSubtitle(
                    id="2", arabic_text="", english_text="B", start_seconds=3, end_seconds=10
                ),
            ],
        )
        assert track.total_duration == 10.0

    def test_track_average_confidence(self):
        track = EnglishSubtitleTrack(
            episode_id="ep_01",
            subtitles=[
                TranslatedSubtitle(id="1", arabic_text="", english_text="A", confidence=0.8),
                TranslatedSubtitle(id="2", arabic_text="", english_text="B", confidence=1.0),
            ],
        )
        assert abs(track.average_confidence - 0.9) < 0.01


class TestEnglishSubtitleEngine:
    def setup_method(self):
        self.engine = EnglishSubtitleEngine()

    def test_translate_known_term(self):
        result = self.engine.translate_subtitle("_penalty", 0.0, 2.0, "1")
        assert "penalty" in result.english_text.lower()

    def test_translate_arabic_returns_marker(self):
        result = self.engine.translate_subtitle("مرحبا بكم في الملعب", 0.0, 2.0, "1")
        assert result.english_text.startswith("[AR]")

    def test_translate_mixed_text(self):
        result = self.engine.translate_subtitle("the goal was amazing", 0.0, 2.0, "1")
        assert "goal" in result.english_text.lower()

    def test_translate_track(self):
        arabic_subs = [
            {"id": "ar_1", "text": "penalty", "start_seconds": 0.0, "end_seconds": 2.0},
            {"id": "ar_2", "text": "corner", "start_seconds": 2.0, "end_seconds": 4.0},
        ]
        track = self.engine.translate_track("ep_01", arabic_subs)
        assert track.episode_id == "ep_01"
        assert len(track.subtitles) == 2
        assert "penalty" in track.subtitles[0].english_text.lower()

    def test_export_srt(self, tmp_path):
        track = EnglishSubtitleTrack(
            episode_id="ep_01",
            subtitles=[
                TranslatedSubtitle(
                    id="1", arabic_text="", english_text="Hello", start_seconds=0.0, end_seconds=2.5
                ),
                TranslatedSubtitle(
                    id="2", arabic_text="", english_text="Goal!", start_seconds=3.0, end_seconds=5.0
                ),
            ],
        )
        out = tmp_path / "test.srt"
        result = self.engine.export_srt(track, out)
        assert result.exists()
        content = out.read_text(encoding="utf-8")
        assert "Hello" in content
        assert "00:00:00,000 --> 00:00:02,500" in content

    def test_export_ass(self, tmp_path):
        track = EnglishSubtitleTrack(
            episode_id="ep_01",
            subtitles=[
                TranslatedSubtitle(
                    id="1", arabic_text="", english_text="Test", start_seconds=0.0, end_seconds=2.0
                ),
            ],
        )
        out = tmp_path / "test.ass"
        result = self.engine.export_ass(track, out)
        assert result.exists()
        content = out.read_text(encoding="utf-8")
        assert "[Script Info]" in content
        assert "Test" in content

    def test_wrap_text_short(self):
        assert self.engine.wrap_text("Hello", 50) == "Hello"

    def test_wrap_text_long(self):
        text = "This is a very long subtitle line that should be wrapped at word boundaries"
        result = self.engine.wrap_text(text, 40)
        assert "\n" in result
        for line in result.split("\n"):
            assert len(line) <= 40

    def test_srt_time_format(self):
        assert self.engine._format_srt_time(0.0) == "00:00:00,000"
        assert self.engine._format_srt_time(3661.5) == "01:01:01,500"

    def test_ass_time_format(self):
        assert self.engine._format_ass_time(0.0) == "0:00:00.00"
        assert self.engine._format_ass_time(3661.5) == "1:01:01.50"

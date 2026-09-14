"""Tests for TTS engine module.

Reference: docs/09-runtime-flows.md
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from kora.engines.tts import (
    BaseSTTEngine,
    BaseTTSEngine,
    PlaceholderSTTEngine,
    PlaceholderTTSEngine,
    STTResult,
    TTSConfig,
    TTSProvider,
    TTSResult,
    TTSSegment,
)


class TestTTSConfig:
    """TTSConfig model."""

    def test_defaults(self) -> None:
        cfg = TTSConfig()
        assert cfg.provider == TTSProvider.EDGE_TTS
        assert cfg.language == "ar"
        assert cfg.speed == 1.0

    def test_custom(self) -> None:
        cfg = TTSConfig(provider=TTSProvider.ELEVENLABS, speaker="custom_voice")
        assert cfg.provider == TTSProvider.ELEVENLABS


class TestTTSSegment:
    """TTSSegment model."""

    def test_minimal(self) -> None:
        seg = TTSSegment(id="s1", text="مرحبا")
        assert seg.text == "مرحبا"
        assert seg.audio_path is None


class TestTTSResult:
    """TTSResult model."""

    def test_empty(self) -> None:
        result = TTSResult(episode_id="ep01")
        assert result.total_duration == 0.0
        assert result.segments == []


class TestPlaceholderTTSEngine:
    """PlaceholderTTSEngine."""

    def test_synthesize(self) -> None:
        with TemporaryDirectory() as tmpdir:
            engine = PlaceholderTTSEngine()
            cfg = TTSConfig()
            path = engine.synthesize("test", cfg, Path(tmpdir) / "out.wav")
            assert path.exists()

    def test_synthesize_batch(self) -> None:
        with TemporaryDirectory() as tmpdir:
            engine = PlaceholderTTSEngine()
            cfg = TTSConfig()
            segments = [
                TTSSegment(id="s1", text="Line 1", duration_estimate=1.0),
                TTSSegment(id="s2", text="Line 2", duration_estimate=2.0),
            ]
            result = engine.synthesize_batch(segments, cfg, Path(tmpdir))
            assert len(result.segments) == 2
            assert result.total_duration == 3.0

    def test_get_speakers(self) -> None:
        engine = PlaceholderTTSEngine()
        assert "placeholder" in engine.get_available_speakers()


class TestPlaceholderSTTEngine:
    """PlaceholderSTTEngine."""

    def test_transcribe(self) -> None:
        engine = PlaceholderSTTEngine()
        result = engine.transcribe(Path("dummy.wav"))
        assert result.text == "[placeholder transcription]"

    def test_transcribe_with_timestamps(self) -> None:
        engine = PlaceholderSTTEngine()
        result = engine.transcribe_with_timestamps(Path("dummy.wav"))
        assert len(result.segments) == 1


class TestSTTResult:
    """STTResult model."""

    def test_defaults(self) -> None:
        r = STTResult()
        assert r.text == ""
        assert r.language == "ar"


class TestBaseEngines:
    """ABC contracts."""

    def test_cannot_instantiate_tts(self) -> None:
        try:
            BaseTTSEngine()  # type: ignore[abstract]
            assert False, "Should have raised TypeError"
        except TypeError:
            pass

    def test_cannot_instantiate_stt(self) -> None:
        try:
            BaseSTTEngine()  # type: ignore[abstract]
            assert False, "Should have raised TypeError"
        except TypeError:
            pass


class TestEdgeTTSEngine:
    """EdgeTTSEngine — wired to edge-tts package."""

    def test_get_speakers(self) -> None:
        from kora.engines.tts import EdgeTTSEngine

        engine = EdgeTTSEngine()
        speakers = engine.get_available_speakers()
        assert "ar-EG-ShakirNeural" in speakers
        assert "ar-EG-SalmaNeural" in speakers

    def test_synthesize(self) -> None:
        from kora.engines.tts import EdgeTTSEngine

        with TemporaryDirectory() as tmpdir:
            engine = EdgeTTSEngine()
            cfg = TTSConfig(speaker="ar-EG-ShakirNeural")
            path = engine.synthesize("مرحبا بيك", cfg, Path(tmpdir) / "test.mp3")
            assert path.exists()
            assert path.stat().st_size > 0

    def test_synthesize_batch(self) -> None:
        from kora.engines.tts import EdgeTTSEngine

        with TemporaryDirectory() as tmpdir:
            engine = EdgeTTSEngine()
            cfg = TTSConfig(speaker="ar-EG-ShakirNeural")
            segments = [
                TTSSegment(id="s1", text="مرحبا", duration_estimate=1.0),
                TTSSegment(id="s2", text="إزيك", duration_estimate=1.0),
            ]
            result = engine.synthesize_batch(segments, cfg, Path(tmpdir))
            assert len(result.segments) == 2
            assert all(s.audio_path is not None for s in result.segments)

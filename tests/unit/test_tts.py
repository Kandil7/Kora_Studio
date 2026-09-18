"""Tests for TTS engine module.

Reference: docs/09-runtime-flows.md
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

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


class TestEdgeTTSCache:
    """EdgeTTSEngine caching behavior."""

    def test_hash_text(self) -> None:
        from kora.engines.tts import EdgeTTSEngine

        h1 = EdgeTTSEngine._hash_text("hello", "voice1")
        h2 = EdgeTTSEngine._hash_text("hello", "voice1")
        h3 = EdgeTTSEngine._hash_text("hello", "voice2")
        assert h1 == h2
        assert h1 != h3

    def test_get_cached_no_cache_dir(self) -> None:
        from kora.engines.tts import EdgeTTSEngine

        engine = EdgeTTSEngine(cache_dir=None)
        assert engine._get_cached("text", "voice") is None

    def test_get_cached_miss(self) -> None:
        from kora.engines.tts import EdgeTTSEngine

        with TemporaryDirectory() as tmpdir:
            engine = EdgeTTSEngine(cache_dir=Path(tmpdir))
            assert engine._get_cached("nonexistent text", "voice") is None

    def test_put_cache_no_cache_dir(self, tmp_path) -> None:
        from kora.engines.tts import EdgeTTSEngine

        engine = EdgeTTSEngine(cache_dir=None)
        source = tmp_path / "audio.mp3"
        source.write_bytes(b"audio data")
        result = engine._put_cache("text", "voice", source)
        assert result == source

    def test_put_cache_creates_file(self, tmp_path) -> None:
        from kora.engines.tts import EdgeTTSEngine

        cache_dir = tmp_path / "cache"
        engine = EdgeTTSEngine(cache_dir=cache_dir)
        source = tmp_path / "audio.mp3"
        source.write_bytes(b"audio data")
        result = engine._put_cache("text", "voice", source)
        assert result.exists()
        assert result.read_bytes() == b"audio data"

    def test_synthesize_cache_hit(self, tmp_path) -> None:
        from kora.engines.tts import EdgeTTSEngine

        cache_dir = tmp_path / "cache"
        cache_dir.mkdir()
        # Pre-populate cache
        engine = EdgeTTSEngine(cache_dir=cache_dir)
        source = tmp_path / "original.mp3"
        source.write_bytes(b"cached audio")
        engine._put_cache("مرحبا", "ar-EG-ShakirNeural", source)

        # Synthesize should hit cache
        output = tmp_path / "output.mp3"
        result = engine.synthesize("مرحبا", TTSConfig(speaker="ar-EG-ShakirNeural"), output)
        assert result.exists()

    def test_synthesize_batch_with_cache(self, tmp_path) -> None:
        from kora.engines.tts import EdgeTTSEngine

        cache_dir = tmp_path / "cache"
        cache_dir.mkdir()
        engine = EdgeTTSEngine(cache_dir=cache_dir)

        # Pre-populate cache for first segment
        source = tmp_path / "audio.mp3"
        source.write_bytes(b"cached audio")
        engine._put_cache("مرحبا", "ar-EG-ShakirNeural", source)

        cfg = TTSConfig(speaker="ar-EG-ShakirNeural")
        segments = [
            TTSSegment(id="s1", text="مرحبا", duration_estimate=1.0),
        ]
        # This will use cache for the segment
        result = engine.synthesize_batch(segments, cfg, tmp_path / "output")
        assert len(result.segments) == 1

    def test_synthesize_batch_with_progress_callback(self, tmp_path) -> None:
        from kora.engines.tts import EdgeTTSEngine

        engine = EdgeTTSEngine()
        cfg = TTSConfig(speaker="ar-EG-ShakirNeural")
        segments = [
            TTSSegment(id="s1", text="مرحبا", duration_estimate=1.0),
        ]
        progress_calls = []
        engine.synthesize_batch(
            segments,
            cfg,
            tmp_path / "output",
            progress_callback=lambda c, t: progress_calls.append((c, t)),
        )
        assert len(progress_calls) == 1
        assert progress_calls[0] == (1, 1)

    def test_synthesize_retry_on_failure(self, tmp_path) -> None:
        """Verify synthesize retries on transient failure then succeeds."""
        from unittest.mock import patch

        from kora.engines.tts import EdgeTTSEngine

        engine = EdgeTTSEngine()
        cfg = TTSConfig(speaker="ar-EG-ShakirNeural")
        call_count = 0

        async def failing_then_saving(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RuntimeError(
                    "No audio was received. Please verify that your parameters are correct."
                )
            # Write a small valid MP3 header on success
            path = args[0] if args else kwargs.get("path", "")
            if path:
                Path(path).write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 100)

        with patch("edge_tts.Communicate.save", side_effect=failing_then_saving):
            path = engine.synthesize("مرحبا بيك", cfg, tmp_path / "test.mp3")
            assert path.exists()
            assert call_count == 3

    def test_synthesize_batch_retry_on_failure(self, tmp_path) -> None:
        """Verify synthesize_batch retries on transient failure then succeeds."""
        from unittest.mock import patch

        from kora.engines.tts import EdgeTTSEngine

        engine = EdgeTTSEngine()
        cfg = TTSConfig(speaker="ar-EG-ShakirNeural")
        segments = [
            TTSSegment(id="s1", text="مرحبا", duration_estimate=1.0),
        ]

        call_count = 0

        async def failing_then_saving(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise RuntimeError(
                    "No audio was received. Please verify that your parameters are correct."
                )
            path = args[0] if args else kwargs.get("path", "")
            if path:
                Path(path).write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 100)

        with patch("edge_tts.Communicate.save", side_effect=failing_then_saving):
            result = engine.synthesize_batch(segments, cfg, tmp_path / "output")
            assert len(result.segments) == 1
            assert call_count == 2

    def test_placeholder_progress_callback(self, tmp_path) -> None:
        engine = PlaceholderTTSEngine()
        cfg = TTSConfig()
        segments = [
            TTSSegment(id="s1", text="Line 1", duration_estimate=1.0),
            TTSSegment(id="s2", text="Line 2", duration_estimate=2.0),
        ]
        progress_calls = []
        engine.synthesize_batch(
            segments,
            cfg,
            tmp_path / "output",
            progress_callback=lambda c, t: progress_calls.append((c, t)),
        )
        assert progress_calls == [(1, 2), (2, 2)]

    def test_audio_format_enum(self) -> None:
        from kora.engines.tts import AudioFormat

        assert AudioFormat.WAV == "wav"
        assert AudioFormat.MP3 == "mp3"
        assert AudioFormat.OGG == "ogg"


class TestQwenCleoSTTEngine:
    """QwenCleoSTTEngine — Egyptian Arabic ASR."""

    def test_init_defaults(self) -> None:
        from kora.engines.tts import QwenCleoSTTEngine

        engine = QwenCleoSTTEngine()
        assert engine._model_id == "mohammedaly22/QwenCleo-ASR"
        assert engine._device == "cuda:0"
        assert engine._dtype == "bfloat16"
        assert engine._max_new_tokens == 256
        assert engine._asr is None

    def test_init_custom(self) -> None:
        from kora.engines.tts import QwenCleoSTTEngine

        engine = QwenCleoSTTEngine(
            model_id="custom/model",
            device="cpu",
            dtype="float32",
            max_new_tokens=512,
        )
        assert engine._model_id == "custom/model"
        assert engine._device == "cpu"
        assert engine._dtype == "float32"
        assert engine._max_new_tokens == 512

    def test_transcribe_calls_model(self, tmp_path) -> None:
        from unittest.mock import MagicMock, patch

        from kora.engines.tts import QwenCleoSTTEngine

        engine = QwenCleoSTTEngine()

        # Mock the QwenCleoASR class at the import source
        mock_asr_cls = MagicMock()
        mock_asr = MagicMock()
        mock_result = MagicMock()
        mock_result.text = "مرحبا بيك"
        mock_result.language = "Arabic"
        mock_asr.transcribe.return_value = mock_result
        mock_asr_cls.return_value = mock_asr

        with patch.dict("sys.modules", {"qwencleo_asr": MagicMock(QwenCleoASR=mock_asr_cls)}):
            # Create a dummy audio file
            audio = tmp_path / "test.wav"
            audio.write_bytes(b"RIFF" + b"\x00" * 100)

            result = engine.transcribe(audio)

            assert result.text == "مرحبا بيك"
            assert result.language == "Arabic"
            mock_asr.transcribe.assert_called_once_with(
                audio=str(audio),
                language="Arabic",
                normalize=True,
            )

    def test_transcribe_language_mapping(self, tmp_path) -> None:
        from unittest.mock import MagicMock, patch

        from kora.engines.tts import QwenCleoSTTEngine

        engine = QwenCleoSTTEngine()

        mock_asr_cls = MagicMock()
        mock_asr = MagicMock()
        mock_result = MagicMock()
        mock_result.text = "hello world"
        mock_result.language = "English"
        mock_asr.transcribe.return_value = mock_result
        mock_asr_cls.return_value = mock_asr

        with patch.dict("sys.modules", {"qwencleo_asr": MagicMock(QwenCleoASR=mock_asr_cls)}):
            audio = tmp_path / "test.wav"
            audio.write_bytes(b"RIFF" + b"\x00" * 100)

            # "en" should map to "English"
            result = engine.transcribe(audio, language="en")
            assert result.language == "English"

            # "msa" should map to "Arabic"
            mock_result.language = "Arabic"
            result = engine.transcribe(audio, language="msa")
            call_args = mock_asr.transcribe.call_args
            assert call_args.kwargs["language"] == "Arabic"

    def test_transcribe_import_error(self, tmp_path) -> None:
        import sys
        from unittest.mock import patch

        from kora.engines.tts import QwenCleoSTTEngine

        engine = QwenCleoSTTEngine()

        # Temporarily remove qwencleo_asr from modules
        saved = sys.modules.pop("qwencleo_asr", None)
        sys.modules["qwencleo_asr"] = None  # type: ignore[assignment]

        try:
            audio = tmp_path / "test.wav"
            audio.write_bytes(b"RIFF" + b"\x00" * 100)

            with pytest.raises(ImportError, match="qwencleo-asr is required"):
                engine.transcribe(audio)
        finally:
            if saved is not None:
                sys.modules["qwencleo_asr"] = saved
            else:
                sys.modules.pop("qwencleo_asr", None)

    def test_transcribe_with_timestamps(self, tmp_path) -> None:
        from unittest.mock import MagicMock, patch

        from kora.engines.tts import QwenCleoSTTEngine

        engine = QwenCleoSTTEngine()

        mock_asr_cls = MagicMock()
        mock_asr = MagicMock()

        # Mock the underlying model for timestamps
        mock_model = MagicMock()
        mock_ts = MagicMock()
        mock_word1 = MagicMock()
        mock_word1.start = 0.0
        mock_word1.end = 0.5
        mock_word1.word = "مرحبا"
        mock_word2 = MagicMock()
        mock_word2.start = 0.5
        mock_word2.end = 1.0
        mock_word2.word = "بيك"
        mock_ts.words = [mock_word1, mock_word2]
        mock_ts.__bool__ = lambda self: True

        mock_transcription = MagicMock()
        mock_transcription.text = "مرحبا بيك"
        mock_transcription.language = "Arabic"
        mock_transcription.time_stamps = mock_ts

        mock_model.transcribe.return_value = [mock_transcription]
        mock_asr._ensure_model.return_value = mock_model
        mock_asr_cls.return_value = mock_asr

        with patch.dict("sys.modules", {"qwencleo_asr": MagicMock(QwenCleoASR=mock_asr_cls)}):
            audio = tmp_path / "test.wav"
            audio.write_bytes(b"RIFF" + b"\x00" * 100)

            result = engine.transcribe_with_timestamps(audio)

            assert result.text == "مرحبا بيك"
            assert len(result.segments) == 2
            assert result.segments[0]["text"] == "مرحبا"
            assert result.segments[0]["start"] == 0.0
            assert result.segments[0]["end"] == 0.5
            assert result.segments[1]["text"] == "بيك"
            assert result.duration == 1.0

    def test_transcribe_with_timestamps_fallback(self, tmp_path) -> None:
        from unittest.mock import MagicMock, patch

        from kora.engines.tts import QwenCleoSTTEngine

        engine = QwenCleoSTTEngine()

        mock_asr_cls = MagicMock()
        mock_asr = MagicMock()

        # Mock _ensure_model to raise on timestamps
        mock_model = MagicMock()
        mock_model.transcribe.side_effect = RuntimeError("Timestamps not supported")
        mock_asr._ensure_model.return_value = mock_model

        # Mock basic transcribe fallback
        mock_result = MagicMock()
        mock_result.text = "مرحبا بيك"
        mock_result.language = "Arabic"
        mock_asr.transcribe.return_value = mock_result
        mock_asr_cls.return_value = mock_asr

        with patch.dict("sys.modules", {"qwencleo_asr": MagicMock(QwenCleoASR=mock_asr_cls)}):
            audio = tmp_path / "test.wav"
            audio.write_bytes(b"RIFF" + b"\x00" * 100)

            result = engine.transcribe_with_timestamps(audio)

            # Should fall back to basic transcription
            assert result.text == "مرحبا بيك"

    def test_transcribe_returns_stt_result(self, tmp_path) -> None:
        from unittest.mock import MagicMock, patch

        from kora.engines.tts import QwenCleoSTTEngine, STTResult

        engine = QwenCleoSTTEngine()

        mock_asr_cls = MagicMock()
        mock_asr = MagicMock()
        mock_result = MagicMock()
        mock_result.text = "test"
        mock_result.language = "Arabic"
        mock_asr.transcribe.return_value = mock_result
        mock_asr_cls.return_value = mock_asr

        with patch.dict("sys.modules", {"qwencleo_asr": MagicMock(QwenCleoASR=mock_asr_cls)}):
            audio = tmp_path / "test.wav"
            audio.write_bytes(b"RIFF" + b"\x00" * 100)

            result = engine.transcribe(audio)
            assert isinstance(result, STTResult)

    def test_lazy_model_loading(self) -> None:
        from kora.engines.tts import QwenCleoSTTEngine

        engine = QwenCleoSTTEngine()
        # Model should not be loaded yet
        assert engine._asr is None

    def test_model_loaded_once(self, tmp_path) -> None:
        from unittest.mock import MagicMock, patch

        from kora.engines.tts import QwenCleoSTTEngine

        engine = QwenCleoSTTEngine()

        mock_asr_cls = MagicMock()
        mock_asr = MagicMock()
        mock_result = MagicMock()
        mock_result.text = "test"
        mock_result.language = "Arabic"
        mock_asr.transcribe.return_value = mock_result
        mock_asr_cls.return_value = mock_asr

        with patch.dict("sys.modules", {"qwencleo_asr": MagicMock(QwenCleoASR=mock_asr_cls)}):
            audio = tmp_path / "test.wav"
            audio.write_bytes(b"RIFF" + b"\x00" * 100)

            # Call transcribe twice
            engine.transcribe(audio)
            engine.transcribe(audio)

            # QwenCleoASR should only be instantiated once
            mock_asr_cls.assert_called_once()

    def test_implements_base_stt(self) -> None:
        from kora.engines.tts import BaseSTTEngine, QwenCleoSTTEngine

        engine = QwenCleoSTTEngine()
        assert isinstance(engine, BaseSTTEngine)

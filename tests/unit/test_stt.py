"""Tests for CohereX STT engine."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from kora.engines.stt import CohereXConfig, CohereXSTTEngine
from kora.engines.tts import STTResult


class TestCohereXConfig:
    """Tests for CohereXConfig."""

    def test_default_config(self):
        config = CohereXConfig()
        assert config.model_name == "CohereLabs/cohere-transcribe-arabic-07-2026"
        assert config.device == "cuda:0"
        assert config.compute_type == "bfloat16"
        assert config.language == "ar"
        assert config.batch_size == 8
        assert config.chunk_size == 30
        assert config.vad_method == "pyannote"
        assert config.max_new_tokens == 256
        assert config.punctuation is True

    def test_custom_config(self):
        config = CohereXConfig(
            model_name="custom-model",
            device="cpu",
            compute_type="float32",
            language="en",
            batch_size=4,
        )
        assert config.model_name == "custom-model"
        assert config.device == "cpu"
        assert config.compute_type == "float32"
        assert config.language == "en"
        assert config.batch_size == 4


class TestCohereXSTTEngine:
    """Tests for CohereXSTTEngine."""

    def test_init_default(self):
        engine = CohereXSTTEngine()
        assert engine._config is not None
        assert engine._pipeline is None

    def test_init_with_config(self):
        config = CohereXConfig(device="cpu")
        engine = CohereXSTTEngine(config)
        assert engine._config.device == "cpu"

    def test_ensure_model_loads_lazily(self):
        """Test that model is loaded lazily on first use."""
        mock_cx = MagicMock()
        mock_pipeline = MagicMock()
        mock_cx.load_model.return_value = mock_pipeline

        engine = CohereXSTTEngine()
        assert engine._pipeline is None

        with patch("kora.engines.stt.coherex", mock_cx):
            pipeline = engine._ensure_model()
            assert pipeline is mock_pipeline
            mock_cx.load_model.assert_called_once()

    def test_ensure_model_reuses_cached(self):
        """Test that model is not reloaded on subsequent calls."""
        mock_cx = MagicMock()
        mock_pipeline = MagicMock()
        mock_cx.load_model.return_value = mock_pipeline

        engine = CohereXSTTEngine()
        with patch("kora.engines.stt.coherex", mock_cx):
            engine._ensure_model()
            engine._ensure_model()
            assert mock_cx.load_model.call_count == 1

    def test_ensure_model_raises_on_import_error(self):
        """Test that ImportError is raised when coherex is not installed."""
        import kora.engines.stt as stt_mod

        engine = CohereXSTTEngine()
        # Save and clear both the module-level ref and sys.modules entry
        saved = stt_mod.coherex
        stt_mod.coherex = None
        try:
            with patch.dict("sys.modules", {"coherex": None}):
                with pytest.raises(ImportError, match="coherex is required"):
                    engine._ensure_model()
        finally:
            stt_mod.coherex = saved

    def test_transcribe(self):
        """Test basic transcription."""
        mock_cx = MagicMock()
        mock_pipeline = MagicMock()
        mock_pipeline.transcribe.return_value = {
            "segments": [
                {"text": "مرحبا", "start": 0.0, "end": 1.5},
                {"text": "بالعالم", "start": 1.5, "end": 3.0},
            ],
            "language": "ar",
        }
        mock_cx.load_model.return_value = mock_pipeline

        engine = CohereXSTTEngine()
        with patch("kora.engines.stt.coherex", mock_cx):
            result = engine.transcribe(Path("test.wav"), language="ar")

        assert isinstance(result, STTResult)
        assert result.text == "مرحبا بالعالم"
        assert result.language == "ar"
        assert result.duration == 3.0

    def test_transcribe_empty_result(self):
        """Test transcription with empty result."""
        mock_cx = MagicMock()
        mock_pipeline = MagicMock()
        mock_pipeline.transcribe.return_value = {
            "segments": [],
            "language": "ar",
        }
        mock_cx.load_model.return_value = mock_pipeline

        engine = CohereXSTTEngine()
        with patch("kora.engines.stt.coherex", mock_cx):
            result = engine.transcribe(Path("test.wav"))

        assert result.text == ""
        assert result.duration == 0.0

    def test_transcribe_with_timestamps(self):
        """Test transcription with timestamps."""
        mock_cx = MagicMock()
        mock_pipeline = MagicMock()
        mock_pipeline.transcribe.return_value = {
            "segments": [
                {"text": "مرحبا بالعالم", "start": 0.0, "end": 3.0},
            ],
            "language": "ar",
        }
        mock_cx.load_model.return_value = mock_pipeline
        mock_cx.load_audio.return_value = MagicMock()
        mock_cx.align.return_value = {
            "segments": [
                {
                    "text": "مرحبا بالعالم",
                    "start": 0.0,
                    "end": 3.0,
                    "words": [
                        {"word": "مرحبا", "start": 0.0, "end": 1.5},
                        {"word": "بالعالم", "start": 1.5, "end": 3.0},
                    ],
                }
            ],
            "word_segments": [],
        }

        mock_alignment = MagicMock()
        mock_alignment.DEFAULT_ALIGN_MODELS_HF = {"ar": "test-align-model"}
        mock_alignment.load_align_model.return_value = (MagicMock(), {})

        engine = CohereXSTTEngine()
        with (
            patch("kora.engines.stt.coherex", mock_cx),
            patch.dict("sys.modules", {"coherex.alignment": mock_alignment}),
        ):
            result = engine.transcribe_with_timestamps(Path("test.wav"))

        assert isinstance(result, STTResult)
        assert result.text == "مرحبا بالعالم"
        assert len(result.segments) > 0

    def test_transcribe_with_timestamps_alignment_fails(self):
        """Test that transcription falls back when alignment fails."""
        mock_cx = MagicMock()
        mock_pipeline = MagicMock()
        mock_pipeline.transcribe.return_value = {
            "segments": [
                {"text": "مرحبا", "start": 0.0, "end": 1.5},
            ],
            "language": "ar",
        }
        mock_cx.load_model.return_value = mock_pipeline
        mock_cx.load_audio.side_effect = Exception("Alignment failed")

        engine = CohereXSTTEngine()
        with patch("kora.engines.stt.coherex", mock_cx):
            result = engine.transcribe_with_timestamps(Path("test.wav"))

        # Should fall back to VAD segments
        assert result.text == "مرحبا"
        assert len(result.segments) == 1

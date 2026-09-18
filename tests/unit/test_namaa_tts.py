"""Tests for NamaaTTSEngine — Egyptian dialect TTS via NAMAA/Chatterbox.

Reference: docs/09-runtime-flows.md, NAMAA-Egyptian-TTS HuggingFace model.

The chatterbox library is mocked in these tests so the suite runs without
the heavy TTS model installed. Real inference is exercised by the live
integration test suite.
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

import pytest

from kora.engines.tts import (
    EdgeTTSEngine,
    NamaaTTSEngine,
    PlaceholderTTSEngine,
    TTSConfig,
    TTSProvider,
    TTSSegment,
)


def _fake_wav():
    """MagicMock returned by `model.generate()` — saved via mocked _save_audio."""
    return MagicMock(name="fake_wav_tensor")


def _stub_save(path: Path, content: bytes = b"FAKE") -> Path:
    """Stand-in for NamaaTTSEngine._save_audio that writes real bytes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


class TestNamaaEngineInit:
    """Engine construction and provider wiring."""

    def test_creates_provider(self) -> None:
        with patch("kora.providers.namaa.NamaaTTSProvider"):
            engine = NamaaTTSEngine(cache_dir=Path("/tmp/cache"))
            assert engine._provider is not None

    def test_provider_unavailable_raises(self) -> None:
        with patch(
            "kora.providers.namaa.NamaaTTSProvider",
            side_effect=RuntimeError("chatterbox-tts not installed"),
        ):
            with pytest.raises(RuntimeError):
                NamaaTTSEngine(cache_dir=Path("/tmp/cache"))


class TestNamaaEngineCache:
    """LRU-style cache keyed on (text, voice_reference)."""

    def test_cache_hit_skips_inference(self) -> None:
        with TemporaryDirectory() as tmpdir:
            cache_dir = Path(tmpdir) / "cache"
            voice_dir = Path(tmpdir) / "voices"
            voice_dir.mkdir()
            ref = voice_dir / "kareem.wav"
            ref.write_bytes(b"\x00\x00")

            with patch("kora.providers.namaa.NamaaTTSProvider") as mock_provider_cls:
                cfg = TTSConfig(voice_reference=str(ref))
                engine = NamaaTTSEngine(cache_dir=cache_dir)
                cached_audio = cache_dir / f"{engine._hash_text('hi', str(ref))}.wav"
                cached_audio.parent.mkdir(parents=True, exist_ok=True)
                cached_audio.write_bytes(b"FAKEAUDIO")

                out = engine.synthesize("hi", cfg, Path(tmpdir) / "out.wav")
                assert out.exists()
                assert out.read_bytes() == b"FAKEAUDIO"
                # Provider should never have been instantiated for inference
                # (the engine creates a provider stub in __init__, but it must
                # never call .get_engine())
                mock_provider_cls.assert_called_once()
                mock_provider_cls.return_value.get_engine.assert_not_called()

    def test_cache_key_includes_voice_ref(self) -> None:
        with patch("kora.providers.namaa.NamaaTTSProvider"):
            engine = NamaaTTSEngine(cache_dir=Path("/tmp/cache"))
            h1 = engine._hash_text("hello", "voice_a")
            h2 = engine._hash_text("hello", "voice_b")
            assert h1 != h2


class TestNamaaEngineSynthesis:
    """Synthesis path with mocked chatterbox provider."""

    def test_synthesize_uses_audio_prompt_path(self) -> None:
        with TemporaryDirectory() as tmpdir:
            voice_ref = Path(tmpdir) / "ref.wav"
            voice_ref.write_bytes(b"\x00\x00")

            with patch("kora.providers.namaa.NamaaTTSProvider") as mock_provider_cls:
                mock_provider = MagicMock()
                mock_engine = MagicMock()
                mock_engine.sr = 24000
                mock_engine.generate.return_value = _fake_wav()
                mock_provider.get_engine.return_value = mock_engine
                mock_provider_cls.return_value = mock_provider

                with patch.object(
                    NamaaTTSEngine,
                    "_save_audio",
                    side_effect=lambda wav, sr, path: _stub_save(path, b"FAKE_WAV"),
                ) as mock_save:
                    engine = NamaaTTSEngine(cache_dir=Path(tmpdir) / "cache")
                    cfg = TTSConfig(voice_reference=str(voice_ref))

                    out_path = Path(tmpdir) / "out.wav"
                    result = engine.synthesize("كلام تجريبي", cfg, out_path)

                    assert mock_engine.generate.called
                    call_kwargs = mock_engine.generate.call_args.kwargs
                    assert call_kwargs.get("audio_prompt_path") == str(voice_ref)
                    assert call_kwargs.get("language_id") == "ar"
                    assert result == out_path
                    assert mock_save.called
                    assert result.read_bytes() == b"FAKE_WAV"

    def test_synthesize_without_ref(self) -> None:
        with TemporaryDirectory() as tmpdir:
            with patch("kora.providers.namaa.NamaaTTSProvider") as mock_provider_cls:
                mock_provider = MagicMock()
                mock_engine = MagicMock()
                mock_engine.sr = 24000
                mock_engine.generate.return_value = _fake_wav()
                mock_provider.get_engine.return_value = mock_engine
                mock_provider_cls.return_value = mock_provider

                with patch.object(
                    NamaaTTSEngine,
                    "_save_audio",
                    side_effect=lambda wav, sr, path: _stub_save(path, b"FAKE"),
                ):
                    engine = NamaaTTSEngine(cache_dir=Path(tmpdir) / "cache")
                    cfg = TTSConfig()  # no voice_reference

                    out_path = Path(tmpdir) / "out.wav"
                    engine.synthesize("بدون مرجع", cfg, out_path)

                    call_kwargs = mock_engine.generate.call_args.kwargs
                    assert "audio_prompt_path" not in call_kwargs
                    assert call_kwargs.get("language_id") == "ar"


class TestNamaaEngineBatch:
    """Batch synthesis with per-segment voice_reference routing."""

    def test_batch_per_segment_voice_refs(self) -> None:
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir) / "voices"
            voice_dir.mkdir()
            ref_a = voice_dir / "kareem.wav"
            ref_a.write_bytes(b"\x00\x00")
            ref_b = voice_dir / "tarek.wav"
            ref_b.write_bytes(b"\x00\x00")

            with patch("kora.providers.namaa.NamaaTTSProvider") as mock_provider_cls:
                mock_provider = MagicMock()
                mock_engine = MagicMock()
                mock_engine.sr = 24000
                mock_engine.generate.return_value = _fake_wav()
                mock_provider.get_engine.return_value = mock_engine
                mock_provider_cls.return_value = mock_provider

                with patch.object(
                    NamaaTTSEngine,
                    "_save_audio",
                    side_effect=lambda wav, sr, path: _stub_save(path, b"FAKE"),
                ):
                    engine = NamaaTTSEngine(cache_dir=Path(tmpdir) / "cache")
                    cfg = TTSConfig(provider=TTSProvider.NAMAA)

                    segments = [
                        TTSSegment(id="s1", text="سطر واحد", voice_reference=str(ref_a)),
                        TTSSegment(id="s2", text="سطر اتنين", voice_reference=str(ref_b)),
                        TTSSegment(id="s3", text="من غير مرجع", voice_reference=None),
                    ]

                    result = engine.synthesize_batch(segments, cfg, Path(tmpdir) / "out")

                    assert len(result.segments) == 3
                    calls = mock_engine.generate.call_args_list
                    assert len(calls) == 3
                    refs_used = [c.kwargs.get("audio_prompt_path") for c in calls]
                    assert str(ref_a) in refs_used
                    assert str(ref_b) in refs_used
                    assert None in refs_used  # s3 had no ref

    def test_batch_calls_progress_callback(self) -> None:
        with TemporaryDirectory() as tmpdir:
            with patch("kora.providers.namaa.NamaaTTSProvider") as mock_provider_cls:
                mock_provider = MagicMock()
                mock_engine = MagicMock()
                mock_engine.sr = 24000
                mock_engine.generate.return_value = _fake_wav()
                mock_provider.get_engine.return_value = mock_engine
                mock_provider_cls.return_value = mock_provider

                with patch.object(
                    NamaaTTSEngine,
                    "_save_audio",
                    side_effect=lambda wav, sr, path: _stub_save(path, b"FAKE"),
                ):
                    engine = NamaaTTSEngine(cache_dir=Path(tmpdir) / "cache")
                    cfg = TTSConfig()
                    segments = [
                        TTSSegment(id="s1", text="one"),
                        TTSSegment(id="s2", text="two"),
                    ]

                    progress_calls: list[tuple[int, int]] = []
                    engine.synthesize_batch(
                        segments,
                        cfg,
                        Path(tmpdir) / "out",
                        progress_callback=lambda done, total: progress_calls.append((done, total)),
                    )

                    assert progress_calls == [(1, 2), (2, 2)]


class TestNamaaEngineSpeakers:
    """Available-speaker query returns local voice refs."""

    def test_get_available_speakers(self) -> None:
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir) / "voices"
            voice_dir.mkdir()
            (voice_dir / "kareem.wav").write_bytes(b"\x00\x00")
            (voice_dir / "tarek.mp3").write_bytes(b"\x00\x00")

            with patch("kora.providers.namaa.NamaaTTSProvider"):
                with patch.object(NamaaTTSEngine, "DEFAULT_REF_DIR", voice_dir):
                    engine = NamaaTTSEngine(cache_dir=Path(tmpdir) / "cache")
                    speakers = engine.get_available_speakers()
                    assert sorted(speakers) == ["kareem", "tarek"]


class TestTTSEngineFactory:
    """Factory: route provider → engine, with safe fallback."""

    def test_namaa_factory(self) -> None:
        with patch("kora.providers.namaa.NamaaTTSProvider"):
            from kora.engines.tts import TTSEngineFactory

            engine = TTSEngineFactory.create(TTSProvider.NAMAA)
            assert isinstance(engine, NamaaTTSEngine)

    def test_edge_factory(self) -> None:
        from kora.engines.tts import TTSEngineFactory

        engine = TTSEngineFactory.create(TTSProvider.EDGE_TTS)
        assert isinstance(engine, EdgeTTSEngine)

    def test_factory_fallback_when_provider_fails(self) -> None:
        with patch(
            "kora.providers.namaa.NamaaTTSProvider",
            side_effect=RuntimeError("chatterbox not installed"),
        ):
            from kora.engines.tts import TTSEngineFactory

            engine = TTSEngineFactory.create(TTSProvider.NAMAA)
            # Falls back to placeholder so callers don't crash
            assert isinstance(engine, PlaceholderTTSEngine)

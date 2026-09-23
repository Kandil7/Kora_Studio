"""TTS engine — text-to-speech generation and transcription.

Reference: docs/09-runtime-flows.md, docs/08-domain-model.md
"""

from __future__ import annotations

import hashlib
import logging
from abc import ABC, abstractmethod
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class TTSProvider(StrEnum):
    """Supported TTS providers."""

    ELEVENLABS = "elevenlabs"
    EDGE_TTS = "edge-tts"
    NAMAA = "namaa"
    CUSTOM = "custom"


class AudioFormat(StrEnum):
    """Audio output formats."""

    WAV = "wav"
    MP3 = "mp3"
    OGG = "ogg"


class TTSConfig(BaseModel):
    """Configuration for TTS generation."""

    provider: TTSProvider = TTSProvider.EDGE_TTS
    speaker: str = ""
    language: str = "ar"
    speed: float = 1.0
    pitch: float = 1.0
    output_format: AudioFormat = AudioFormat.WAV
    # Per-provider extras
    voice_reference: str | None = None  # NAMAA voice cloning reference WAV
    model_cache_dir: str | None = None  # NAMAA HF cache override


class TTSSegment(BaseModel):
    """A single TTS segment (one line of dialogue)."""

    id: str
    text: str
    speaker: str = ""
    duration_estimate: float = 0.0
    audio_path: str | None = None
    # Per-segment voice reference (overrides TTSConfig.voice_reference)
    voice_reference: str | None = None


class TTSResult(BaseModel):
    """Result of TTS generation for an episode script."""

    episode_id: str
    segments: list[TTSSegment] = Field(default_factory=list)
    total_duration: float = 0.0
    output_dir: str = ""
    provider: TTSProvider = TTSProvider.EDGE_TTS


class STTResult(BaseModel):
    """Result of speech-to-text transcription."""

    text: str = ""
    segments: list[dict] = Field(default_factory=list)
    language: str = "ar"
    duration: float = 0.0
    confidence: float = 0.0


class BaseTTSEngine(ABC):
    """Abstract base for TTS generation backends."""

    @abstractmethod
    def synthesize(self, text: str, config: TTSConfig, output_path: Path) -> Path:
        """Synthesize text to audio file. Returns path to generated audio."""

    @abstractmethod
    def synthesize_batch(
        self,
        segments: list[TTSSegment],
        config: TTSConfig,
        output_dir: Path,
        progress_callback: callable | None = None,
    ) -> TTSResult:
        """Synthesize multiple segments. Returns complete result with durations.

        Args:
            progress_callback: Called as progress_callback(completed, total) after each segment.
        """

    @abstractmethod
    def get_available_speakers(self) -> list[str]:
        """List available speaker/voice IDs for this provider."""


class BaseSTTEngine(ABC):
    """Abstract base for speech-to-text (Whisper) backends."""

    @abstractmethod
    def transcribe(self, audio_path: Path, language: str = "ar") -> STTResult:
        """Transcribe audio file to text."""

    @abstractmethod
    def transcribe_with_timestamps(self, audio_path: Path, language: str = "ar") -> STTResult:
        """Transcribe with word-level timestamps."""


class EdgeTTSEngine(BaseTTSEngine):
    """Edge TTS engine — free, no API key required.

    Uses Microsoft Azure Neural TTS via edge-tts package.
    Egyptian Arabic voices: ar-EG-SalmaNeural, ar-EG-ShakirNeural.

    Supports LRU caching: repeated text with the same voice reuses cached audio.
    """

    def __init__(self, cache_dir: Path | None = None, max_cache_size: int = 256) -> None:
        self._cache_dir = cache_dir
        self._max_cache_size = max_cache_size

    @staticmethod
    def _hash_text(text: str, voice: str) -> str:
        """Create a stable cache key from text + voice."""
        h = hashlib.sha256(f"{voice}::{text}".encode()).hexdigest()[:16]
        return h

    def _get_cached(self, text: str, voice: str) -> Path | None:
        """Return cached audio path if it exists, else None."""
        if not self._cache_dir:
            return None
        key = self._hash_text(text, voice)
        cached = self._cache_dir / f"{key}.mp3"
        return cached if cached.exists() else None

    def _put_cache(self, text: str, voice: str, audio_path: Path) -> Path:
        """Copy audio to cache and return cached path."""
        if not self._cache_dir:
            return audio_path
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        key = self._hash_text(text, voice)
        cached = self._cache_dir / f"{key}.mp3"
        if not cached.exists():
            cached.write_bytes(audio_path.read_bytes())
        return cached

    def synthesize(self, text: str, config: TTSConfig, output_path: Path) -> Path:
        import asyncio

        import edge_tts

        from kora.core.retry import RetryPolicy, with_retry

        output_path.parent.mkdir(parents=True, exist_ok=True)
        voice = config.speaker or "ar-EG-ShakirNeural"

        # Check cache
        cached = self._get_cached(text, voice)
        if cached:
            if output_path != cached:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(cached.read_bytes())
            return output_path

        async def _generate() -> None:
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(str(output_path))

        policy = RetryPolicy(max_retries=3, base_delay=2.0, max_delay=15.0)
        result = with_retry(lambda: asyncio.run(_generate()), policy=policy)
        if not result.success:
            raise RuntimeError(
                f"TTS synthesis failed after {result.attempts} attempts: {result.last_error}"
            )

        # Store in cache
        self._put_cache(text, voice, output_path)
        return output_path

    def synthesize_batch(
        self,
        segments: list[TTSSegment],
        config: TTSConfig,
        output_dir: Path,
        progress_callback: callable | None = None,
    ) -> TTSResult:
        import asyncio

        import edge_tts

        from kora.core.retry import RetryPolicy, with_retry

        output_dir.mkdir(parents=True, exist_ok=True)
        voice = config.speaker or "ar-EG-ShakirNeural"
        results: list[TTSSegment] = []
        cache_hits = 0

        async def _generate_segment(text: str, path: Path) -> None:
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(str(path))

        policy = RetryPolicy(max_retries=3, base_delay=2.0, max_delay=15.0)

        for i, seg in enumerate(segments):
            path = output_dir / f"{seg.id}.mp3"

            # Check cache
            cached = self._get_cached(seg.text, voice)
            if cached:
                cache_hits += 1
                if path != cached:
                    path.write_bytes(cached.read_bytes())
                results.append(TTSSegment(id=seg.id, text=seg.text, audio_path=str(path)))
            else:
                result = with_retry(
                    lambda p=path, t=seg.text: asyncio.run(_generate_segment(t, p)),
                    policy=policy,
                )
                if not result.success:
                    raise RuntimeError(
                        f"TTS synthesis failed for segment {seg.id} after "
                        f"{result.attempts} attempts: {result.last_error}"
                    )
                self._put_cache(seg.text, voice, path)
                results.append(TTSSegment(id=seg.id, text=seg.text, audio_path=str(path)))

            if progress_callback is not None:
                progress_callback(i + 1, len(segments))

        return TTSResult(
            episode_id="batch",
            segments=results,
            total_duration=sum(s.duration_estimate for s in segments),
            output_dir=str(output_dir),
            provider=config.provider,
        )

    def get_available_speakers(self) -> list[str]:
        return ["ar-EG-ShakirNeural", "ar-EG-SalmaNeural"]


class NamaaTTSEngine(BaseTTSEngine):
    """NAMAA-Egyptian-TTS engine — Egyptian dialect Chatterbox Multilingual TTS.

    Uses voice cloning via 10-30 sec reference audio (audio_prompt_path) when
    TTSConfig.voice_reference is set. Falls back to base model when no ref.

    Voice reference resolution order:
      1. Per-segment TTSSegment.voice_reference (set by assembler from Kory bible)
      2. TTSConfig.voice_reference (global override)

    Falls back to base Egyptian model when no reference is provided (degraded
    quality but still Egyptian dialect via t3_mtl23ls_v2 weights).

    Cache key includes voice_reference path so different characters don't
    collide.
    """

    DEFAULT_REF_DIR = Path("projects/.kora/voices")
    VALID_EXTS = (".wav", ".mp3", ".ogg", ".flac")

    def __init__(
        self,
        cache_dir: Path | None = None,
        max_cache_size: int = 256,
        device: str = "cuda",
    ) -> None:
        from kora.providers.namaa import NamaaTTSProvider

        self._provider = NamaaTTSProvider(
            cache_dir=cache_dir or Path("D:/AI/models/namaa-tts"),
            device=device,
        )
        self._cache_dir = cache_dir
        self._max_cache_size = max_cache_size

    def _hash_text(self, text: str, voice: str) -> str:
        """Create cache key from text + voice reference path."""
        h = hashlib.sha256(f"{voice}::{text}".encode()).hexdigest()[:16]
        return h

    def _get_cached(self, text: str, voice_ref: str | None) -> Path | None:
        if not self._cache_dir:
            return None
        key = self._hash_text(text, voice_ref or "_default")
        cached = self._cache_dir / f"{key}.wav"
        return cached if cached.exists() else None

    def _put_cache(self, text: str, voice_ref: str | None, audio_path: Path) -> Path:
        if not self._cache_dir:
            return audio_path
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        key = self._hash_text(text, voice_ref or "_default")
        cached = self._cache_dir / f"{key}.wav"
        if not cached.exists():
            cached.write_bytes(audio_path.read_bytes())
        return cached

    def _save_audio(self, wav_tensor, sr: int, output_path: Path) -> Path:
        """Save a torch audio tensor to disk as WAV."""
        import torch
        import torchaudio

        output_path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(wav_tensor, torch.Tensor):
            if wav_tensor.dim() == 1:
                wav_tensor = wav_tensor.unsqueeze(0)
            torchaudio.save(str(output_path), wav_tensor.cpu(), sr)
        else:
            # numpy array fallback
            import numpy as np
            import torchaudio

            arr = torch.from_numpy(np.asarray(wav_tensor))
            if arr.dim() == 1:
                arr = arr.unsqueeze(0)
            torchaudio.save(str(output_path), arr, sr)
        return output_path

    def synthesize(self, text: str, config: TTSConfig, output_path: Path) -> Path:
        """Synthesize one segment via NAMAA.

        Uses config.voice_reference when no per-segment override is provided.
        """
        from kora.core.retry import RetryPolicy, with_retry

        voice_ref = config.voice_reference

        cached = self._get_cached(text, voice_ref)
        if cached:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            if output_path != cached:
                output_path.write_bytes(cached.read_bytes())
            return output_path

        def _do_synth() -> Path:
            model = self._provider.get_engine()
            if voice_ref and Path(voice_ref).exists():
                wav = model.generate(
                    text,
                    language_id="ar",
                    audio_prompt_path=voice_ref,
                )
            else:
                wav = model.generate(text, language_id="ar")
            sr = getattr(model, "sr", 24000)
            return self._save_audio(wav, sr, output_path)

        policy = RetryPolicy(max_retries=2, base_delay=2.0, max_delay=10.0)
        result = with_retry(_do_synth, policy=policy)
        if not result.success:
            raise RuntimeError(
                f"NAMAA TTS failed after {result.attempts} attempts: {result.last_error}"
            )
        assert result.result is not None
        out = result.result
        self._put_cache(text, voice_ref, out)
        return out

    def synthesize_batch(
        self,
        segments: list[TTSSegment],
        config: TTSConfig,
        output_dir: Path,
        progress_callback: callable | None = None,
    ) -> TTSResult:
        """Synthesize multiple segments.

        Per-segment voice_reference overrides config.voice_reference, enabling
        different characters (Kory bible) to use different cloned voices within
        a single episode.
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        results: list[TTSSegment] = []
        cache_hits = 0

        for i, seg in enumerate(segments):
            voice_ref = seg.voice_reference or config.voice_reference

            # Per-segment config carries voice_reference for synthesize()
            seg_config = config.model_copy(update={"voice_reference": voice_ref})

            path = output_dir / f"{seg.id}.wav"

            cached = self._get_cached(seg.text, voice_ref)
            if cached:
                cache_hits += 1
                if path != cached:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(cached.read_bytes())
                results.append(
                    TTSSegment(
                        id=seg.id,
                        text=seg.text,
                        speaker=seg.speaker,
                        duration_estimate=seg.duration_estimate,
                        audio_path=str(path),
                        voice_reference=voice_ref,
                    )
                )
            else:
                synth_path = self.synthesize(seg.text, seg_config, path)
                results.append(
                    TTSSegment(
                        id=seg.id,
                        text=seg.text,
                        speaker=seg.speaker,
                        duration_estimate=seg.duration_estimate,
                        audio_path=str(synth_path),
                        voice_reference=voice_ref,
                    )
                )

            if progress_callback is not None:
                progress_callback(i + 1, len(segments))

        return TTSResult(
            episode_id="batch",
            segments=results,
            total_duration=sum(s.duration_estimate for s in segments),
            output_dir=str(output_dir),
            provider=config.provider,
        )

    def get_available_speakers(self) -> list[str]:
        """Return characters with voice references available locally."""
        ref_dir = self.DEFAULT_REF_DIR
        if not ref_dir.exists():
            return []
        return sorted(
            p.stem for p in ref_dir.iterdir() if p.is_file() and p.suffix in self.VALID_EXTS
        )


class TTSEngineFactory:
    """Factory to instantiate TTS engines by provider."""

    @staticmethod
    def create(
        provider: TTSProvider,
        cache_dir: Path | None = None,
        device: str = "cuda",
    ) -> BaseTTSEngine:
        """Create a TTS engine by provider.

        Returns PlaceholderTTSEngine as a safe fallback when the requested
        provider is unavailable (e.g., NAMAA model not downloaded yet).
        """
        if provider == TTSProvider.NAMAA:
            try:
                return NamaaTTSEngine(cache_dir=cache_dir, device=device)
            except Exception as e:
                logger.warning(
                    "Failed to initialize NamaaTTSEngine (%s); "
                    "falling back to PlaceholderTTSEngine",
                    e,
                )
                return PlaceholderTTSEngine()
        if provider == TTSProvider.EDGE_TTS:
            return EdgeTTSEngine(cache_dir=cache_dir)
        return PlaceholderTTSEngine()


class PlaceholderTTSEngine(BaseTTSEngine):
    """Placeholder TTS for testing. Returns empty audio paths."""

    def synthesize(self, text: str, config: TTSConfig, output_path: Path) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(b"")
        return output_path

    def synthesize_batch(
        self,
        segments: list[TTSSegment],
        config: TTSConfig,
        output_dir: Path,
        progress_callback: callable | None = None,
    ) -> TTSResult:
        output_dir.mkdir(parents=True, exist_ok=True)
        results = []
        for i, seg in enumerate(segments):
            path = output_dir / f"{seg.id}.wav"
            path.write_bytes(b"")
            results.append(TTSSegment(id=seg.id, text=seg.text, audio_path=str(path)))
            if progress_callback is not None:
                progress_callback(i + 1, len(segments))
        return TTSResult(
            episode_id="placeholder",
            segments=results,
            total_duration=sum(s.duration_estimate for s in segments),
            output_dir=str(output_dir),
            provider=config.provider,
        )

    def get_available_speakers(self) -> list[str]:
        return ["placeholder"]


class PlaceholderSTTEngine(BaseSTTEngine):
    """Placeholder STT for testing."""

    def transcribe(self, audio_path: Path, language: str = "ar") -> STTResult:
        return STTResult(text="[placeholder transcription]", language=language)

    def transcribe_with_timestamps(self, audio_path: Path, language: str = "ar") -> STTResult:
        return STTResult(
            text="[placeholder transcription]",
            segments=[{"start": 0.0, "end": 1.0, "text": "[placeholder]"}],
            language=language,
        )


class QwenCleoSTTEngine(BaseSTTEngine):
    """QwenCleo ASR engine for Egyptian Arabic speech-to-text.

    Uses mohammedaly22/QwenCleo-ASR (1.7B params, Apache-2.0).
    Best open-source ASR for Egyptian Arabic and Arabic/English code-switching.
    WER: 19.85% overall, 20.75% code-switching.

    Requires: pip install qwencleo-asr
    Requires CUDA GPU (RTX 5000 16GB sufficient).
    """

    def __init__(
        self,
        model_id: str = "mohammedaly22/QwenCleo-ASR",
        device: str = "cuda:0",
        dtype: str = "bfloat16",
        max_new_tokens: int = 256,
    ) -> None:
        self._model_id = model_id
        self._device = device
        self._dtype = dtype
        self._max_new_tokens = max_new_tokens
        self._asr = None  # Lazy-loaded QwenCleoASR instance

    def _ensure_model(self):
        """Lazily load the QwenCleoASR model on first use."""
        if self._asr is not None:
            return self._asr

        try:
            from qwencleo_asr import QwenCleoASR
        except ImportError:
            raise ImportError(
                "qwencleo-asr is required for QwenCleoSTTEngine. "
                "Install with: pip install qwencleo-asr"
            )

        logger.info(
            "Loading QwenCleo-ASR model %s on %s (%s)",
            self._model_id,
            self._device,
            self._dtype,
        )
        self._asr = QwenCleoASR(
            model_id=self._model_id,
            device=self._device,
            dtype=self._dtype,
            max_new_tokens=self._max_new_tokens,
            quiet=True,
        )
        return self._asr

    def transcribe(self, audio_path: Path, language: str = "ar") -> STTResult:
        """Transcribe audio file to text using QwenCleo-ASR.

        Args:
            audio_path: Path to audio file (WAV, MP3, etc.)
            language: Language hint ("ar" for Arabic, None for auto-detect)

        Returns:
            STTResult with transcribed text.
        """
        asr = self._ensure_model()

        # Map language codes to Qwen3-ASR language names
        lang_map = {"ar": "Arabic", "en": "English", "msa": "Arabic"}
        lang_hint = lang_map.get(language, language)

        result = asr.transcribe(
            audio=str(audio_path),
            language=lang_hint,
            normalize=True,
        )

        return STTResult(
            text=result.text,
            language=result.language or language,
            duration=0.0,  # QwenCleo doesn't return duration
            confidence=0.0,  # QwenCleo doesn't return confidence scores
        )

    def transcribe_with_timestamps(self, audio_path: Path, language: str = "ar") -> STTResult:
        """Transcribe audio with word-level timestamps via forced alignment.

        Uses the underlying Qwen3ASRModel with return_time_stamps=True.
        Falls back to basic transcription if timestamp extraction fails.
        """
        asr = self._ensure_model()

        lang_map = {"ar": "Arabic", "en": "English", "msa": "Arabic"}
        lang_hint = lang_map.get(language, language)

        try:
            # Access the underlying Qwen3ASRModel for timestamp support
            model = asr._ensure_model()
            results = model.transcribe(
                audio=str(audio_path),
                language=lang_hint,
                return_time_stamps=True,
            )
            r = results[0]

            segments = []
            if r.time_stamps is not None:
                # ForcedAlignResult has words with start/end times
                ts = r.time_stamps
                if hasattr(ts, "words") and ts.words:
                    for w in ts.words:
                        segments.append(
                            {
                                "start": getattr(w, "start", 0.0),
                                "end": getattr(w, "end", 0.0),
                                "text": getattr(w, "word", ""),
                            }
                        )

            return STTResult(
                text=r.text,
                language=r.language or language,
                segments=segments,
                duration=segments[-1]["end"] if segments else 0.0,
                confidence=0.0,
            )

        except Exception as e:
            logger.warning("Timestamp extraction failed, falling back to basic: %s", e)
            return self.transcribe(audio_path, language)

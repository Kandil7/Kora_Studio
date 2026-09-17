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


class TTSSegment(BaseModel):
    """A single TTS segment (one line of dialogue)."""

    id: str
    text: str
    speaker: str = ""
    duration_estimate: float = 0.0
    audio_path: str | None = None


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
        h = hashlib.sha256(f"{voice}::{text}".encode("utf-8")).hexdigest()[:16]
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

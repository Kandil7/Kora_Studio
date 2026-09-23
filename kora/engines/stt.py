"""CohereX STT engine — Cohere Transcribe Arabic for speech-to-text.

Replaces Whisper with CohereX (coherex package), which provides:
- VAD-chunked transcription pipeline
- Forced alignment for word-level timestamps
- Better Arabic WER than Whisper Large v3 (25.87 vs 36.86)

Requires: pip install coherex
Requires CUDA GPU (RTX 5000 16GB sufficient).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import BaseModel

from kora.engines.tts import BaseSTTEngine, STTResult

if TYPE_CHECKING:
    import coherex as _coherex_mod

logger = logging.getLogger(__name__)

# Module-level reference for coherex (lazily imported)
coherex: _coherex_mod | None = None


def _import_coherex():
    """Lazily import coherex module."""
    global coherex
    if coherex is None:
        try:
            import coherex as _mod

            coherex = _mod
        except ImportError:
            raise ImportError(
                "coherex is required for CohereXSTTEngine. Install with: pip install coherex"
            )
    return coherex


class CohereXConfig(BaseModel):
    """Configuration for CohereX STT engine."""

    model_name: str = "CohereLabs/cohere-transcribe-arabic-07-2026"
    device: str = "cuda:0"
    compute_type: str = "bfloat16"
    language: str = "ar"
    batch_size: int = 8
    chunk_size: int = 30
    vad_method: str = "pyannote"
    download_root: str | None = None
    use_auth_token: str | bool | None = None
    max_new_tokens: int = 256
    punctuation: bool = True


class CohereXSTTEngine(BaseSTTEngine):
    """CohereX STT engine using Cohere Transcribe Arabic.

    Uses coherex.load_model() to load the Cohere Transcribe Arabic model
    with VAD-chunked transcription and forced alignment for word-level timestamps.

    Best Arabic ASR available — outperforms Whisper Large v3 on Arabic WER
    and adds VAD + forced alignment + diarization capabilities.
    """

    def __init__(self, config: CohereXConfig | None = None) -> None:
        self._config = config or CohereXConfig()
        self._pipeline = None  # Lazy-loaded CohereAsrPipeline

    def _ensure_model(self):
        """Lazily load the CohereX model on first use."""
        if self._pipeline is not None:
            return self._pipeline

        cx = _import_coherex()

        logger.info(
            "Loading CohereX model %s on %s (%s)",
            self._config.model_name,
            self._config.device,
            self._config.compute_type,
        )

        self._pipeline = cx.load_model(
            model_name=self._config.model_name,
            device=self._config.device,
            compute_type=self._config.compute_type,
            language=self._config.language,
            batch_size=self._config.batch_size,
            vad_method=self._config.vad_method,
            download_root=self._config.download_root,
            use_auth_token=self._config.use_auth_token,
            asr_options={
                "punctuation": self._config.punctuation,
                "max_new_tokens": self._config.max_new_tokens,
            },
        )
        return self._pipeline

    def transcribe(self, audio_path: Path, language: str = "ar") -> STTResult:
        """Transcribe audio file to text using Cohere Transcribe Arabic.

        Args:
            audio_path: Path to audio file (WAV, MP3, etc.)
            language: Language code ("ar" for Arabic)

        Returns:
            STTResult with transcribed text.
        """
        pipeline = self._ensure_model()

        result = pipeline.transcribe(
            audio=str(audio_path),
            language=language,
            chunk_size=self._config.chunk_size,
        )

        # Combine all segment texts into full transcript
        full_text = " ".join(seg["text"] for seg in result["segments"])

        # Calculate total duration from last segment end
        duration = 0.0
        if result["segments"]:
            duration = max(seg["end"] for seg in result["segments"])

        return STTResult(
            text=full_text,
            language=result["language"],
            duration=duration,
        )

    def transcribe_with_timestamps(self, audio_path: Path, language: str = "ar") -> STTResult:
        """Transcribe audio with word-level timestamps via forced alignment.

        Uses CohereX's built-in VAD segmentation for segment-level timestamps,
        then applies forced alignment for word-level precision.
        """
        pipeline = self._ensure_model()

        # Step 1: Transcribe with VAD segments
        result = pipeline.transcribe(
            audio=str(audio_path),
            language=language,
            chunk_size=self._config.chunk_size,
        )

        segments = result["segments"]

        # Step 2: Forced alignment for word-level timestamps
        try:
            cx = _import_coherex()

            # Load audio for alignment
            audio = cx.load_audio(str(audio_path))

            # Load alignment model for Arabic
            from coherex.alignment import DEFAULT_ALIGN_MODELS_HF, load_align_model

            align_model_name = DEFAULT_ALIGN_MODELS_HF.get(language)
            if align_model_name:
                align_model, align_metadata = load_align_model(language, self._config.device)

                aligned = cx.align(
                    segments,
                    align_model,
                    align_metadata,
                    audio,
                    self._config.device,
                )

                # Convert aligned segments to STTResult format
                ts_segments = []
                for seg in aligned["segments"]:
                    ts_segments.append(
                        {
                            "start": seg["start"],
                            "end": seg["end"],
                            "text": seg["text"],
                        }
                    )
                    # Add word-level segments if available
                    if "words" in seg:
                        for word in seg["words"]:
                            ts_segments.append(
                                {
                                    "start": word.get("start", seg["start"]),
                                    "end": word.get("end", seg["end"]),
                                    "text": word.get("word", ""),
                                }
                            )

                # Build full text
                full_text = " ".join(s["text"] for s in segments)
                duration = max(s["end"] for s in segments) if segments else 0.0

                return STTResult(
                    text=full_text,
                    language=result["language"],
                    segments=ts_segments,
                    duration=duration,
                )

        except Exception as e:
            logger.warning("Forced alignment failed, falling back to VAD segments: %s", e)

        # Fallback: Use VAD segment timestamps
        ts_segments = []
        for seg in segments:
            ts_segments.append(
                {
                    "start": seg["start"],
                    "end": seg["end"],
                    "text": seg["text"],
                }
            )

        full_text = " ".join(seg["text"] for seg in segments)
        duration = max(seg["end"] for seg in segments) if segments else 0.0

        return STTResult(
            text=full_text,
            language=result["language"],
            segments=ts_segments,
            duration=duration,
        )

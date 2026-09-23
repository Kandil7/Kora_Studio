"""NAMAA-Egyptian-TTS provider — Chatterbox Multilingual TTS for Egyptian dialect.

Reference: https://huggingface.co/NAMAA-Space/NAMAA-Egyptian-TTS

MIT licensed, 535M params. Fine-tuned for Egyptian Arabic (not MSA).
Supports voice cloning via 10-30 sec reference audio (audio_prompt_path).

VRAM budget: ~3 GB on GPU at inference. Fits RTX 5000 16GB with Ollama sequentially.
First inference: ~5s warm-up. Subsequent: <1s per segment.

The actual chatterbox `mtl_tts.ChatterboxMultilingualTTS.from_pretrained` call is
deferred until first use (lazy load) to keep CLI startup fast and avoid VRAM
pressure when NAMAA is not selected.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from kora.providers.base import BaseProvider, ProviderHealth

logger = logging.getLogger(__name__)

NAMAA_REPO_ID = "NAMAA-Space/NAMAA-Egyptian-TTS"
NAMAA_T3_WEIGHTS = "t3_mtl23ls_v2.safetensors"
NAMAA_DEFAULT_CACHE = Path("D:/AI/models/namaa-tts")

_NAMAA_OK: bool | None = None


def _is_chatterbox_available() -> bool:
    """Check whether chatterbox_tts is importable AND compatible with current torch."""
    global _NAMAA_OK
    if _NAMAA_OK is not None:
        return _NAMAA_OK
    try:
        import chatterbox  # noqa: F401
    except ImportError:
        _NAMAA_OK = False
        return _NAMAA_OK

    # chatterbox-tts 0.1.7 requires torch==2.6.0; native torchcodec DLLs
    # won't load with newer PyTorch.  Detect early and report clearly.
    try:
        import torch
        from packaging.version import Version

        torch_ver = Version(torch.__version__)
        required_ver = Version("2.6.0")
        if torch_ver > required_ver:
            logger.warning(
                "chatterbox-tts 0.1.7 requires torch==2.6.0 but torch %s is installed. "
                "AudioEncoder (torchcodec) will fail at synthesis time. "
                "Falling back to edge-tts recommended.",
                torch_ver,
            )
    except Exception:
        pass  # packaging not installed; let it fail at runtime

    _NAMAA_OK = True
    return _NAMAA_OK


class NamaaTTSProvider(BaseProvider):
    """NAMAA-Egyptian-TTS provider — Egyptian dialect TTS via Chatterbox.

    Lazy-loads model weights on first call to `get_engine()` to avoid
    VRAM contention when not in use.
    """

    def __init__(
        self,
        cache_dir: Path | None = None,
        device: str = "cuda",
    ) -> None:
        self._cache_dir = cache_dir or NAMAA_DEFAULT_CACHE
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._device = device if device in ("cuda", "cpu", "mps") else "cuda"
        self._engine = None

    @property
    def name(self) -> str:
        return "NAMAA-Egyptian-TTS"

    @property
    def cache_dir(self) -> Path:
        return self._cache_dir

    def health_check(self) -> ProviderHealth:
        """Check NAMAA provider availability."""
        if not _is_chatterbox_available():
            return ProviderHealth(
                available=False,
                detail="chatterbox-tts not installed (pip install chatterbox-tts)",
            )

        if self._engine is None and self._device == "cuda":
            import torch

            if not torch.cuda.is_available():
                return ProviderHealth(
                    available=False,
                    detail="CUDA not available; NAMAA needs GPU for inference",
                )

        return ProviderHealth(
            available=True,
            detail=f"Ready (device={self._device}, cache={self._cache_dir})",
        )

    def is_available(self) -> bool:
        return self.health_check().available

    def get_engine(self):  # type: ignore[no-untyped-def]
        """Lazy-load and cache the ChatterboxMultilingualTTS model.

        Returns the loaded model on first call, same instance thereafter.
        Supports two layouts:
        1. Local directory with weights directly (e.g., --local-dir download)
        2. HF cache layout (snapshot_download)
        """
        if self._engine is not None:
            return self._engine

        if not _is_chatterbox_available():
            raise RuntimeError(
                "chatterbox-tts is not installed. Install with: pip install chatterbox-tts"
            )

        import torch
        from chatterbox import mtl_tts
        from safetensors.torch import load_file as load_safetensors

        device = self._device
        if device == "cuda" and not torch.cuda.is_available():
            logger.warning("CUDA unavailable; falling back to CPU (slower)")
            device = "cpu"

        # Check if weights exist directly in cache_dir (local --local-dir download)
        local_t3_path = self._cache_dir / NAMAA_T3_WEIGHTS
        if local_t3_path.exists():
            logger.info("Loading NAMAA weights from local directory: %s", self._cache_dir)
            ckpt_dir = str(self._cache_dir)
        else:
            # Download via HF snapshot_download
            from huggingface_hub import snapshot_download

            os.environ.setdefault("HF_HOME", str(self._cache_dir))
            os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(self._cache_dir))

            logger.info("Downloading NAMAA-Egyptian-TTS weights (cached at %s)", self._cache_dir)
            ckpt_dir = snapshot_download(
                repo_id=NAMAA_REPO_ID,
                repo_type="model",
                revision="main",
                cache_dir=str(self._cache_dir),
            )

        logger.info("Loading ChatterboxMultilingualTTS on %s", device)
        model = mtl_tts.ChatterboxMultilingualTTS.from_pretrained(device=device)

        t3_path = Path(ckpt_dir) / NAMAA_T3_WEIGHTS
        if t3_path.exists():
            logger.info("Loading Egyptian T3 weights from %s", t3_path)
            t3_state = load_safetensors(str(t3_path), device=device)
            model.t3.load_state_dict(t3_state)
            model.t3.to(device).eval()
        else:
            logger.warning(
                "T3 weights %s not found; using base multilingual model "
                "(Egyptian quality will be reduced)",
                t3_path,
            )

        self._engine = model
        return self._engine

    def unload(self) -> None:
        """Release model from VRAM."""
        if self._engine is not None:
            del self._engine
            self._engine = None
            try:
                import torch

                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except ImportError:
                pass

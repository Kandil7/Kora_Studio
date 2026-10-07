"""Model profiles for Kora Studio visual generation.

Defines model-specific settings, style locks, and workflow configurations
for different visual generation models (Animagine XL 4.0, FLUX, etc.).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ModelProfile:
    """Immutable profile for a visual generation model.

    Contains all model-specific settings needed to:
    1. Build correct ComfyUI workflow node graphs
    2. Generate appropriate prompts with correct style locks
    3. Apply model-specific quality gates
    """

    model_id: str
    display_name: str
    checkpoint_filename: str
    architecture: str  # "sdxl" or "flux"
    vram_gb: float
    is_default: bool = False

    # ComfyUI loader nodes
    checkpoint_loader: str = "CheckpointLoaderSimple"
    clip_loader: str | None = None  # None = use checkpoint's bundled CLIP
    vae_loader: str | None = None  # None = use checkpoint's bundled VAE

    # Sampler defaults
    default_steps: int = 28
    default_cfg: float = 5.0
    default_sampler: str = "euler_ancestral"
    default_scheduler: str = "karras"

    # Prompt style
    style_lock: str = ""
    negative_prompt: str = ""
    prompt_format: str = "sdxl"  # "sdxl" or "flux" (affects CLIPTextEncode variant)

    # Quality gate thresholds
    min_stylized_2d_score: int = 18  # out of 20
    min_no_photorealism_score: int = 19
    min_identity_match_score: int = 16
    min_no_logos_score: int = 20
    min_no_text_score: int = 20
    min_hands_face_score: int = 17
    min_usable_score: int = 15
    max_generation_time_s: int = 90

    # Additional model-specific settings
    extra_settings: dict[str, Any] = field(default_factory=dict)


# ── Animagine XL 4.0 Profile ────────────────────────────────────────────────
ANIMAGINE_XL_4 = ModelProfile(
    model_id="animagine-xl-4.0",
    display_name="Animagine XL 4.0",
    checkpoint_filename="animagine-xl-4.0-opt.safetensors",
    architecture="sdxl",
    vram_gb=6.0,
    is_default=True,
    default_steps=28,
    default_cfg=5.0,
    default_sampler="euler_ancestral",
    default_scheduler="karras",
    style_lock=(
        "premium stylized 2D football motion comic, "
        "clean bold line art, flat color blocks, controlled cel shading, "
        "expressive Arabic sports-broadcast visual language, "
        "original fictional football world, cinematic composition, "
        "sharp face design, consistent character proportions"
    ),
    negative_prompt=(
        "photorealistic, realistic skin texture, live action, photography, "
        "DSLR, film still, 3D render, CGI, hyperrealistic, celebrity likeness, "
        "real football player, real football logo, readable text, watermark, "
        "extra fingers, deformed hands, duplicate person, blurry face, "
        "malformed eyes, distorted jersey"
    ),
    prompt_format="sdxl",
    extra_settings={
        "clip_skip": 2,
        "emphasize_negative": True,
    },
)


# ── FLUX.1 dev FP8 Profile ──────────────────────────────────────────────────
FLUX_1_DEV = ModelProfile(
    model_id="flux-1-dev-fp8",
    display_name="FLUX.1 dev FP8",
    checkpoint_filename="flux1-dev-fp8.safetensors",
    architecture="flux",
    vram_gb=12.0,
    is_default=False,
    checkpoint_loader="UNETLoader",
    clip_loader="DualCLIPLoader",
    vae_loader="VAELoader",
    default_steps=20,
    default_cfg=3.5,
    default_sampler="euler",
    default_scheduler="normal",
    style_lock=(
        "digital illustration in a stylized 2D anime-influenced Arabic football "
        "motion-comic art style, clean bold line art, cinematic sports lighting, "
        "vibrant saturated colors, professional quality"
    ),
    negative_prompt="",  # FLUX ignores negative prompts
    prompt_format="flux",
    extra_settings={
        "unet_weight_dtype": "default",
        "clip_name1": "clip_l.safetensors",
        "clip_name2": "t5xxl_fp8_e4m3fn.safetensors",
        "clip_type": "flux",
        "vae_name": "ae.safetensors",
        "flux_guidance": 3.5,
    },
)


# ── Qwen-Image 2.1 int8 Profile ─────────────────────────────────────────────
QWEN_IMAGE_21 = ModelProfile(
    model_id="qwen-image-2.1-int8",
    display_name="Qwen-Image 2.1 int8",
    checkpoint_filename="qwen_image_2.1_int8_convrot.safetensors",
    architecture="qwen_image21",
    vram_gb=8.0,
    is_default=False,
    checkpoint_loader="UNETLoader",
    clip_loader="CLIPLoader",
    vae_loader="VAELoader",
    default_steps=50,
    default_cfg=4.0,
    default_sampler="euler",
    default_scheduler="simple",
    style_lock=(
        "premium stylized 2D football motion comic, "
        "clean bold line art, flat color blocks, controlled cel shading, "
        "expressive Arabic sports-broadcast visual language, "
        "original fictional football world, cinematic composition, "
        "sharp face design, consistent character proportions"
    ),
    negative_prompt=(
        "photorealistic, realistic skin texture, live action, photography, "
        "3D render, CGI, hyperrealistic, celebrity likeness, "
        "real football player, real football logo, watermark, "
        "extra fingers, deformed hands, duplicate person, blurry face, "
        "malformed eyes, distorted jersey"
    ),
    prompt_format="qwen_image",
    extra_settings={
        "unet_name": "qwen_image_2.1_int8_convrot.safetensors",
        "clip_name": "qwen3vl_8b_int8_convrot.safetensors",
        "clip_type": "qwen_image",
        "vae_name": "qwen_image_2.1_vae_bf16.safetensors",
        "shift": 3.1,
        "workflow_id": "07_qwen_image_t2i",
    },
)


# ── Model Registry ──────────────────────────────────────────────────────────
MODELS: dict[str, ModelProfile] = {
    "animagine-xl-4.0": ANIMAGINE_XL_4,
    "flux-1-dev-fp8": FLUX_1_DEV,
    "qwen-image-2.1-int8": QWEN_IMAGE_21,
}

DEFAULT_MODEL = "animagine-xl-4.0"


def get_model(model_id: str | None = None) -> ModelProfile:
    """Get a model profile by ID. Returns default if None."""
    if model_id is None:
        model_id = DEFAULT_MODEL
    if model_id not in MODELS:
        available = ", ".join(MODELS.keys())
        raise ValueError(f"Unknown model '{model_id}'. Available: {available}")
    return MODELS[model_id]


def list_models() -> list[ModelProfile]:
    """List all registered model profiles."""
    return list(MODELS.values())


def get_default_model() -> ModelProfile:
    """Get the default model profile."""
    return MODELS[DEFAULT_MODEL]

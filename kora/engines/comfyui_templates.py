"""ComfyUI workflow templates for ALAM EL KORA.

Pre-built workflow graphs per model architecture. Used by the prompt
engine and the ComfyUI provider.

Qwen-Image 2.1 int8 is the production stills model. Its recipe is locked
from the verified baseline in ``D:\\AI\\ComfyUI\\workflows\\qwen image
generation.json`` and content-studio ADR-009:

- ``ModelSamplingAuraFlow`` shift 3.0, sampling ``flow``
- ``KSampler`` ``res_multistep`` / ``simple`` / cfg 1.0 / 24 steps
  (8 steps in draft mode)
- ``CLIPLoader`` type ``qwen_image`` so the qwen3vl_8b encoder loads the
  Qwen-Image 2.1 text-encoder path (``pixart`` is wrong for this encoder)

All graphs are pure ComfyUI API format. ``{{placeholder}}`` values are
resolved by :mod:`kora.engines.workflow_loader`.
"""

from __future__ import annotations

from typing import Any

# --------------------------------------------------------------------------
# Qwen-Image 2.1 int8 templates (production)
# --------------------------------------------------------------------------

QWEN_KEYFRAME_TEMPLATE: dict[str, Any] = {
    "1": {
        "class_type": "UNETLoader",
        "inputs": {
            "unet_name": "qwen_image_2.1_int8_convrot.safetensors",
            "weight_dtype": "default",
        },
    },
    "2": {
        "class_type": "ModelSamplingAuraFlow",
        "inputs": {"model": ["1", 0], "shift": 3.0, "sampling": "flow"},
    },
    "3": {
        "class_type": "CLIPLoader",
        "inputs": {
            "clip_name": "qwen3vl_8b_int8_convrot.safetensors",
            "type": "qwen_image",
            "device": "default",
        },
    },
    "4": {
        "class_type": "CLIPTextEncode",
        "inputs": {"text": "{{positive_prompt}}", "clip": ["3", 0]},
    },
    "5": {
        "class_type": "CLIPTextEncode",
        "inputs": {"text": "{{negative_prompt}}", "clip": ["3", 0]},
    },
    "6": {
        "class_type": "EmptySD3LatentImage",
        "inputs": {"width": "{{width}}", "height": "{{height}}", "batch_size": 1},
    },
    "7": {
        "class_type": "KSampler",
        "inputs": {
            "model": ["2", 0],
            "positive": ["4", 0],
            "negative": ["5", 0],
            "latent_image": ["6", 0],
            "seed": "{{seed}}",
            "steps": "{{steps}}",
            "cfg": "{{cfg}}",
            "sampler_name": "res_multistep",
            "scheduler": "simple",
            "denoise": 1.0,
        },
    },
    "8": {
        "class_type": "VAELoader",
        "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"},
    },
    "9": {
        "class_type": "VAEDecode",
        "inputs": {"samples": ["7", 0], "vae": ["8", 0]},
    },
    "10": {
        "class_type": "SaveImage",
        "inputs": {"images": ["9", 0], "filename_prefix": "{{filename_prefix}}"},
    },
}

QWEN_EXPRESSION_SHEET_TEMPLATE: dict[str, Any] = QWEN_KEYFRAME_TEMPLATE

QWEN_SCENE_TEMPLATE: dict[str, Any] = QWEN_KEYFRAME_TEMPLATE

# --------------------------------------------------------------------------
# Animagine XL 4.0 templates (SDXL family, checkpoint not installed here)
# --------------------------------------------------------------------------

ANIMAGINE_KEYFRAME_TEMPLATE: dict[str, Any] = {
    "1": {
        "class_type": "CheckpointLoaderSimple",
        "inputs": {
            "ckpt_name": "animagine-xl-4.0-opt.safetensors",
        },
    },
    "2": {
        "class_type": "CLIPSetLastLayer",
        "inputs": {
            "clip": ["1", 1],
            "stop_at_clip_layer": -2,
        },
    },
    "3": {
        "class_type": "CLIPTextEncode",
        "inputs": {
            "text": "{{positive_prompt}}",
            "clip": ["2", 0],
        },
    },
    "4": {
        "class_type": "CLIPTextEncode",
        "inputs": {
            "text": "{{negative_prompt}}",
            "clip": ["2", 0],
        },
    },
    "5": {
        "class_type": "EmptyLatentImage",
        "inputs": {
            "width": 832,
            "height": 480,
            "batch_size": 1,
        },
    },
    "6": {
        "class_type": "KSampler",
        "inputs": {
            "model": ["1", 0],
            "positive": ["3", 0],
            "negative": ["4", 0],
            "latent_image": ["5", 0],
            "seed": "{{seed}}",
            "steps": 28,
            "cfg": 5.0,
            "sampler_name": "euler_ancestral",
            "scheduler": "karras",
            "denoise": 1.0,
        },
    },
    "7": {
        "class_type": "VAEDecode",
        "inputs": {
            "samples": ["6", 0],
            "vae": ["1", 2],
        },
    },
    "8": {
        "class_type": "SaveImage",
        "inputs": {
            "images": ["7", 0],
            "filename_prefix": "{{filename_prefix}}",
        },
    },
}


ANIMAGINE_EXPRESSION_SHEET_TEMPLATE: dict[str, Any] = {
    **ANIMAGINE_KEYFRAME_TEMPLATE,
    "5": {
        "class_type": "EmptyLatentImage",
        "inputs": {
            "width": 832,
            "height": 480,
            "batch_size": "{{batch_size}}",
        },
    },
}


# --------------------------------------------------------------------------
# FLUX template (RETIRED on this stack, kept for reference)
# --------------------------------------------------------------------------

FLUX_KEYFRAME_TEMPLATE: dict[str, Any] = {
    "1": {
        "class_type": "UNETLoader",
        "inputs": {
            "unet_name": "flux1-dev-fp8.safetensors",
            "weight_dtype": "default",
        },
    },
    "2": {
        "class_type": "DualCLIPLoader",
        "inputs": {
            "clip_name1": "clip_l.safetensors",
            "clip_name2": "t5xxl_fp8_e4m3fn.safetensors",
            "type": "flux",
        },
    },
    "3": {
        "class_type": "VAELoader",
        "inputs": {"vae_name": "ae.safetensors"},
    },
    "4": {
        "class_type": "CLIPTextEncodeFlux",
        "inputs": {
            "clip": ["2", 0],
            "clip_l": "{{positive_prompt}}",
            "t5xxl": "{{positive_prompt}}",
            "guidance": 3.5,
        },
    },
    "5": {
        "class_type": "FluxGuidance",
        "inputs": {"conditioning": ["4", 0], "guidance": 3.5},
    },
    "6": {
        "class_type": "EmptyLatentImage",
        "inputs": {"width": 1024, "height": 1024, "batch_size": 1},
    },
    "7": {
        "class_type": "KSampler",
        "inputs": {
            "model": ["1", 0],
            "positive": ["5", 0],
            "negative": ["5", 0],
            "latent_image": ["6", 0],
            "seed": "{{seed}}",
            "steps": 20,
            "cfg": 1.0,
            "sampler_name": "euler",
            "scheduler": "normal",
            "denoise": 1.0,
        },
    },
    "8": {
        "class_type": "VAEDecode",
        "inputs": {"samples": ["7", 0], "vae": ["3", 0]},
    },
    "9": {
        "class_type": "SaveImage",
        "inputs": {"images": ["8", 0], "filename_prefix": "{{filename_prefix}}"},
    },
}


# --------------------------------------------------------------------------
# Wan 2.2 TI2V-5B templates (video)
# --------------------------------------------------------------------------

WAN_I2V_TEMPLATE: dict[str, Any] = {
    "1": {
        "class_type": "UNETLoader",
        "inputs": {
            "unet_name": "wan2.2_ti2v_5B_fp16.safetensors",
            "weight_dtype": "default",
        },
    },
    "2": {
        "class_type": "CLIPLoader",
        "inputs": {
            "clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
            "type": "wan",
            "device": "default",
        },
    },
    "3": {
        "class_type": "VAELoader",
        "inputs": {"vae_name": "wan2.2_vae.safetensors"},
    },
    "4": {
        "class_type": "CLIPTextEncode",
        "inputs": {
            "text": "{{positive_prompt}}",
            "clip": ["2", 0],
        },
    },
    "5": {
        "class_type": "CLIPTextEncode",
        "inputs": {
            "text": "low quality, blurry, distorted, static, watermark, text",
            "clip": ["2", 0],
        },
    },
    "6": {
        "class_type": "LoadImage",
        "inputs": {
            "image": "{{input_image}}",
        },
    },
    "7": {
        "class_type": "ModelSamplingSD3",
        "inputs": {
            "model": ["1", 0],
            "shift": 8.0,
        },
    },
    "8": {
        "class_type": "Wan22ImageToVideoLatent",
        "inputs": {
            "vae": ["3", 0],
            "start_image": ["6", 0],
            "width": 832,
            "height": 480,
            "length": 81,
            "batch_size": 1,
        },
    },
    "9": {
        "class_type": "KSampler",
        "inputs": {
            "model": ["7", 0],
            "positive": ["4", 0],
            "negative": ["5", 0],
            "latent_image": ["8", 0],
            "seed": "{{seed}}",
            "steps": 20,
            "cfg": 5.0,
            "sampler_name": "uni_pc",
            "scheduler": "simple",
            "denoise": 1.0,
        },
    },
    "10": {
        "class_type": "VAEDecode",
        "inputs": {
            "samples": ["9", 0],
            "vae": ["3", 0],
        },
    },
    "11": {
        "class_type": "CreateVideo",
        "inputs": {
            "images": ["10", 0],
            "fps": 16.0,
        },
    },
    "12": {
        "class_type": "SaveVideo",
        "inputs": {
            "video": ["11", 0],
            "filename_prefix": "{{filename_prefix}}",
            "format": "mp4",
        },
    },
}


# --------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------

TEMPLATES: dict[str, dict[str, Any]] = {
    "qwen_keyframe": QWEN_KEYFRAME_TEMPLATE,
    "qwen_expression_sheet": QWEN_EXPRESSION_SHEET_TEMPLATE,
    "qwen_scene": QWEN_SCENE_TEMPLATE,
    "animagine_keyframe": ANIMAGINE_KEYFRAME_TEMPLATE,
    "animagine_expression_sheet": ANIMAGINE_EXPRESSION_SHEET_TEMPLATE,
    "flux_keyframe": FLUX_KEYFRAME_TEMPLATE,
    "wan_i2v": WAN_I2V_TEMPLATE,
}

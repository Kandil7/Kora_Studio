"""ComfyUI workflow templates for ALAM EL KORA.

Pre-built workflow configurations for different model architectures.
These are used by the prompt engine and ComfyUI provider.
"""

from __future__ import annotations

from typing import Any


# ── Animagine XL 4.0 Templates ──────────────────────────────────────────────

ANIMAGINE_KEYFRAME_TEMPLATE: dict[str, Any] = {
    "1": {
        "class_type": "CheckpointLoaderSimple",
        "inputs": {
            "ckpt_name": "animagine-xl-4.0-opt.safetensors",
        },
    },
    "2": {
        "class_type": "CLIPTextEncode",
        "inputs": {
            "text": "{{positive_prompt}}",
            "clip": ["1", 1],
        },
    },
    "3": {
        "class_type": "CLIPTextEncode",
        "inputs": {
            "text": "{{negative_prompt}}",
            "clip": ["1", 1],
        },
    },
    "4": {
        "class_type": "CLIPSetLastLayer",
        "inputs": {
            "clip": ["1", 1],
            "stop_at_clip_layer": -2,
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
            "positive": ["2", 0],
            "negative": ["3", 0],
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
    "1": {
        "class_type": "CheckpointLoaderSimple",
        "inputs": {
            "ckpt_name": "animagine-xl-4.0-opt.safetensors",
        },
    },
    "2": {
        "class_type": "CLIPTextEncode",
        "inputs": {
            "text": "{{positive_prompt}}",
            "clip": ["1", 1],
        },
    },
    "3": {
        "class_type": "CLIPTextEncode",
        "inputs": {
            "text": "{{negative_prompt}}",
            "clip": ["1", 1],
        },
    },
    "4": {
        "class_type": "CLIPSetLastLayer",
        "inputs": {
            "clip": ["1", 1],
            "stop_at_clip_layer": -2,
        },
    },
    "5": {
        "class_type": "EmptyLatentImage",
        "inputs": {
            "width": 832,
            "height": 480,
            "batch_size": "{{batch_size}}",
        },
    },
    "6": {
        "class_type": "KSampler",
        "inputs": {
            "model": ["1", 0],
            "positive": ["2", 0],
            "negative": ["3", 0],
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


# ── FLUX Templates ──────────────────────────────────────────────────────────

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


# ── Wan Video Templates ─────────────────────────────────────────────────────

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
            "steps": 30,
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

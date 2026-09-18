"""Quick test: generate an image via ComfyUI API using Wan 2.2."""

import json
import time
import httpx

COMFYUI_URL = "http://127.0.0.1:8188"

workflow = {
    "1": {
        "class_type": "UNETLoader",
        "inputs": {"unet_name": "wan2.2_ti2v_5B_fp16.safetensors", "weight_dtype": "default"},
    },
    "2": {
        "class_type": "CLIPLoader",
        "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan"},
    },
    "3": {
        "class_type": "VAELoader",
        "inputs": {"vae_name": "wan2.2_vae.safetensors"},
    },
    "4": {
        "class_type": "CLIPTextEncode",
        "inputs": {
            "text": "A beautiful sunset over the pyramids of Giza, golden hour, cinematic lighting, highly detailed",
            "clip": ["2", 0],
        },
    },
    "5": {
        "class_type": "EmptyLatentImage",
        "inputs": {"width": 512, "height": 512, "batch_size": 1},
    },
    "7": {
        "class_type": "CLIPTextEncode",
        "inputs": {"text": "blurry, low quality, distorted, ugly", "clip": ["2", 0]},
    },
    "6": {
        "class_type": "KSampler",
        "inputs": {
            "model": ["1", 0],
            "positive": ["4", 0],
            "negative": ["7", 0],
            "latent_image": ["5", 0],
            "seed": 42,
            "steps": 20,
            "cfg": 7.0,
            "sampler_name": "euler",
            "scheduler": "normal",
            "denoise": 1.0,
        },
    },
    "8": {
        "class_type": "VAEDecode",
        "inputs": {"samples": ["6", 0], "vae": ["3", 0]},
    },
    "9": {
        "class_type": "SaveImage",
        "inputs": {"images": ["8", 0], "filename_prefix": "kora_test"},
    },
}


def main():
    print("Submitting Wan 2.2 txt2img workflow...")
    resp = httpx.post(f"{COMFYUI_URL}/prompt", json={"prompt": workflow}, timeout=10)
    data = resp.json()
    print(f"Status: {resp.status_code}")

    if resp.status_code != 200:
        print(f"Error: {data}")
        return 1

    prompt_id = data.get("prompt_id")
    print(f"Prompt ID: {prompt_id}")

    print("Generating (max 240s)...")
    for i in range(120):
        time.sleep(2)
        history = httpx.get(f"{COMFYUI_URL}/history/{prompt_id}", timeout=10).json()
        if prompt_id in history:
            outputs = history[prompt_id].get("outputs", {})
            if "9" in outputs:
                images = outputs["9"].get("images", [])
                if images:
                    fname = images[0]["filename"]
                    print(f"SUCCESS: {fname}")
                    print(f"Output: D:\\AI\\ComfyUI\\output\\{fname}")
                    return 0
        if i % 10 == 0:
            print(f"  waiting... ({i * 2}s)")

    print("TIMEOUT after 240s")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

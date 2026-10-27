"""Bake-off: lock the Qwen-Image 2.1 sampler recipe with real renders.

Renders the same seed and prompt under three sampler configs on a live
ComfyUI instance, records wall time, and downloads the outputs.

Usage:
    python scripts/bakeoff_qwen_sampler.py
    python scripts/bakeoff_qwen_sampler.py --base-url http://127.0.0.1:8188

Results are written to output/bakeoff/bakeoff_results.json.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import httpx

SEED = 42
WIDTH = 1024
HEIGHT = 1024

PROMPT = (
    "premium stylized 2D football motion comic, clean bold line art, flat color blocks, "
    "controlled cel shading, young Egyptian man with short black hair and dark brown eyes, "
    "wearing a red and white football kit, standing on a floodlit stadium pitch at night, "
    "confident determined expression, medium shot, detailed, vibrant colors"
)
NEGATIVE = (
    "photorealistic, realistic skin texture, live action, photography, 3D render, CGI, "
    "watermark, extra fingers, deformed hands, blurry face, malformed eyes, readable text"
)

CONFIGS = [
    {"label": "reference_8_step", "steps": 8, "cfg": 1.0, "sampler": "res_multistep"},
    {"label": "verified_24_step", "steps": 24, "cfg": 1.0, "sampler": "res_multistep"},
    {"label": "kora_40_step", "steps": 40, "cfg": 4.0, "sampler": "res_multistep"},
]

OUT_DIR = Path("output/bakeoff")


def build_graph(cfg: dict) -> dict:
    """Qwen-Image 2.1 int8 graph, mirrors workflows/07_qwen_image_t2i.json."""
    return {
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
        "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": PROMPT}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": NEGATIVE}},
        "6": {
            "class_type": "EmptySD3LatentImage",
            "inputs": {"width": WIDTH, "height": HEIGHT, "batch_size": 1},
        },
        "7": {
            "class_type": "KSampler",
            "inputs": {
                "model": ["2", 0],
                "positive": ["4", 0],
                "negative": ["5", 0],
                "latent_image": ["6", 0],
                "seed": SEED,
                "steps": cfg["steps"],
                "cfg": cfg["cfg"],
                "sampler_name": cfg["sampler"],
                "scheduler": "simple",
                "denoise": 1.0,
            },
        },
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["9", 0]}},
        "9": {
            "class_type": "VAELoader",
            "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"},
        },
        "10": {
            "class_type": "SaveImage",
            "inputs": {"images": ["8", 0], "filename_prefix": f"bakeoff_{cfg['label']}"},
        },
    }


def run_one(client: httpx.Client, base_url: str, cfg: dict) -> dict:
    graph = build_graph(cfg)
    started = time.time()
    resp = client.post(f"{base_url}/prompt", json={"prompt": graph}, timeout=120.0)
    resp.raise_for_status()
    prompt_id = resp.json()["prompt_id"]

    deadline = time.time() + 1800
    while True:
        time.sleep(3.0)
        hist = client.get(f"{base_url}/history/{prompt_id}", timeout=30.0).json()
        if prompt_id in hist:
            entry = hist[prompt_id]
            status = entry.get("status", {})
            if status.get("completed") or status.get("status_str") == "error":
                break
        if time.time() > deadline:
            raise TimeoutError(f"run {cfg['label']} not finished after 30 min")

    elapsed = time.time() - started
    outputs = hist[prompt_id].get("outputs", {})
    status = hist[prompt_id].get("status", {})
    images = []
    for node_out in outputs.values():
        for img in node_out.get("images", []):
            params = {
                "filename": img["filename"],
                "subfolder": img.get("subfolder", ""),
                "type": img.get("type", "output"),
            }
            data = client.get(f"{base_url}/view", params=params, timeout=60.0)
            target = OUT_DIR / img["filename"]
            target.write_bytes(data.content)
            images.append(str(target))

    return {
        "label": cfg["label"],
        "steps": cfg["steps"],
        "cfg": cfg["cfg"],
        "sampler": cfg["sampler"],
        "elapsed_s": round(elapsed, 1),
        "images": images,
        "status": status.get("status_str", "unknown"),
        "errors": [
            m
            for m in status.get("messages", [])
            if m and m[0] in ("execution_error", "execution_interrupted")
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8188")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    with httpx.Client() as client:
        for cfg in CONFIGS:
            print(f"[bakeoff] running {cfg['label']} ...", flush=True)
            try:
                result = run_one(client, args.base_url, cfg)
            except Exception as exc:  # noqa: BLE001
                result = {"label": cfg["label"], "error": str(exc)}
            print(f"[bakeoff] {result}", flush=True)
            results.append(result)

    out = {
        "seed": SEED,
        "width": WIDTH,
        "height": HEIGHT,
        "prompt": PROMPT,
        "results": results,
    }
    (OUT_DIR / "bakeoff_results.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"[bakeoff] wrote {OUT_DIR / 'bakeoff_results.json'}", flush=True)


if __name__ == "__main__":
    main()

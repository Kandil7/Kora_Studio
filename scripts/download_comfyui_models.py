"""
Download helper for ComfyUI models.

Run this script to download FLUX.1 dev FP8 and T5 text encoder models.
Requires: pip install huggingface_hub

Usage:
    python scripts/download_comfyui_models.py
"""

from __future__ import annotations

import sys
from pathlib import Path

COMFYUI_MODELS = Path(r"D:\AI\ComfyUI\models")

MODELS = [
    {
        "name": "FLUX.1 dev FP8",
        "repo": "black-forest-labs/FLUX.1-dev",
        "filename": "flux1-dev-fp8.safetensors",
        "dest": COMFYUI_MODELS / "checkpoints",
        "size_gb": 12.0,
        "gated": True,
        "alt_repo": "AiAF/flux1-dev-fp8.safetensors",
        "alt_filename": "AiAF/flux1-dev-fp8.safetensors",
    },
    {
        "name": "T5 Text Encoder FP8",
        "repo": "comfyanonymous/flux_text_encoders",
        "filename": "t5xxl_fp8_e4m3fn.safetensors",
        "dest": COMFYUI_MODELS / "text_encoders",
        "size_gb": 4.9,
        "gated": False,
    },
]


def check_existing() -> list[dict]:
    """Check which models already exist."""
    missing = []
    for m in MODELS:
        dest = m["dest"] / m["filename"]
        if dest.exists():
            size_gb = dest.stat().st_size / (1024**3)
            print(f"  [OK] {m['name']}: {dest} ({size_gb:.1f} GB)")
        else:
            missing.append(m)
            print(f"  [--] {m['name']}: NOT FOUND ({m['size_gb']:.1f} GB needed)")
    return missing


def download_model(model: dict) -> bool:
    """Download a single model."""
    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        print("ERROR: huggingface_hub not installed. Run: pip install huggingface_hub")
        return False

    model["dest"].mkdir(parents=True, exist_ok=True)

    repo = model["repo"]
    filename = model["filename"]

    # Try primary source first
    if model.get("gated"):
        print(f"\n  Primary source is gated. Trying alternative...")
        if model.get("alt_repo"):
            repo = model["alt_repo"]
            filename = model["alt_filename"]
        else:
            print(f"  No alternative source. Please download manually:")
            print(f"  https://huggingface.co/{model['repo']}")
            return False

    print(f"\n  Downloading {model['name']} from {repo}...")
    print(f"  This may take a while ({model['size_gb']:.1f} GB)")

    try:
        path = hf_hub_download(
            repo_id=repo,
            filename=filename,
            local_dir=str(model["dest"]),
        )
        print(f"  Downloaded: {path}")
        return True
    except Exception as e:
        print(f"  Error: {e}")
        if model.get("alt_repo") and repo != model["alt_repo"]:
            print(f"  Trying alternative: {model['alt_repo']}")
            try:
                path = hf_hub_download(
                    repo_id=model["alt_repo"],
                    filename=model["alt_filename"],
                    local_dir=str(model["dest"]),
                )
                print(f"  Downloaded: {path}")
                return True
            except Exception as e2:
                print(f"  Alternative also failed: {e2}")
        return False


def main() -> int:
    print("=== ComfyUI Model Downloader ===\n")
    print(f"Target directory: {COMFYUI_MODELS}\n")

    print("Checking existing models:")
    missing = check_existing()

    if not missing:
        print("\nAll models already downloaded!")
        return 0

    print(f"\n{len(missing)} model(s) to download:")
    for m in missing:
        print(f"  - {m['name']} ({m['size_gb']:.1f} GB)")

    confirm = input("\nProceed? [y/N] ").strip().lower()
    if confirm != "y":
        print("Cancelled.")
        return 1

    success = 0
    for m in missing:
        if download_model(m):
            success += 1

    print(f"\n=== Done: {success}/{len(missing)} models downloaded ===")
    if success < len(missing):
        print("Some models failed. Download manually from:")
        for m in missing:
            dest = m["dest"] / m["filename"]
            if not dest.exists():
                print(f"  {m['name']}: https://huggingface.co/{m['repo']}")
        return 1

    print("\nStart ComfyUI with:")
    print("  python D:\\AI\\ComfyUI\\main.py --listen 0.0.0.0 --port 8188 --force-fp16")
    return 0


if __name__ == "__main__":
    sys.exit(main())

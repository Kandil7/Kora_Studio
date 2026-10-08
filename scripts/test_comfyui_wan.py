"""Quick test: generate a Wan 2.2 video via the Kora WanVideoEngine.

Requires ComfyUI running (default http://127.0.0.1:8188) with the Wan 2.2
TI2V 5B model, umt5 text encoder and wan2.2 VAE installed.

Override defaults with environment variables, e.g.:
    WAN_TEST_WIDTH=384 WAN_TEST_HEIGHT=384 WAN_TEST_FRAMES=17 WAN_TEST_STEPS=6
Set WAN_TEST_IMAGE=<path> to test image-to-video (I2V) mode.
"""

from __future__ import annotations

import os
from pathlib import Path

from kora.engines.wan_video import (
    VideoGenConfig,
    VideoGenMode,
    VideoGenRequest,
    WanVideoEngine,
)

COMFYUI_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188")


def main() -> int:
    input_image = os.environ.get("WAN_TEST_IMAGE")
    request = VideoGenRequest(
        id=os.environ.get("WAN_TEST_ID", "kora_wan_test"),
        prompt=os.environ.get(
            "WAN_TEST_PROMPT",
            "A beautiful sunset over the pyramids of Giza, golden hour, "
            "cinematic lighting, slow camera pan, highly detailed",
        ),
        negative_prompt="blurry, low quality, distorted, static, watermark, text",
        mode=VideoGenMode.IMAGE_TO_VIDEO if input_image else VideoGenMode.TEXT_TO_VIDEO,
        input_image=input_image,
        width=int(os.environ.get("WAN_TEST_WIDTH", "832")),
        height=int(os.environ.get("WAN_TEST_HEIGHT", "480")),
        num_frames=int(os.environ.get("WAN_TEST_FRAMES", "41")),
        num_inference_steps=int(os.environ.get("WAN_TEST_STEPS", "30")),
        cfg_scale=float(os.environ.get("WAN_TEST_CFG", "5.0")),
        seed=int(os.environ.get("WAN_TEST_SEED", "42")),
        fps=int(os.environ.get("WAN_TEST_FPS", "24")),
    )
    output_dir = Path(os.environ.get("WAN_TEST_OUT", "outputs/wan_tests"))
    request.output_path = str(output_dir / f"{request.id}.mp4")

    engine = WanVideoEngine(config=VideoGenConfig(comfyui_url=COMFYUI_URL))

    if not engine.check_health():
        print(f"ComfyUI not reachable or Wan 2.2 nodes not loaded at {COMFYUI_URL}")
        return 1

    mode_label = "I2V" if input_image else "T2V"
    print(
        f"Generating {request.num_frames} frames at "
        f"{request.width}x{request.height} ({request.num_inference_steps} steps, {mode_label})..."
    )
    result = engine.generate_video(request)
    if not result.success:
        print(f"FAILED: {result.error}")
        return 1

    print(
        f"SUCCESS: {result.output_path}  "
        f"({result.duration_seconds:.2f}s video, took {result.generation_time:.1f}s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

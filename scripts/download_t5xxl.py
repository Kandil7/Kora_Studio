"""Resumable T5XXL FP8 download script."""

import requests
import os

URL = "https://huggingface.co/comfyanonymous/flux_text_encoders/resolve/main/t5xxl_fp8_e4m3fn.safetensors"
OUTPUT = "D:/AI/ComfyUI/models/text_encoders/t5xxl_fp8_e4m3fn.safetensors"
CHUNK_SIZE = 4 * 1024 * 1024  # 4MB chunks


def download():
    existing = os.path.getsize(OUTPUT) if os.path.exists(OUTPUT) else 0
    headers = {}
    if existing > 0:
        headers["Range"] = f"bytes={existing}-"
        print(f"Resuming from {existing / 1e9:.2f} GB...")

    r = requests.get(URL, headers=headers, stream=True, timeout=(30, 120))

    if r.status_code == 416:
        print("File already complete!")
        return

    if existing > 0 and r.status_code == 206:
        total = existing + int(r.headers.get("content-length", 0))
        mode = "ab"
    else:
        total = int(r.headers.get("content-length", 0))
        mode = "wb"
        existing = 0

    downloaded = existing
    print(f"Total: {total / 1e9:.2f} GB")

    with open(OUTPUT, mode) as f:
        for chunk in r.iter_content(chunk_size=CHUNK_SIZE):
            if chunk:
                f.write(chunk)
                downloaded += len(chunk)
                pct = (downloaded / total * 100) if total else 0
                print(
                    f"\r{downloaded / 1e9:.2f} / {total / 1e9:.2f} GB ({pct:.1f}%)",
                    end="",
                    flush=True,
                )

    print(f"\nDone! Saved to {OUTPUT}")


if __name__ == "__main__":
    download()

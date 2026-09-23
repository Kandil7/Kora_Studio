"""Generate TTS audio for Episode 1 dialogue using NAMAA TTS.

Uses NamaaTTSEngine (Chatterbox Multilingual TTS) for Egyptian dialect.
Falls back to edge-tts if NAMAA is unavailable.
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

from kora.engines.tts import NamaaTTSEngine, EdgeTTSEngine, TTSConfig, TTSProvider

EPISODE_PATH = Path("ALAM_EL_KORA/EPISODES/S01/E01_beginning.yaml")
OUTPUT_DIR = Path("output/assets/audio")

# Character voice mapping for edge-tts fallback
EDGE_TTS_VOICES = {
    "hamza": "ar-EG-ShakirNeural",
    "ragheb_tayeb": "ar-EG-ShakirNeural",
    "hossam": "ar-SA-HamedNeural",
    "abu_salah": "ar-EG-ShakirNeural",
}


def get_audio_duration(audio_path: Path) -> float:
    """Get audio duration in seconds using ffprobe."""
    import json
    import subprocess

    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(audio_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        data = json.loads(result.stdout)
        return float(data["format"]["duration"])
    return 5.0


def generate_episode_audio_namma() -> None:
    """Generate TTS audio for all dialogue in Episode 1 using NAMAA."""
    with open(EPISODE_PATH, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Try NAMAA first, but skip if torch version is incompatible
    use_namaa = True
    try:
        import torch
        from packaging.version import Version

        if Version(torch.__version__) > Version("2.6.0"):
            print(
                f"Skipping NAMAA TTS: torch {torch.__version__} incompatible "
                f"with chatterbox-tts 0.1.7 (needs torch==2.6.0). Using edge-tts."
            )
            use_namaa = False
            engine = EdgeTTSEngine()
        else:
            engine = NamaaTTSEngine(device="cuda")
            print("Using NAMAA TTS (Chatterbox Multilingual)")
    except ImportError:
        print("NAMAA TTS unavailable (packaging not installed), trying anyway...")
        try:
            engine = NamaaTTSEngine(device="cuda")
            print("Using NAMAA TTS (Chatterbox Multilingual)")
        except Exception as e:
            print(f"NAMAA TTS unavailable ({e}), falling back to edge-tts")
            use_namaa = False
            engine = EdgeTTSEngine()
    except Exception as e:
        print(f"NAMAA TTS unavailable ({e}), falling back to edge-tts")
        use_namaa = False
        engine = EdgeTTSEngine()

    count = 0
    failed = []

    for scene in data["episode"]["scenes"]:
        for shot in scene["shots"]:
            dlg = shot["dialogue"]
            char_id = dlg["character_id"]
            text = dlg["text_ar"]
            shot_id = shot["id"]

            filename = f"{shot_id}_{char_id}.mp3"
            filepath = OUTPUT_DIR / filename

            if filepath.exists():
                print(f"Skip (exists): {filename}")
                count += 1
                continue

            print(f"Generating: {filename}...")

            try:
                if use_namaa:
                    config = TTSConfig(provider=TTSProvider.NAMAA, language="ar")
                    engine.synthesize(text, config, filepath)
                else:
                    voice = EDGE_TTS_VOICES.get(char_id, "ar-EG-ShakirNeural")
                    config = TTSConfig(provider=TTSProvider.EDGE_TTS, speaker=voice, language="ar")
                    engine.synthesize(text, config, filepath)

                duration = get_audio_duration(filepath)
                count += 1
                print(f"  OK: {filepath.name} ({duration:.1f}s)")
            except Exception as e:
                print(f"  FAIL: {e}")
                failed.append(filename)

    print(f"\nDONE: {count} audio files in {OUTPUT_DIR}")
    if failed:
        print(f"FAILED: {len(failed)}: {', '.join(failed)}")


if __name__ == "__main__":
    generate_episode_audio_namma()

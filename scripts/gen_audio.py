"""Generate episode audio using edge-tts (fallback until NAMAA model downloads)."""

import asyncio
import edge_tts
import yaml
from pathlib import Path

VOICE_MAP = {
    "hamza": "ar-EG-ShakirNeural",
    "ragheb_tayeb": "ar-EG-ShakirNeural",
    "hossam": "ar-SA-HamedNeural",
    "abu_salah": "ar-EG-ShakirNeural",
}


async def main():
    with open("ALAM_EL_KORA/EPISODES/S01/E01_beginning.yaml", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    output_dir = Path("output/assets/audio")
    output_dir.mkdir(parents=True, exist_ok=True)

    for scene in data["episode"]["scenes"]:
        for shot in scene["shots"]:
            dlg = shot["dialogue"]
            char_id = dlg["character_id"]
            text = dlg["text_ar"]
            voice = VOICE_MAP.get(char_id, "ar-EG-ShakirNeural")
            shot_id = shot["id"]
            filename = f"{shot_id}_{char_id}.mp3"
            filepath = output_dir / filename

            if filepath.exists():
                print(f"Skip: {filename}")
                continue

            for attempt in range(3):
                try:
                    c = edge_tts.Communicate(text, voice)
                    await c.save(str(filepath))
                    print(f"OK: {filename}")
                    break
                except Exception as e:
                    if attempt < 2:
                        await asyncio.sleep(2)
                    else:
                        print(f"FAIL: {filename}: {e}")

            await asyncio.sleep(0.3)

    print("DONE")


asyncio.run(main())

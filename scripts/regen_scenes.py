"""Regenerate all scene stills for Episode 1."""

from kora.engines.visual import ComfyUIVisualEngine
from pathlib import Path
import yaml

engine = ComfyUIVisualEngine(base_url="http://127.0.0.1:8188")

with open("ALAM_EL_KORA/EPISODES/S01/E01_beginning.yaml", encoding="utf-8") as f:
    data = yaml.safe_load(f)

ep = data["episode"]
output_dir = Path("output/assets/scenes")
total = 0

for scene in ep["scenes"]:
    for shot in scene["shots"]:
        result = engine.generate_scene_still(
            scene_description=shot["description"],
            characters=shot["characters"],
            environment=scene["location"],
            lighting=scene["lighting"],
            time_of_day=scene["time"],
            universe=ep["universe"],
            composition=shot["type"],
            output_dir=output_dir / scene["id"],
            filename_prefix=shot["id"],
        )
        status = "OK" if result.success else "FAIL"
        shot_id = shot["id"]
        print(f"[{status}] {shot_id}")
        if result.success:
            total += 1

print(f"DONE: {total} scene stills")

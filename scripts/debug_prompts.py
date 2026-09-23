"""Debug script to check generated prompts and identify content issues."""

import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from kora.engines.prompt_engine import PromptEngine
import yaml

engine = PromptEngine()

print("=" * 80)
print("CHARACTER KEYFRAME PROMPTS")
print("=" * 80)

for char_id in ["hamza", "ragheb_tayeb", "hossam", "abu_salah"]:
    char = engine.get_character(char_id)
    print(f"\n--- {char_id} ---")
    print(f"  Name (EN): {char.name_en}")
    print(f"  Name (AR): {char.name_ar}")
    print(f"  Role: {char.role}")
    print(f"  Art Style: {char.art_style}")
    print(f"  Character Model: {char.character_model}")
    print(f"  Appearance: {char.appearance}")

    prompt = engine.generate_keyframe_prompt(char_id)
    print(f"  Generated Prompt ({len(prompt)} chars):")
    print(f"    {prompt}")

print("\n" + "=" * 80)
print("SCENE PROMPTS (First 3 scenes)")
print("=" * 80)

with open("ALAM_EL_KORA/EPISODES/S01/E01_beginning.yaml", encoding="utf-8") as f:
    data = yaml.safe_load(f)

for scene in data["episode"]["scenes"][:3]:
    print(f"\n--- {scene['id']}: {scene['name']} ---")
    print(f"  Location: {scene['location']}")
    print(f"  Lighting: {scene['lighting']}")
    print(f"  Time: {scene['time']}")

    for shot in scene["shots"]:
        prompt = engine.generate_scene_prompt(
            scene_description=shot["description"],
            characters=shot["characters"],
            environment=scene.get("location", "stadium"),
            lighting=scene.get("lighting", "stadium"),
            time_of_day=scene.get("time", "evening"),
        )
        print(f"\n  Shot {shot['id']}:")
        print(f"    Description: {shot['description']}")
        print(f"    Characters: {shot['characters']}")
        print(f"    Prompt ({len(prompt)} chars): {prompt[:300]}...")

print("\n" + "=" * 80)
print("EXPRESSION PROMPTS (hamza)")
print("=" * 80)

prompts = engine.generate_expression_prompts("hamza")
for expr, prompt in prompts.items():
    print(f"\n  {expr}: {prompt[:200]}...")

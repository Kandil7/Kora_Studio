"""Test the new short prompt generation."""

import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from kora.engines.prompt_engine import PromptEngine
import yaml

engine = PromptEngine()

print("=== KEYFRAME PROMPTS ===")
for char_id in ["hamza", "ragheb_tayeb", "hossam", "abu_salah"]:
    prompt = engine.generate_keyframe_prompt(char_id)
    print(f"{char_id} ({len(prompt)} chars, ~{len(prompt) // 4} tokens):")
    print(f"  {prompt}")
    print()

print("=== EXPRESSION PROMPTS (hamza) ===")
prompts = engine.generate_expression_prompts("hamza")
for expr, p in prompts.items():
    print(f"{expr} ({len(p)} chars): {p}")
print()

print("=== SCENE PROMPTS ===")
with open("ALAM_EL_KORA/EPISODES/S01/E01_beginning.yaml", encoding="utf-8") as f:
    data = yaml.safe_load(f)

for scene in data["episode"]["scenes"][:4]:
    for shot in scene["shots"][:1]:
        prompt = engine.generate_scene_prompt(
            scene_description=shot["description"],
            characters=shot["characters"],
            environment=scene["location"],
            lighting=scene["lighting"],
        )
        print(f"{scene['id']}/{shot['id']} ({len(prompt)} chars):")
        print(f"  {prompt}")
        print()

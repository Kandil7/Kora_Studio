"""Generate character keyframes using PromptEngine + ComfyUI.

Usage:
    python scripts/generate_keyframes.py                     # All4 launch characters
    python scripts/generate_keyframes.py --character hamza   # Single character
    python scripts/generate_keyframes.py --expressions       # Expression sheets
    python scripts/generate_keyframes.py --episode           # Full episode stills
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from kora.engines.prompt_engine import PromptEngine
from kora.engines.visual import ComfyUIVisualEngine

LAUNCH_CHARACTERS = ["hamza", "ragheb_tayeb", "hossam", "abu_salah"]

DEFAULT_EXPRESSIONS = ["neutral", "happy", "angry", "nervous", "determined", "shocked"]


def check_comfyui(engine: ComfyUIVisualEngine) -> bool:
    """Check if ComfyUI is reachable."""
    try:
        import httpx

        r = httpx.get(f"{engine._base_url}/system_stats", timeout=5.0)
        return r.status_code == 200
    except Exception:
        return False


def generate_keyframes(
    engine: ComfyUIVisualEngine,
    characters: list[str],
    expression: str = "neutral",
    output_dir: Path = Path("output/assets/characters"),
) -> dict[str, bool]:
    """Generate keyframes for multiple characters."""
    results = {}

    for char_id in characters:
        print(f"\n{'=' * 60}")
        print(f"Generating keyframe for: {char_id} (expression: {expression})")
        print(f"{'=' * 60}")

        char_output = output_dir / char_id
        result = engine.generate_keyframe(
            character_id=char_id,
            expression=expression,
            output_dir=char_output,
        )

        if result.success:
            print(f"  [OK] Generated: {result.output_path}")
            print(f"  Time: {result.generation_time:.1f}s")
            results[char_id] = True
        else:
            print(f"  [FAIL] Failed: {result.error}")
            results[char_id] = False

    return results


def generate_expression_sheets(
    engine: ComfyUIVisualEngine,
    characters: list[str],
    expressions: list[str] | None = None,
    output_dir: Path = Path("output/assets/characters"),
) -> dict[str, dict[str, bool]]:
    """Generate expression sheets for multiple characters."""
    if expressions is None:
        expressions = DEFAULT_EXPRESSIONS

    results = {}

    for char_id in characters:
        print(f"\n{'=' * 60}")
        print(f"Generating expression sheet for: {char_id}")
        print(f"  Expressions: {', '.join(expressions)}")
        print(f"{'=' * 60}")

        char_output = output_dir / char_id / "expressions"
        char_results = engine.generate_expression_sheet(
            character_id=char_id,
            expressions=expressions,
            output_dir=char_output,
        )

        results[char_id] = {}
        for expr, result in zip(expressions, char_results):
            if result.success:
                print(f"  [OK] {expr}: {result.output_path}")
                results[char_id][expr] = True
            else:
                print(f"  [FAIL] {expr}: {result.error}")
                results[char_id][expr] = False

    return results


def generate_episode_stills(
    engine: ComfyUIVisualEngine,
    episode_path: Path,
    output_dir: Path = Path("output/assets/scenes"),
) -> dict[str, bool]:
    """Generate scene stills for an episode."""
    import yaml

    with open(episode_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    episode = data.get("episode", {})
    scenes = episode.get("scenes", [])
    results = {}

    for scene in scenes:
        scene_id = scene.get("id", "unknown")
        scene_desc_en = scene.get("description_en", "")
        location = scene.get("location", "stadium")
        time_of_day = scene.get("time", "evening")
        lighting = scene.get("lighting", "stadium")

        for shot in scene.get("shots", []):
            shot_id = shot.get("id", "unknown")
            shot_desc = shot.get("description", "")
            characters = shot.get("characters", [])

            print(f"\n{'=' * 60}")
            print(f"Generating: {scene_id} / {shot_id}")
            print(f"  {shot_desc}")
            print(f"{'=' * 60}")

            scene_output = output_dir / scene_id
            result = engine.generate_scene_still(
                scene_description=shot_desc,
                characters=characters,
                environment=location,
                lighting=lighting,
                time_of_day=time_of_day,
                universe=episode.get("universe", "prime"),
                composition=shot.get("type", "medium_shot"),
                output_dir=scene_output,
                filename_prefix=shot_id,
            )

            if result.success:
                print(f"  [OK] Generated: {result.output_path}")
                print(f"  Time: {result.generation_time:.1f}s")
                results[shot_id] = True
            else:
                print(f"  [FAIL] Failed: {result.error}")
                results[shot_id] = False

    return results


def print_summary(results: dict, title: str) -> None:
    """Print generation summary."""
    print(f"\n{'=' * 60}")
    print(f"SUMMARY: {title}")
    print(f"{'=' * 60}")

    total = len(results)
    success = sum(
        1 for v in results.values() if v is True or (isinstance(v, dict) and all(v.values()))
    )

    for key, value in results.items():
        if isinstance(value, dict):
            status = "[OK]" if all(value.values()) else "[FAIL]"
            print(f"  {status} {key}: {sum(value.values())}/{len(value)} expressions")
        else:
            status = "[OK]" if value else "[FAIL]"
            print(f"  {status} {key}")

    print(f"\nTotal: {success}/{total} successful")


def main():
    parser = argparse.ArgumentParser(
        description="Generate character keyframes and expression sheets"
    )
    parser.add_argument("--character", "-c", type=str, help="Single character ID to generate")
    parser.add_argument("--all", action="store_true", help="Generate all4 launch characters")
    parser.add_argument(
        "--expressions", "-e", action="store_true", help="Generate expression sheets"
    )
    parser.add_argument("--episode", action="store_true", help="Generate episode scene stills")
    parser.add_argument(
        "--episode-path", type=str, default="ALAM_EL_KORA/EPISODES/S01/E01_beginning.yaml"
    )
    parser.add_argument("--output", "-o", type=str, default="output/assets")
    parser.add_argument("--comfyui-url", type=str, default="http://127.0.0.1:8188")
    parser.add_argument("--steps", type=int, default=20)
    parser.add_argument("--guidance", type=float, default=3.5)

    args = parser.parse_args()

    # Initialize engine
    engine = ComfyUIVisualEngine(base_url=args.comfyui_url)

    # Check ComfyUI
    print("Checking ComfyUI connection...")
    if not check_comfyui(engine):
        print("ERROR: ComfyUI not reachable at", args.comfyui_url)
        print("Please start ComfyUI first: python main.py --listen 0.0.0.0")
        sys.exit(1)
    print("[OK] ComfyUI is running")

    output_dir = Path(args.output)

    # Determine which characters to process
    if args.character:
        characters = [args.character]
    else:
        characters = LAUNCH_CHARACTERS

    # Generate keyframes
    if not args.expressions and not args.episode:
        print(f"\nGenerating keyframes for: {', '.join(characters)}")
        results = generate_keyframes(engine, characters, output_dir=output_dir)
        print_summary(results, "Character Keyframes")

    # Generate expression sheets
    if args.expressions:
        print(f"\nGenerating expression sheets for: {', '.join(characters)}")
        results = generate_expression_sheets(engine, characters, output_dir=output_dir)
        print_summary(results, "Expression Sheets")

    # Generate episode stills
    if args.episode:
        episode_path = Path(args.episode_path)
        if not episode_path.exists():
            print(f"ERROR: Episode file not found: {episode_path}")
            sys.exit(1)
        print(f"\nGenerating episode stills from: {episode_path}")
        results = generate_episode_stills(engine, episode_path, output_dir=output_dir / "scenes")
        print_summary(results, "Episode Scene Stills")

    print("\n[OK] Generation complete!")


if __name__ == "__main__":
    main()

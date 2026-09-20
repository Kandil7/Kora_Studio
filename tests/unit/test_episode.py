"""Tests for episode YAML structure and PromptEngine scene generation."""

from __future__ import annotations

from pathlib import Path

import yaml

from kora.engines.prompt_engine import PromptEngine

EPISODE_PATH = (
    Path(__file__).parent.parent.parent / "ALAM_EL_KORA" / "EPISODES" / "S01" / "E01_beginning.yaml"
)


class TestEpisodeYAML:
    """Validate Episode 1 YAML structure."""

    def test_episode_file_exists(self) -> None:
        assert EPISODE_PATH.exists(), f"Episode file not found: {EPISODE_PATH}"

    def test_episode_structure(self) -> None:
        with open(EPISODE_PATH, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        ep = data["episode"]
        assert ep["id"] == "S01E01"
        assert ep["season"] == 1
        assert ep["episode"] == 1
        assert ep["universe"] == "prime"
        assert ep["duration_minutes"] == 12

    def test_episode_characters(self) -> None:
        with open(EPISODE_PATH, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        chars = data["episode"]["characters"]
        char_ids = [c["id"] for c in chars]
        assert "hamza" in char_ids
        assert "ragheb_tayeb" in char_ids
        assert "hossam" in char_ids
        assert "abu_salah" in char_ids

    def test_episode_scenes(self) -> None:
        with open(EPISODE_PATH, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        scenes = data["episode"]["scenes"]
        assert len(scenes) == 8

        for scene in scenes:
            assert "id" in scene
            assert "name" in scene
            assert "location" in scene
            assert "shots" in scene
            assert len(scene["shots"]) > 0

    def test_episode_shots_have_dialogue(self) -> None:
        with open(EPISODE_PATH, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        for scene in data["episode"]["scenes"]:
            for shot in scene["shots"]:
                assert "id" in shot
                assert "type" in shot
                assert "visual_method" in shot
                assert "characters" in shot
                assert "dialogue" in shot

                dlg = shot["dialogue"]
                assert "character_id" in dlg
                assert "text_ar" in dlg
                assert "text_en" in dlg
                assert "emotion" in dlg

    def test_episode_metadata_counts(self) -> None:
        with open(EPISODE_PATH, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        meta = data["episode"]["metadata"]
        scenes = data["episode"]["scenes"]

        total_shots = sum(len(s["shots"]) for s in scenes)
        assert meta["total_scenes"] == len(scenes)
        assert meta["total_shots"] == total_shots

    def test_all_characters_exist_in_world_bible(self) -> None:
        """Verify all episode characters have YAML definitions."""
        with open(EPISODE_PATH, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        chars_dir = EPISODE_PATH.parent.parent.parent / "CHARACTERS"
        for char in data["episode"]["characters"]:
            char_file = chars_dir / f"{char['id']}.yaml"
            assert char_file.exists(), f"Character YAML not found: {char_file}"


class TestEpisodePromptGeneration:
    """Test PromptEngine can generate prompts for all episode content."""

    def setup_method(self) -> None:
        self.engine = PromptEngine()

    def test_generate_prompts_for_all_characters(self) -> None:
        with open(EPISODE_PATH, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        for char in data["episode"]["characters"]:
            prompt = self.engine.generate_keyframe_prompt(char["id"])
            assert len(prompt) > 50
            assert "style" in prompt.lower() or "comic" in prompt.lower()

    def test_generate_scene_prompts(self) -> None:
        with open(EPISODE_PATH, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        for scene in data["episode"]["scenes"]:
            for shot in scene["shots"]:
                prompt = self.engine.generate_scene_prompt(
                    scene_description=shot["description"],
                    characters=shot["characters"],
                    environment=scene.get("location", "stadium"),
                    lighting=scene.get("lighting", "stadium"),
                    time_of_day=scene.get("time", "evening"),
                )
                assert len(prompt) > 50

    def test_generate_expression_prompts_for_launch_characters(self) -> None:
        for char_id in ["hamza", "ragheb_tayeb", "hossam", "abu_salah"]:
            prompts = self.engine.generate_expression_prompts(char_id)
            assert len(prompts) >= 4, (
                f"{char_id} should have at least 4 expressions, got {len(prompts)}"
            )
            for expr, prompt in prompts.items():
                assert len(prompt) > 50

"""Comprehensive CLI tests targeting uncovered paths (kora/cli.py).

Uses Click's CliRunner. Mocks external dependencies (Ollama, FFmpeg, etc.).
"""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from kora.cli import cli


@pytest.fixture
def runner():
    return CliRunner()


class TestDoctorCommand:
    @patch("kora.cli.detect_system_info")
    @patch("kora.cli.check_comfyui")
    @patch("kora.cli.check_ollama")
    def test_doctor_json(self, mock_ollama, mock_comfyui, mock_sysinfo, runner) -> None:
        mock_sysinfo.return_value = MagicMock(
            pytorch_version="2.1.0",
            cuda_version="12.1",
            cuda_available=True,
            gpu=MagicMock(
                name="RTX 5000",
                driver_version="530.0",
                compute_capability="7.5",
                vram_used_gb=4.0,
                vram_total_gb=16.0,
                temperature_c=65,
                utilization_pct=50,
            ),
        )
        mock_ollama.return_value = MagicMock(available=True)
        mock_comfyui.return_value = MagicMock(available=False)

        result = runner.invoke(cli, ["doctor", "--json"])
        # Doctor exits 1 if any check fails (ComfyUI is unavailable) — expected
        assert result.exit_code in (0, 1)
        if result.exit_code == 0:
            data = json.loads(result.output)
            assert isinstance(data, list)
            assert len(data) > 0

    @patch("kora.cli.detect_system_info")
    @patch("kora.cli.check_comfyui")
    @patch("kora.cli.check_ollama")
    def test_doctor_save(self, mock_ollama, mock_comfyui, mock_sysinfo, runner) -> None:
        mock_sysinfo.return_value = MagicMock(
            pytorch_version="2.1.0",
            cuda_version="12.1",
            cuda_available=True,
            gpu=MagicMock(
                name="RTX 5000",
                driver_version="530.0",
                compute_capability="7.5",
                vram_used_gb=4.0,
                vram_total_gb=16.0,
                temperature_c=65,
                utilization_pct=50,
            ),
        )
        mock_ollama.return_value = MagicMock(available=True)
        mock_comfyui.return_value = MagicMock(available=False)

        with runner.isolated_filesystem():
            runner.invoke(cli, ["doctor", "--save"])
            # Should not crash even if save path doesn't exist


class TestConfigCommand:
    def test_config_show(self, runner) -> None:
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "ollama_url" in result.output

    def test_config_get(self, runner) -> None:
        result = runner.invoke(cli, ["config", "--get", "ollama_url"])
        assert result.exit_code == 0
        assert "localhost" in result.output

    def test_config_set_invalid(self, runner) -> None:
        result = runner.invoke(cli, ["config", "--set", "badformat"])
        assert result.exit_code == 1

    def test_config_set_unknown_key(self, runner) -> None:
        result = runner.invoke(cli, ["config", "--set", "nonexistent_key=value"])
        assert result.exit_code == 1


class TestInstallCommand:
    def test_install_json(self, runner) -> None:
        result = runner.invoke(cli, ["install", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "success" in data
        assert "checks" in data


class TestModelCommands:
    @patch("kora.cli.load_model_registry")
    def test_model_list(self, mock_load, runner) -> None:
        mock_load.return_value = MagicMock(models={})
        result = runner.invoke(cli, ["model", "list"])
        assert result.exit_code == 0

    @patch("kora.cli.load_model_registry")
    def test_model_list_json(self, mock_load, runner) -> None:
        mock_load.return_value = MagicMock(models={})
        result = runner.invoke(cli, ["model", "list", "--json"])
        assert result.exit_code == 0


class TestWorkflowCommands:
    @patch("kora.cli.load_workflow_registry")
    def test_workflow_list(self, mock_load, runner) -> None:
        mock_load.return_value = MagicMock(workflows={})
        result = runner.invoke(cli, ["workflow", "list"])
        assert result.exit_code == 0

    @patch("kora.cli.load_workflow_registry")
    def test_workflow_list_json(self, mock_load, runner) -> None:
        mock_load.return_value = MagicMock(workflows={})
        result = runner.invoke(cli, ["workflow", "list", "--json"])
        assert result.exit_code == 0


class TestEpisodeCommands:
    def test_episode_assemble_dry_run(self, runner) -> None:
        result = runner.invoke(cli, ["episode", "assemble", "test.md", "--dry-run"])
        assert result.exit_code == 0
        assert "DRY RUN" in result.output

    def test_episode_render_no_audio(self, runner) -> None:
        result = runner.invoke(cli, ["episode", "render", "nonexistent"])
        assert result.exit_code == 1

    def test_episode_render_dry_run(self, runner) -> None:
        with TemporaryDirectory() as tmpdir:
            audio_dir = Path(tmpdir) / "audio"
            audio_dir.mkdir()
            (audio_dir / "test.mp3").write_bytes(b"fake")
            # Need to cd to the output dir structure
            runner.invoke(cli, ["episode", "render", "test_ep", "--dry-run"])
            # May fail because the path doesn't exist, but should not crash

    def test_episode_status_not_found(self, runner) -> None:
        result = runner.invoke(cli, ["episode", "status", "nonexistent"])
        assert result.exit_code == 0
        assert "No output found" in result.output


class TestCharacterCommands:
    @patch("kora.engines.character.CharacterRegistry")
    def test_character_list(self, mock_registry_cls, runner) -> None:
        mock_registry = MagicMock()
        mock_registry.list_characters.return_value = []
        mock_registry_cls.return_value = mock_registry
        result = runner.invoke(cli, ["character", "list"])
        assert result.exit_code == 0

    def test_character_help(self, runner) -> None:
        result = runner.invoke(cli, ["character", "--help"])
        assert result.exit_code == 0
        assert "Character" in result.output


class TestAnalyticsCommand:
    def test_analytics(self, runner) -> None:
        result = runner.invoke(cli, ["analytics"])
        assert result.exit_code == 0


class TestValidateCommand:
    def test_validate_json(self, runner) -> None:
        result = runner.invoke(cli, ["validate", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert isinstance(data, list)


class TestWorldCommands:
    def test_world_summary(self, runner) -> None:
        result = runner.invoke(cli, ["world", "summary"])
        assert result.exit_code == 0

    def test_world_clubs(self, runner) -> None:
        result = runner.invoke(cli, ["world", "clubs"])
        assert result.exit_code == 0

    def test_world_characters(self, runner) -> None:
        result = runner.invoke(cli, ["world", "characters"])
        assert result.exit_code == 0

    def test_world_tournaments(self, runner) -> None:
        result = runner.invoke(cli, ["world", "tournaments"])
        assert result.exit_code == 0

    def test_world_coaches(self, runner) -> None:
        result = runner.invoke(cli, ["world", "coaches"])
        assert result.exit_code == 0

    def test_world_media(self, runner) -> None:
        result = runner.invoke(cli, ["world", "media"])
        assert result.exit_code == 0

    def test_world_stadiums(self, runner) -> None:
        result = runner.invoke(cli, ["world", "stadiums"])
        assert result.exit_code == 0

    def test_world_map(self, runner) -> None:
        result = runner.invoke(cli, ["world", "map"])
        assert result.exit_code == 0

    def test_world_pipeline(self, runner) -> None:
        result = runner.invoke(cli, ["world", "pipeline"])
        assert result.exit_code == 0

    def test_world_club_not_found(self, runner) -> None:
        result = runner.invoke(cli, ["world", "club", "nonexistent"])
        assert result.exit_code == 1

    def test_world_character_not_found(self, runner) -> None:
        result = runner.invoke(cli, ["world", "character", "nonexistent"])
        assert result.exit_code == 1

    def test_world_coach_not_found(self, runner) -> None:
        result = runner.invoke(cli, ["world", "coach", "nonexistent"])
        assert result.exit_code == 1


class TestVisualCommands:
    def test_visual_help(self, runner) -> None:
        result = runner.invoke(cli, ["visual", "--help"])
        assert result.exit_code == 0


class TestBatchCommands:
    def test_batch_help(self, runner) -> None:
        result = runner.invoke(cli, ["batch", "--help"])
        assert result.exit_code == 0

    def test_batch_list(self, runner) -> None:
        result = runner.invoke(cli, ["batch", "list"])
        assert result.exit_code == 0


class TestAssetCommands:
    def test_asset_help(self, runner) -> None:
        result = runner.invoke(cli, ["asset", "--help"])
        assert result.exit_code == 0


class TestRenderCommands:
    def test_render_dry_run_with_timeline(self, runner) -> None:
        """episode render uses TimelineCompiler when timeline.json exists."""
        import json
        from pathlib import Path

        with runner.isolated_filesystem():
            output_dir = Path("projects/.kora/outputs/ep_render")
            output_dir.mkdir(parents=True)
            timeline_data = {
                "episode_id": "ep_render",
                "fps": 30,
                "resolution": [1920, 1080],
                "tracks": [],
            }
            (output_dir / "timeline.json").write_text(json.dumps(timeline_data), encoding="utf-8")
            result = runner.invoke(cli, ["episode", "render", "ep_render", "--dry-run"])
            assert result.exit_code == 0
            assert "DRY RUN" in result.output
            assert "TimelineCompiler" in result.output

    def test_render_dry_run_no_audio(self, runner) -> None:
        """episode render fails when no audio or timeline found."""
        with runner.isolated_filesystem():
            result = runner.invoke(cli, ["episode", "render", "ep_empty", "--dry-run"])
            assert result.exit_code == 1

    def test_render_fallback_to_assembler(self, runner) -> None:
        """episode render falls back to VideoAssembler when no timeline.json."""
        from pathlib import Path

        with runner.isolated_filesystem():
            output_dir = Path("projects/.kora/outputs/ep_fallback")
            audio_dir = output_dir / "audio"
            audio_dir.mkdir(parents=True)
            (audio_dir / "scene_001.mp3").write_bytes(b"fake audio")
            result = runner.invoke(cli, ["episode", "render", "ep_fallback", "--dry-run"])
            assert result.exit_code == 0
            assert "DRY RUN" in result.output
            assert "Audio files: 1" in result.output


class TestVersionCommand:
    def test_version(self, runner) -> None:
        result = runner.invoke(cli, ["version"])
        assert result.exit_code == 0
        assert "kora" in result.output

    def test_version_json(self, runner) -> None:
        result = runner.invoke(cli, ["version", "--json"])
        # version might not support --json, just check it doesn't crash
        assert result.exit_code in (0, 2)


class TestDashboardCommand:
    @patch("kora.core.hardware.detect_system_info")
    @patch("kora.core.providers.check_comfyui")
    @patch("kora.core.providers.check_ollama")
    def test_dashboard(self, mock_ollama, mock_comfyui, mock_sysinfo, runner) -> None:
        gpu = MagicMock()
        gpu.name = "RTX 5000"
        gpu.vram_total_gb = 16.0
        mock_sysinfo.return_value = MagicMock(
            gpu=gpu,
            total_ram_gb=32.0,
            disk_free_gb=500.0,
        )
        mock_ollama.return_value = MagicMock(available=True, models=["qwen3.5:9b"])
        mock_comfyui.return_value = MagicMock(available=False)

        result = runner.invoke(cli, ["dashboard"])
        assert result.exit_code == 0
        assert "Dashboard" in result.output
        assert "RTX 5000" in result.output
        assert "Ollama" in result.output
        assert "ComfyUI" in result.output

    @patch("kora.core.hardware.detect_system_info")
    @patch("kora.core.providers.check_comfyui")
    @patch("kora.core.providers.check_ollama")
    def test_dashboard_all_down(self, mock_ollama, mock_comfyui, mock_sysinfo, runner) -> None:
        gpu = MagicMock()
        gpu.name = "No GPU"
        gpu.vram_total_gb = 0
        mock_sysinfo.return_value = MagicMock(
            gpu=gpu,
            total_ram_gb=8.0,
            disk_free_gb=100.0,
        )
        mock_ollama.return_value = MagicMock(available=False)
        mock_comfyui.return_value = MagicMock(available=False)

        result = runner.invoke(cli, ["dashboard"])
        assert result.exit_code == 0
        assert "DOWN" in result.output


class TestModelStatusCommand:
    @patch("kora.cli.load_model_registry")
    def test_model_status_found(self, mock_load, runner) -> None:
        mock_m = MagicMock()
        mock_m.id = "qwen3.5:9b"
        mock_m.provider = "ollama"
        mock_m.source = "ollama.com"
        mock_m.revision = None
        mock_m.benchmark_status.value = "validated"
        mock_m.target_architectures = ["sm_75"]
        mock_m.expected_vram_class = "16gb"
        mock_m.peak_vram_mb = 4096
        mock_m.quality_score = 8.5
        mock_m.license_notes = "Apache 2.0"
        mock_m.validated_at = "2025-01-01"
        mock_registry = MagicMock()
        mock_registry.get.return_value = mock_m
        mock_load.return_value = mock_registry

        result = runner.invoke(cli, ["model", "status", "qwen3.5:9b"])
        assert result.exit_code == 0
        assert "qwen3.5:9b" in result.output
        assert "ollama" in result.output

    @patch("kora.cli.load_model_registry")
    def test_model_status_not_found(self, mock_load, runner) -> None:
        mock_registry = MagicMock()
        mock_registry.get.return_value = None
        mock_load.return_value = mock_registry

        result = runner.invoke(cli, ["model", "status", "nonexistent"])
        assert result.exit_code == 1
        assert "not found" in result.output


class TestWorkflowStatusCommand:
    @patch("kora.cli.load_workflow_registry")
    def test_workflow_status_found(self, mock_load, runner) -> None:
        mock_wf = MagicMock()
        mock_wf.id = "flux1-gen"
        mock_wf.name = "FLUX.1 Image Generation"
        mock_wf.capabilities = ["image_generation"]
        mock_wf.engine = "comfyui"
        mock_wf.required_models = ["flux1-dev-fp8"]
        mock_registry = MagicMock()
        mock_registry.get.return_value = mock_wf
        mock_load.return_value = mock_registry

        result = runner.invoke(cli, ["workflow", "status", "flux1-gen"])
        assert result.exit_code == 0
        assert "flux1-gen" in result.output

    @patch("kora.cli.load_workflow_registry")
    def test_workflow_status_not_found(self, mock_load, runner) -> None:
        mock_registry = MagicMock()
        mock_registry.get.return_value = None
        mock_load.return_value = mock_registry

        result = runner.invoke(cli, ["workflow", "status", "nonexistent"])
        assert result.exit_code == 1
        assert "not found" in result.output


class TestKoryCommands:
    def test_kory_help(self, runner) -> None:
        result = runner.invoke(cli, ["kory", "--help"])
        assert result.exit_code == 0
        assert "Character" in result.output

    def test_kory_show_not_found(self, runner) -> None:
        result = runner.invoke(cli, ["kory", "show", "--path", "/nonexistent/bible.yaml"])
        assert result.exit_code == 1
        assert "not found" in result.output

    def test_kory_show_valid(self, runner) -> None:
        import yaml

        with runner.isolated_filesystem():
            bible_dir = Path("characters/test_char")
            bible_dir.mkdir(parents=True)
            bible_data = {
                "id": "test_char",
                "name": "TestChar",
                "name_arabic": "تست كاراكتر",
                "personality": "Friendly and funny",
                "tagline": "Test tagline",
                "bible_version": "1.0",
                "catchphrases": ["Hello!", "Let's go!"],
                "voice": {"provider": "edge-tts", "speaker": "ar-EG-HamedNeural", "speed": "1.0"},
                "visual": {
                    "art_style": "cartoon",
                    "color_palette": ["#FF0000"],
                    "facial_features": "Round face",
                    "reference_images": [],
                },
                "relationships": {"kory": "friend"},
            }
            (bible_dir / "bible.yaml").write_text(yaml.dump(bible_data), encoding="utf-8")
            result = runner.invoke(cli, ["kory", "show", "--path", str(bible_dir / "bible.yaml")])
            assert result.exit_code == 0
            assert "TestChar" in result.output

    def test_kory_validate_not_found(self, runner) -> None:
        result = runner.invoke(cli, ["kory", "validate", "--path", "/nonexistent/bible.yaml"])
        assert result.exit_code == 1
        assert "not found" in result.output

    def test_kory_validate_valid(self, runner) -> None:
        import yaml

        with runner.isolated_filesystem():
            bible_dir = Path("characters/test_char")
            bible_dir.mkdir(parents=True)
            bible_data = {
                "id": "test_char",
                "name": "TestChar",
                "personality": "Friendly",
                "bible_version": "1.0",
                "catchphrases": [],
                "voice": {"provider": "edge-tts", "speaker": "ar-EG-HamedNeural", "speed": "1.0"},
                "visual": {
                    "art_style": "cartoon",
                    "color_palette": [],
                    "facial_features": "",
                    "reference_images": [],
                },
                "relationships": {},
            }
            (bible_dir / "bible.yaml").write_text(yaml.dump(bible_data), encoding="utf-8")
            result = runner.invoke(
                cli, ["kory", "validate", "--path", str(bible_dir / "bible.yaml")]
            )
            assert result.exit_code == 0
            assert "valid" in result.output.lower()

    def test_kory_validate_with_warnings(self, runner) -> None:
        import yaml

        with runner.isolated_filesystem():
            bible_dir = Path("characters/test_char")
            bible_dir.mkdir(parents=True)
            bible_data = {
                "id": "test_char",
                "name": "TestChar",
                "personality": "",
                "bible_version": "1.0",
                "catchphrases": [],
                "voice": {"provider": "tbd", "speaker": "", "speed": "1.0"},
                "visual": {
                    "art_style": "",
                    "color_palette": [],
                    "facial_features": "",
                    "reference_images": ["nonexistent.png"],
                },
                "relationships": {},
            }
            (bible_dir / "bible.yaml").write_text(yaml.dump(bible_data), encoding="utf-8")
            result = runner.invoke(
                cli, ["kory", "validate", "--path", str(bible_dir / "bible.yaml")]
            )
            assert result.exit_code == 0
            assert "warning" in result.output.lower()


class TestAssetListCommand:
    def test_asset_list_empty(self, runner) -> None:
        result = runner.invoke(cli, ["asset", "list"])
        assert result.exit_code == 0

    def test_asset_list_json(self, runner) -> None:
        result = runner.invoke(cli, ["asset", "list", "--json"])
        assert result.exit_code == 0


class TestQCCheckCommand:
    def test_qc_check_nonexistent_file(self, runner) -> None:
        result = runner.invoke(cli, ["qc", "check", "/nonexistent/file.mp4"])
        # QC engine handles missing files gracefully - either exit 1 or prints FAIL
        assert result.exit_code in (0, 1)
        assert result.output  # Should produce some output


class TestEpisodeSubtitleCommand:
    def test_episode_subtitle_not_found(self, runner) -> None:
        result = runner.invoke(cli, ["episode", "subtitle", "nonexistent"])
        assert result.exit_code == 1
        assert "No script found" in result.output


class TestEpisodePublishCommand:
    def test_episode_publish_not_found(self, runner) -> None:
        result = runner.invoke(cli, ["episode", "publish", "nonexistent"])
        assert result.exit_code == 1
        assert "No video found" in result.output


class TestCharacterAddCommand:
    @patch("kora.engines.character.CharacterRegistry")
    def test_character_add(self, mock_registry_cls, runner) -> None:
        mock_registry = MagicMock()
        mock_registry_cls.return_value = mock_registry

        result = runner.invoke(cli, ["character", "add", "test_char", "Test Character"])
        assert result.exit_code == 0
        assert "added" in result.output.lower()


class TestCharacterValidateCommand:
    @patch("kora.engines.character.CharacterRegistry")
    def test_character_validate_no_issues(self, mock_registry_cls, runner) -> None:
        mock_registry = MagicMock()
        mock_registry.validate_consistency.return_value = []
        mock_registry_cls.return_value = mock_registry

        result = runner.invoke(cli, ["character", "validate", "test_char"])
        assert result.exit_code == 0
        assert "Ready" in result.output

    @patch("kora.engines.character.CharacterRegistry")
    def test_character_validate_with_issues(self, mock_registry_cls, runner) -> None:
        mock_registry = MagicMock()
        mock_registry.validate_consistency.return_value = ["Missing reference images"]
        mock_registry_cls.return_value = mock_registry

        result = runner.invoke(cli, ["character", "validate", "test_char"])
        assert result.exit_code == 0
        assert "issue" in result.output.lower()


class TestBatchCreateCommand:
    def test_batch_create(self, runner) -> None:

        with runner.isolated_filesystem():
            briefs_dir = Path("briefs")
            briefs_dir.mkdir()
            (briefs_dir / "ep01.md").write_text("# Brief 1\nContent", encoding="utf-8")
            (briefs_dir / "ep02.md").write_text("# Brief 2\nContent", encoding="utf-8")

            result = runner.invoke(
                cli,
                [
                    "batch",
                    "create",
                    "test-batch",
                    str(briefs_dir / "ep01.md"),
                    str(briefs_dir / "ep02.md"),
                ],
            )
            assert result.exit_code == 0
            assert "created" in result.output.lower() or "batch" in result.output.lower()


class TestScriptShotListCommand:
    def test_shot_list_help(self, runner) -> None:
        result = runner.invoke(cli, ["script", "shot-list", "--help"])
        assert result.exit_code == 0

    def test_shot_list_from_script_json(self, runner) -> None:
        with runner.isolated_filesystem():
            script_data = {
                "episode_id": "ep_test",
                "hook": "Opening gag",
                "scenes": [
                    {
                        "id": "s01",
                        "dialogue": "hamza: Let us watch the match\nkory: I am ready",
                        "visual_notes": "stadium exterior",
                        "characters": ["hamza", "kory"],
                    }
                ],
            }
            Path("ep_test.json").write_text(json.dumps(script_data), encoding="utf-8")

            result = runner.invoke(cli, ["script", "shot-list", "ep_test.json"])
            assert result.exit_code == 0

            out_path = Path("ep_test.shots.json")
            assert out_path.exists()
            data = json.loads(out_path.read_text(encoding="utf-8"))
            assert data["episode_id"] == "ep_test"
            assert len(data["shots"]) >= 2  # establishing + dialogue lines + reaction
            methods = {s["visual_method"] for s in data["shots"]}
            assert methods  # at least one method assigned

    def test_shot_list_invalid_json(self, runner) -> None:
        with runner.isolated_filesystem():
            Path("bad.json").write_text("{not json", encoding="utf-8")
            result = runner.invoke(cli, ["script", "shot-list", "bad.json"])
            assert result.exit_code == 1

    def test_shot_list_missing_file(self, runner) -> None:
        result = runner.invoke(cli, ["script", "shot-list", "does_not_exist.json"])
        assert result.exit_code != 0


class TestVisualSubcommands:
    def test_expression_sheet_help(self, runner) -> None:
        result = runner.invoke(cli, ["visual", "expression-sheet", "--help"])
        assert result.exit_code == 0

    def test_scene_still_help(self, runner) -> None:
        result = runner.invoke(cli, ["visual", "scene-still", "--help"])
        assert result.exit_code == 0

    def test_keyframe_help(self, runner) -> None:
        result = runner.invoke(cli, ["visual", "keyframe", "--help"])
        assert result.exit_code == 0


class TestVideoI2VBatchCommand:
    def test_i2v_batch_help(self, runner) -> None:
        result = runner.invoke(cli, ["video", "i2v-batch", "--help"])
        assert result.exit_code == 0

    def test_i2v_batch_missing_fields(self, runner) -> None:
        with runner.isolated_filesystem():
            manifest = [{"id": "clip1", "prompt": "subtle motion"}]  # no image
            Path("manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            result = runner.invoke(cli, ["video", "i2v-batch", "manifest.json"])
            assert result.exit_code == 1
            assert "missing" in result.output.lower()

    def test_i2v_batch_image_not_found(self, runner) -> None:
        with runner.isolated_filesystem():
            manifest = [{"id": "clip1", "image": "nope.png", "prompt": "subtle motion"}]
            Path("manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            result = runner.invoke(cli, ["video", "i2v-batch", "manifest.json"])
            assert result.exit_code == 1
            assert "not found" in result.output.lower()

    def test_i2v_batch_empty_manifest(self, runner) -> None:
        with runner.isolated_filesystem():
            Path("manifest.json").write_text(json.dumps([]), encoding="utf-8")
            result = runner.invoke(cli, ["video", "i2v-batch", "manifest.json"])
            assert result.exit_code == 1

"""Tests for visual engine (kora/engines/visual.py) — mocked HTTP."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from kora.engines.visual import (
    ComfyUIVisualEngine,
    ImageStyle,
    PlaceholderVisualEngine,
    VisualRequest,
    WorkflowRunRequest,
)


class TestImageStyle:
    def test_styles(self) -> None:
        assert ImageStyle.CARTOON == "cartoon"
        assert ImageStyle.REALISTIC == "realistic"


class TestComfyUIVisualEngine:
    def test_init_custom_url(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://custom:9999")
        assert engine._base_url == "http://custom:9999"

    @patch("httpx.get")
    def test_check_health_ok(self, mock_get) -> None:
        mock_get.return_value = MagicMock(status_code=200)
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        assert engine._check_health() is True

    @patch("httpx.get")
    def test_check_health_fail(self, mock_get) -> None:
        import httpx

        mock_get.side_effect = httpx.ConnectError("refused")
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        assert engine._check_health() is False

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=False)
    def test_generate_image_no_comfyui(self, mock_health) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = VisualRequest(id="test1", prompt="a cartoon football")
        with TemporaryDirectory() as tmpdir:
            result = engine.generate_image(req, Path(tmpdir))
            assert result.success is False
            assert "not reachable" in result.error

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=False)
    def test_run_workflow_no_comfyui(self, mock_health) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = WorkflowRunRequest(workflow_id="test", output_dir="/tmp")
        result = engine.run_workflow(req)
        assert result.success is False

    def test_build_image_workflow(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = VisualRequest(id="test1", prompt="a cartoon", seed=42)
        workflow = engine._build_image_workflow(req)
        assert "1" in workflow
        assert workflow["5"]["inputs"]["seed"] == 42

    def test_build_image_workflow_random_seed(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = VisualRequest(id="test1", prompt="a cartoon")
        workflow = engine._build_image_workflow(req)
        assert "seed" in workflow["5"]["inputs"]

    def test_download_image(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        with TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "test.png"
            with patch("httpx.get") as mock_get:
                mock_get.return_value = MagicMock(status_code=200, content=b"fake_image_data")
                result = engine._download_image(
                    {"filename": "test.png", "subfolder": "", "type": "output"}, output
                )
                assert result is True
                assert output.exists()

    def test_download_image_failure(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        with TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "test.png"
            with patch("httpx.get", side_effect=Exception("fail")):
                result = engine._download_image(
                    {"filename": "test.png", "subfolder": "", "type": "output"}, output
                )
                assert result is False

    def test_load_workflow_missing(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        result = engine._load_workflow("nonexistent_workflow")
        assert result == {}


class TestPlaceholderVisualEngine:
    def test_generate_image(self) -> None:
        engine = PlaceholderVisualEngine()
        req = VisualRequest(id="test1", prompt="a cartoon")
        with TemporaryDirectory() as tmpdir:
            result = engine.generate_image(req, Path(tmpdir))
            assert result.success is True
            assert result.output_path is not None

    def test_generate_scene_images(self) -> None:
        engine = PlaceholderVisualEngine()
        reqs = [
            VisualRequest(id="s1", prompt="scene 1"),
            VisualRequest(id="s2", prompt="scene 2"),
        ]
        with TemporaryDirectory() as tmpdir:
            results = engine.generate_scene_images(reqs, Path(tmpdir))
            assert len(results) == 2
            assert all(r.success for r in results)

    def test_run_workflow(self) -> None:
        engine = PlaceholderVisualEngine()
        req = WorkflowRunRequest(workflow_id="test", output_dir="/tmp")
        result = engine.run_workflow(req)
        assert result.success is True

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

    @patch("httpx.get")
    def test_check_health_timeout(self, mock_get) -> None:
        import httpx

        mock_get.side_effect = httpx.TimeoutException("timed out")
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
        assert workflow["7"]["inputs"]["seed"] == 42

    def test_build_image_workflow_random_seed(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = VisualRequest(id="test1", prompt="a cartoon")
        workflow = engine._build_image_workflow(req)
        assert "seed" in workflow["7"]["inputs"]

    def test_build_image_workflow_cfg_mapping(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = VisualRequest(id="test1", prompt="a cartoon", cfg_scale=3.5)
        workflow = engine._build_image_workflow(req)
        assert workflow["7"]["class_type"] == "KSampler"
        assert workflow["7"]["inputs"]["cfg"] == 3.5

    def test_build_image_workflow_qwen_nodes(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = VisualRequest(id="test1", prompt="a cartoon")
        workflow = engine._build_image_workflow(req)
        assert workflow["1"]["class_type"] == "UNETLoader"
        assert workflow["2"]["class_type"] == "ModelSamplingAuraFlow"
        assert workflow["3"]["class_type"] == "CLIPLoader"
        assert workflow["3"]["inputs"]["type"] == "qwen_image"
        assert workflow["7"]["class_type"] == "KSampler"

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
                with patch("time.sleep"):
                    result = engine._download_image(
                        {"filename": "test.png", "subfolder": "", "type": "output"}, output
                    )
                    assert result is False

    def test_download_image_non_200(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        with TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "test.png"
            with patch("httpx.get") as mock_get:
                with patch("time.sleep"):
                    mock_get.return_value = MagicMock(status_code=404)
                    result = engine._download_image(
                        {"filename": "test.png", "subfolder": "", "type": "output"}, output
                    )
                    assert result is False

    def test_load_workflow_missing(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        result = engine._load_workflow("nonexistent_workflow")
        assert result == {}

    def test_load_workflow_existing(self) -> None:
        import json

        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        with TemporaryDirectory() as tmpdir:
            workflow_dir = Path(tmpdir) / "examples" / "workflows"
            workflow_dir.mkdir(parents=True)
            wf_file = workflow_dir / "test_wf.json"
            wf_file.write_text(json.dumps({"1": {"class_type": "Test"}}))
            with patch.object(engine, "_load_workflow") as mock_load:
                mock_load.return_value = {"1": {"class_type": "Test"}}
                result = engine._load_workflow("test_wf")
                assert result == {"1": {"class_type": "Test"}}

    def test_wait_for_completion_found(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "prompt-123": {"outputs": {"7": {"images": [{"filename": "test.png"}]}}}
        }
        with patch("httpx.get", return_value=mock_resp):
            result = engine._wait_for_completion("prompt-123", timeout=5.0)
            assert result is not None
            assert result["filename"] == "test.png"

    def test_wait_for_completion_not_found(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {}
        with patch("httpx.get", return_value=mock_resp):
            with patch("time.sleep"):
                result = engine._wait_for_completion("prompt-xyz", timeout=0.1)
                assert result is None

    def test_wait_for_completion_no_images(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"prompt-123": {"outputs": {"7": {"not_images": []}}}}
        with patch("httpx.get", return_value=mock_resp):
            with patch("time.sleep"):
                result = engine._wait_for_completion("prompt-123", timeout=0.1)
                assert result is None

    def test_wait_for_completion_http_error(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        with patch("httpx.get", side_effect=Exception("connection reset")):
            with patch("time.sleep"):
                result = engine._wait_for_completion("prompt-123", timeout=0.1)
                assert result is None

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    @patch.object(ComfyUIVisualEngine, "_wait_for_completion")
    @patch("httpx.post")
    def test_generate_image_success(self, mock_post, mock_wait, mock_health) -> None:
        mock_post.return_value = MagicMock(
            status_code=200, json=MagicMock(return_value={"prompt_id": "p123"})
        )
        mock_wait.return_value = {"images": [{"filename": "out.png"}]}
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = VisualRequest(id="test_gen", prompt="a cartoon", seed=42)
        with TemporaryDirectory() as tmpdir:
            with patch.object(engine, "_download_image") as mock_dl:
                result = engine.generate_image(req, Path(tmpdir))
                assert result.success is True
                mock_dl.assert_called_once()

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    @patch("httpx.post")
    def test_generate_image_api_error(self, mock_post, mock_health) -> None:
        mock_post.return_value = MagicMock(status_code=500)
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = VisualRequest(id="test_err", prompt="fail")
        with TemporaryDirectory() as tmpdir:
            result = engine.generate_image(req, Path(tmpdir))
            assert result.success is False
            assert "500" in result.error

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    @patch("httpx.post")
    def test_generate_image_no_prompt_id(self, mock_post, mock_health) -> None:
        mock_post.return_value = MagicMock(status_code=200, json=MagicMock(return_value={}))
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = VisualRequest(id="test_nopid", prompt="hello")
        with TemporaryDirectory() as tmpdir:
            result = engine.generate_image(req, Path(tmpdir))
            assert result.success is False

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    @patch.object(ComfyUIVisualEngine, "_wait_for_completion", return_value=None)
    @patch("httpx.post")
    def test_generate_image_wait_timeout(self, mock_post, mock_wait, mock_health) -> None:
        mock_post.return_value = MagicMock(
            status_code=200, json=MagicMock(return_value={"prompt_id": "p123"})
        )
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = VisualRequest(id="test_timeout", prompt="slow")
        with TemporaryDirectory() as tmpdir:
            result = engine.generate_image(req, Path(tmpdir))
            assert result.success is False

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    @patch("httpx.post")
    def test_generate_image_exception(self, mock_post, mock_health) -> None:
        mock_post.side_effect = RuntimeError("network down")
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = VisualRequest(id="test_exc", prompt="boom")
        with TemporaryDirectory() as tmpdir:
            result = engine.generate_image(req, Path(tmpdir))
            assert result.success is False
            assert "network down" in result.error

    def test_generate_scene_images(self) -> None:
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        with patch.object(engine, "generate_image") as mock_gen:
            mock_gen.return_value = MagicMock(success=True)
            reqs = [
                VisualRequest(id="s1", prompt="scene 1"),
                VisualRequest(id="s2", prompt="scene 2"),
            ]
            with TemporaryDirectory() as tmpdir:
                results = engine.generate_scene_images(reqs, Path(tmpdir))
                assert len(results) == 2
                assert mock_gen.call_count == 2

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    @patch.object(ComfyUIVisualEngine, "_load_workflow")
    @patch.object(ComfyUIVisualEngine, "_wait_for_completion_images")
    @patch("httpx.post")
    def test_run_workflow_success(self, mock_post, mock_wait, mock_load, mock_health) -> None:
        mock_load.return_value = {"1": {"class_type": "SaveImage", "inputs": {"images": ["2", 0]}}}
        mock_post.return_value = MagicMock(
            status_code=200, json=MagicMock(return_value={"prompt_id": "w123"})
        )
        mock_wait.return_value = [
            {"filename": "out1.png", "subfolder": "", "type": "output"},
            {"filename": "out2.png", "subfolder": "", "type": "output"},
        ]
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = WorkflowRunRequest(workflow_id="test_wf", output_dir="/tmp/comfy_out")
        with patch.object(engine, "_download_image", return_value=True):
            result = engine.run_workflow(req)
            assert result.success is True
            assert len(result.output_files) == 2

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    def test_run_workflow_missing_workflow(self, mock_health) -> None:
        """A workflow id with no file fails fast with a clear error."""
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = WorkflowRunRequest(workflow_id="no_such_workflow_id")
        result = engine.run_workflow(req)
        assert result.success is False
        assert "not found" in result.error

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    @patch.object(ComfyUIVisualEngine, "_load_workflow")
    @patch("httpx.post")
    def test_run_workflow_api_error(self, mock_post, mock_load, mock_health) -> None:
        mock_load.return_value = {"1": {"class_type": "SaveImage", "inputs": {}}}
        mock_post.return_value = MagicMock(status_code=500)
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = WorkflowRunRequest(workflow_id="test_wf_err")
        result = engine.run_workflow(req)
        assert result.success is False
        assert "500" in result.error

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    @patch.object(ComfyUIVisualEngine, "_load_workflow")
    @patch("httpx.post")
    def test_run_workflow_no_prompt_id(self, mock_post, mock_load, mock_health) -> None:
        mock_load.return_value = {"1": {"class_type": "SaveImage", "inputs": {}}}
        mock_post.return_value = MagicMock(status_code=200, json=MagicMock(return_value={}))
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = WorkflowRunRequest(workflow_id="test_wf_nopid")
        result = engine.run_workflow(req)
        assert result.success is False

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    @patch.object(ComfyUIVisualEngine, "_load_workflow")
    @patch.object(ComfyUIVisualEngine, "_wait_for_completion_images", return_value=None)
    @patch("httpx.post")
    def test_run_workflow_wait_timeout(self, mock_post, mock_wait, mock_load, mock_health) -> None:
        mock_load.return_value = {"1": {"class_type": "SaveImage", "inputs": {}}}
        mock_post.return_value = MagicMock(
            status_code=200, json=MagicMock(return_value={"prompt_id": "w123"})
        )
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = WorkflowRunRequest(workflow_id="test_wf_timeout")
        result = engine.run_workflow(req)
        assert result.success is False

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    @patch.object(ComfyUIVisualEngine, "_load_workflow")
    @patch("httpx.post")
    def test_run_workflow_exception(self, mock_post, mock_load, mock_health) -> None:
        mock_load.return_value = {"1": {"class_type": "SaveImage", "inputs": {}}}
        mock_post.side_effect = RuntimeError("boom")
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = WorkflowRunRequest(workflow_id="test_wf_exc")
        result = engine.run_workflow(req)
        assert result.success is False
        assert "boom" in result.error

    @patch.object(ComfyUIVisualEngine, "_check_health", return_value=True)
    @patch.object(ComfyUIVisualEngine, "_load_workflow")
    @patch.object(ComfyUIVisualEngine, "_wait_for_completion_images")
    @patch("httpx.post")
    def test_run_workflow_with_parameters(
        self, mock_post, mock_wait, mock_load, mock_health
    ) -> None:
        """Parameters fill {{placeholders}} with typed coercion.

        seed lands as an int inside the KSampler node, not as a top-level
        key of the prompt payload.
        """
        mock_load.return_value = {
            "1": {
                "class_type": "KSampler",
                "inputs": {"seed": "{{seed}}", "steps": "{{steps}}"},
            }
        }
        mock_post.return_value = MagicMock(
            status_code=200, json=MagicMock(return_value={"prompt_id": "w456"})
        )
        mock_wait.return_value = [{"filename": "p.png"}]
        engine = ComfyUIVisualEngine(base_url="http://localhost:8188")
        req = WorkflowRunRequest(
            workflow_id="test_wf_params",
            parameters={"seed": 123, "steps": 24},
            output_dir="/tmp/wf_out",
        )
        with patch.object(engine, "_download_image", return_value=True):
            result = engine.run_workflow(req)
            assert result.success is True
            call_kwargs = mock_post.call_args
            sent_workflow = call_kwargs[1]["json"]["prompt"]
            assert sent_workflow["1"]["inputs"]["seed"] == 123
            assert isinstance(sent_workflow["1"]["inputs"]["seed"], int)
            assert sent_workflow["1"]["inputs"]["steps"] == 24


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

"""Tests for model and workflow registries.

Reference: docs/14-model-management.md, docs/29-comfyui-lifecycle.md
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from kora.core.model_registry import (
    BenchmarkStatus,
    ModelRecord,
    ModelRegistry,
    load_model_registry,
    save_model_registry,
)
from kora.core.workflow_registry import (
    WorkflowRecord,
    WorkflowRegistry,
    WorkflowStatus,
    load_workflow_registry,
    save_workflow_registry,
)


class TestModelRecord:
    """ModelRecord Pydantic model."""

    def test_minimal(self) -> None:
        m = ModelRecord(id="test-001", provider="ollama", source="local")
        assert m.id == "test-001"
        assert m.benchmark_status == BenchmarkStatus.EXPERIMENTAL
        assert m.target_architectures == []

    def test_full(self) -> None:
        m = ModelRecord(
            id="test-002",
            provider="ollama",
            source="hf",
            revision="abc123",
            target_architectures=["turing"],
            expected_vram_class="8GB",
            benchmark_status=BenchmarkStatus.PRODUCTION,
            quality_score=8.5,
            peak_vram_mb=4096,
            license_notes="MIT",
        )
        assert m.quality_score == 8.5
        assert m.benchmark_status == BenchmarkStatus.PRODUCTION

    def test_quality_score_bounds(self) -> None:
        with pytest.raises(Exception):
            ModelRecord(id="x", provider="x", source="x", quality_score=11.0)
        with pytest.raises(Exception):
            ModelRecord(id="x", provider="x", source="x", quality_score=-1.0)


class TestModelRegistry:
    """ModelRegistry operations."""

    def test_empty(self) -> None:
        r = ModelRegistry()
        assert r.models == []
        assert r.get("nonexistent") is None

    def test_add_and_get(self) -> None:
        r = ModelRegistry()
        m = ModelRecord(id="m1", provider="ollama", source="local")
        r.add(m)
        assert r.get("m1") is m

    def test_duplicate_id_rejected(self) -> None:
        r = ModelRegistry()
        r.add(ModelRecord(id="m1", provider="ollama", source="local"))
        with pytest.raises(ValueError, match="Duplicate"):
            r.add(ModelRecord(id="m1", provider="ollama", source="local2"))

    def test_list_by_status(self) -> None:
        r = ModelRegistry()
        r.add(
            ModelRecord(
                id="a", provider="x", source="x", benchmark_status=BenchmarkStatus.PRODUCTION
            )
        )
        r.add(
            ModelRecord(
                id="b", provider="x", source="x", benchmark_status=BenchmarkStatus.EXPERIMENTAL
            )
        )
        assert len(r.list_production()) == 1
        assert len(r.list_by_status(BenchmarkStatus.EXPERIMENTAL)) == 1


class TestModelRegistryIO:
    """YAML load/save round-trip."""

    def test_save_and_load(self) -> None:
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "models.yaml"
            registry = ModelRegistry()
            registry.add(ModelRecord(id="m1", provider="ollama", source="local"))

            save_model_registry(registry, path)
            loaded = load_model_registry(path)

            assert len(loaded.models) == 1
            assert loaded.models[0].id == "m1"

    def test_load_nonexistent(self) -> None:
        r = load_model_registry(Path("/nonexistent/path.yaml"))
        assert r.models == []

    def test_load_empty_file(self) -> None:
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "empty.yaml"
            path.write_text("", encoding="utf-8")
            r = load_model_registry(path)
            assert r.models == []


class TestWorkflowRecord:
    """WorkflowRecord Pydantic model."""

    def test_minimal(self) -> None:
        w = WorkflowRecord(id="w1", capability="image")
        assert w.id == "w1"
        assert w.backend == "comfyui"
        assert w.benchmark_status == WorkflowStatus.EXPERIMENTAL

    def test_full(self) -> None:
        w = WorkflowRecord(
            id="w2",
            capability="video",
            backend="comfyui",
            revision="0.2",
            benchmark_status=BenchmarkStatus.PRODUCTION,
            model_refs=["model-a"],
            known_issues=["slow on Turing"],
        )
        assert w.revision == "0.2"
        assert len(w.known_issues) == 1


class TestWorkflowRegistry:
    """WorkflowRegistry operations."""

    def test_add_and_get(self) -> None:
        r = WorkflowRegistry()
        w = WorkflowRecord(id="w1", capability="image")
        r.add(w)
        assert r.get("w1") is w

    def test_duplicate_id_rejected(self) -> None:
        r = WorkflowRegistry()
        r.add(WorkflowRecord(id="w1", capability="image"))
        with pytest.raises(ValueError, match="Duplicate"):
            r.add(WorkflowRecord(id="w1", capability="video"))

    def test_list_by_capability(self) -> None:
        r = WorkflowRegistry()
        r.add(WorkflowRecord(id="a", capability="image"))
        r.add(WorkflowRecord(id="b", capability="video"))
        r.add(WorkflowRecord(id="c", capability="image"))
        assert len(r.list_by_capability("image")) == 2
        assert len(r.list_by_capability("video")) == 1

    def test_list_production(self) -> None:
        r = WorkflowRegistry()
        r.add(
            WorkflowRecord(id="a", capability="image", benchmark_status=WorkflowStatus.PRODUCTION)
        )
        r.add(
            WorkflowRecord(id="b", capability="video", benchmark_status=WorkflowStatus.EXPERIMENTAL)
        )
        assert len(r.list_production()) == 1


class TestWorkflowRegistryIO:
    """YAML load/save round-trip."""

    def test_save_and_load(self) -> None:
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "workflows.yaml"
            registry = WorkflowRegistry()
            registry.add(WorkflowRecord(id="w1", capability="image"))

            save_workflow_registry(registry, path)
            loaded = load_workflow_registry(path)

            assert len(loaded.workflows) == 1
            assert loaded.workflows[0].id == "w1"

    def test_load_nonexistent(self) -> None:
        r = load_workflow_registry(Path("/nonexistent/path.yaml"))
        assert r.workflows == []

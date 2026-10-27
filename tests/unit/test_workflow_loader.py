"""Tests for the canonical ComfyUI workflow contract."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from kora.engines.workflow_loader import (
    WorkflowFormatError,
    WorkflowPlaceholderError,
    find_workflow_file,
    load_workflow,
    substitute,
    to_api_prompt,
    to_ui_format,
    unresolved_placeholders,
    validate_links,
    validate_settings_consistency,
    validate_workflow,
)

API_GRAPH = {
    "1": {"class_type": "KSampler", "inputs": {"seed": "{{seed}}", "steps": 24}},
    "2": {"class_type": "SaveImage", "inputs": {"images": ["1", 0], "filename_prefix": "x"}},
}


def write_workflow(tmp_path: Path, data: dict, name: str = "wf.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


class TestLoadWorkflow:
    def test_loads_wrapper_format(self, tmp_path: Path) -> None:
        write_workflow(tmp_path, {"description": "d", "settings": {"steps": 1}, "nodes": API_GRAPH})
        spec = load_workflow("wf", base_dir=tmp_path)
        assert spec.description == "d"
        assert spec.settings == {"steps": 1}
        assert spec.nodes["1"]["class_type"] == "KSampler"

    def test_loads_pure_api_format(self, tmp_path: Path) -> None:
        write_workflow(tmp_path, API_GRAPH)
        spec = load_workflow("wf", base_dir=tmp_path)
        assert spec.metadata == {}
        assert set(spec.nodes) == {"1", "2"}

    def test_missing_workflow_raises(self, tmp_path: Path) -> None:
        with pytest.raises(Exception):
            load_workflow("nope", base_dir=tmp_path)

    def test_invalid_json_raises(self, tmp_path: Path) -> None:
        (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
        with pytest.raises(WorkflowFormatError):
            load_workflow("bad", base_dir=tmp_path)

    def test_missing_class_type_raises(self, tmp_path: Path) -> None:
        write_workflow(tmp_path, {"1": {"inputs": {}}})
        with pytest.raises(WorkflowFormatError):
            load_workflow("wf", base_dir=tmp_path)

    def test_find_accepts_name_with_and_without_suffix(self, tmp_path: Path) -> None:
        write_workflow(tmp_path, API_GRAPH)
        assert find_workflow_file("wf", base_dir=tmp_path).name == "wf.json"
        assert find_workflow_file("wf.json", base_dir=tmp_path).name == "wf.json"

    def test_repo_workflows_resolve_from_repo_root(self) -> None:
        """Ids resolve against the repo workflows dir, not the CWD."""
        spec = load_workflow("07_qwen_image_t2i")
        assert spec.nodes["1"]["class_type"] == "UNETLoader"


class TestSubstitute:
    def test_typed_seed_becomes_int(self) -> None:
        out = substitute(API_GRAPH, {"seed": 42})
        assert out["1"]["inputs"]["seed"] == 42
        assert isinstance(out["1"]["inputs"]["seed"], int)

    def test_typed_seed_from_string(self) -> None:
        out = substitute(API_GRAPH, {"seed": "42"})
        assert out["1"]["inputs"]["seed"] == 42
        assert isinstance(out["1"]["inputs"]["seed"], int)

    def test_missing_placeholder_raises(self) -> None:
        with pytest.raises(WorkflowPlaceholderError):
            substitute(API_GRAPH, {})

    def test_non_strict_keeps_placeholder(self) -> None:
        out = substitute(API_GRAPH, {}, strict=False)
        assert out["1"]["inputs"]["seed"] == "{{seed}}"

    def test_embedded_placeholder_stays_string(self) -> None:
        graph = {"1": {"class_type": "X", "inputs": {"text": "shot {{scene_id}} take 2"}}}
        out = substitute(graph, {"scene_id": "s01"})
        assert out["1"]["inputs"]["text"] == "shot s01 take 2"

    def test_bad_number_raises(self) -> None:
        with pytest.raises(WorkflowPlaceholderError):
            substitute(API_GRAPH, {"seed": "not-a-number"})

    def test_unresolved_placeholders_lists_names(self) -> None:
        assert unresolved_placeholders(API_GRAPH) == ["seed"]

    def test_substitute_does_not_mutate_input(self) -> None:
        substitute(API_GRAPH, {"seed": 1})
        assert API_GRAPH["1"]["inputs"]["seed"] == "{{seed}}"


class TestExport:
    def test_to_api_prompt_is_pure_graph(self, tmp_path: Path) -> None:
        write_workflow(tmp_path, {"description": "d", "nodes": API_GRAPH})
        spec = load_workflow("wf", base_dir=tmp_path)
        prompt = to_api_prompt(spec, {"seed": 7})
        assert "description" not in prompt
        assert prompt["1"]["inputs"]["seed"] == 7

    def test_to_ui_format_keeps_placeholders(self) -> None:
        graph = {
            "1": {"class_type": "SaveImage", "inputs": {"filename_prefix": "{{filename_prefix}}"}},
        }
        from kora.engines.workflow_loader import WorkflowSpec

        spec = WorkflowSpec(nodes=graph)
        ui = to_ui_format(spec)
        assert ui["nodes"][0]["widgets_values_named"]["filename_prefix"] == "{{filename_prefix}}"

    def test_to_ui_format_builds_links(self) -> None:
        from kora.engines.workflow_loader import WorkflowSpec

        spec = WorkflowSpec(nodes=API_GRAPH)
        ui = to_ui_format(spec)
        assert len(ui["links"]) == 1
        link = ui["links"][0]
        assert link[1] == 1 and link[3] == 2
        assert ui["last_link_id"] == 1

    def test_to_ui_format_uses_widget_order(self) -> None:
        from kora.engines.workflow_loader import WorkflowSpec

        graph = {
            "1": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["2", 0],
                    "seed": 5,
                    "steps": 8,
                    "cfg": 1.0,
                    "sampler_name": "res_multistep",
                    "scheduler": "simple",
                    "denoise": 1.0,
                },
            },
            "2": {"class_type": "UNETLoader", "inputs": {"unet_name": "m.safetensors"}},
        }
        ui = to_ui_format(WorkflowSpec(nodes=graph))
        by_type = {n["type"]: n for n in ui["nodes"]}
        widgets = by_type["KSampler"]["widgets_values_named"]
        assert widgets["seed"] == 5
        assert widgets["control_after_generate"] == "fixed"
        assert widgets["sampler_name"] == "res_multistep"


class TestValidation:
    def test_dangling_link_reported(self) -> None:
        graph = {"1": {"class_type": "X", "inputs": {"a": ["99", 0]}}}
        from kora.engines.workflow_loader import WorkflowSpec

        problems = validate_links(WorkflowSpec(nodes=graph))
        assert len(problems) == 1
        assert "dangling" in problems[0]

    def test_placeholders_are_legal_in_links_check(self) -> None:
        from kora.engines.workflow_loader import WorkflowSpec

        assert validate_links(WorkflowSpec(nodes=API_GRAPH)) == []

    def test_settings_mismatch_reported(self) -> None:
        graph = {
            "1": {
                "class_type": "KSampler",
                "inputs": {"steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple"},
            }
        }
        from kora.engines.workflow_loader import WorkflowSpec

        spec = WorkflowSpec(
            nodes=graph,
            metadata={"settings": {"steps": 24, "sampler": "res_multistep"}},
        )
        problems = validate_settings_consistency(spec)
        assert len(problems) == 2

    def test_placeholder_settings_skipped(self) -> None:
        graph = {"1": {"class_type": "KSampler", "inputs": {"steps": "{{steps}}"}}}
        from kora.engines.workflow_loader import WorkflowSpec

        spec = WorkflowSpec(nodes=graph, metadata={"settings": {"steps": 24}})
        assert validate_settings_consistency(spec) == []

    def test_validate_workflow_without_remote(self) -> None:
        from kora.engines.workflow_loader import WorkflowSpec

        spec = WorkflowSpec(nodes=API_GRAPH)
        assert validate_workflow(spec) == []

"""Canonical ComfyUI workflow contract for Kora Studio.

One loader for every workflow source. Handles both formats used in this
repo:

- Wrapper format: ``{description, purpose, settings, nodes: {...}}`` where
  ``nodes`` is a ComfyUI API-format graph.
- Pure API format: ``{"1": {"class_type": ..., "inputs": {...}}}``.

Responsibilities:
- resolve workflow files from the repo root (never the working directory)
- substitute ``{{placeholders}}`` with typed coercion (seed stays an int)
- emit a pure API prompt for ``POST /prompt``
- emit a UI-format twin for manual ComfyUI runs
- validate graphs against ComfyUI ``/object_info`` and model files on disk
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS_DIR = REPO_ROOT / "workflows"

_PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")

# Placeholders whose values must land in the graph as numbers.
INT_PLACEHOLDERS = {
    "seed",
    "batch_size",
    "width",
    "height",
    "steps",
    "length",
    "num_frames",
    "fps",
    "shift_x100",
}
FLOAT_PLACEHOLDERS = {"cfg", "denoise", "shift", "guidance", "quality"}


class WorkflowError(Exception):
    """Base error for workflow contract violations."""


class WorkflowPlaceholderError(WorkflowError):
    """Raised when required placeholders are missing or mistyped."""


class WorkflowFormatError(WorkflowError):
    """Raised when a workflow file is neither wrapper nor API format."""


@dataclass
class WorkflowSpec:
    """A loaded workflow: API graph plus optional metadata."""

    nodes: dict[str, dict[str, Any]]
    metadata: dict[str, Any] = field(default_factory=dict)
    source: str = ""

    @property
    def settings(self) -> dict[str, Any]:
        return self.metadata.get("settings", {})

    @property
    def description(self) -> str:
        return str(self.metadata.get("description", ""))


def find_workflow_file(workflow_id: str, base_dir: Path | None = None) -> Path:
    """Resolve a workflow id or path to a real file.

    Accepts ``07_qwen_image_t2i``, ``07_qwen_image_t2i.json``, or a path.
    Always resolves relative ids against the repo workflows dir.
    """
    candidate = Path(workflow_id)
    if candidate.is_file():
        return candidate.resolve()

    root = base_dir or WORKFLOWS_DIR
    for name in (workflow_id, f"{workflow_id}.json"):
        path = root / name
        if path.is_file():
            return path.resolve()
    raise WorkflowError(f"Workflow not found: {workflow_id} (looked in {root})")


def load_workflow(workflow_id: str, base_dir: Path | None = None) -> WorkflowSpec:
    """Load a workflow file into a WorkflowSpec."""
    path = find_workflow_file(workflow_id, base_dir)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise WorkflowFormatError(f"{path.name}: invalid JSON: {exc}") from exc

    if not isinstance(data, dict):
        raise WorkflowFormatError(f"{path.name}: top level must be an object")

    if "nodes" in data and isinstance(data["nodes"], dict):
        nodes = data["nodes"]
        metadata = {k: v for k, v in data.items() if k != "nodes"}
    elif all(isinstance(v, dict) and "class_type" in v for v in data.values()):
        nodes = data
        metadata = {}
    else:
        raise WorkflowFormatError(
            f"{path.name}: neither wrapper format (nodes key) nor API format (class_type keys)"
        )

    for node_id, node in nodes.items():
        if "class_type" not in node:
            raise WorkflowFormatError(f"{path.name}: node {node_id} missing class_type")
        if "inputs" not in node or not isinstance(node["inputs"], dict):
            raise WorkflowFormatError(f"{path.name}: node {node_id} missing inputs")

    return WorkflowSpec(nodes=nodes, metadata=metadata, source=str(path))


def unresolved_placeholders(nodes: dict[str, dict[str, Any]]) -> list[str]:
    """List placeholder names still present in a graph, sorted and unique."""
    found: set[str] = set()

    def walk(value: Any) -> None:
        if isinstance(value, str):
            found.update(_PLACEHOLDER_RE.findall(value))
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(nodes)
    return sorted(found)


def _coerce(name: str, value: Any) -> Any:
    """Coerce a substituted value to the type the node input expects."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if name in INT_PLACEHOLDERS:
            return int(value)
        if name in FLOAT_PLACEHOLDERS:
            return float(value)
        return value
    text = str(value).strip()
    try:
        if name in INT_PLACEHOLDERS:
            return int(float(text))
        if name in FLOAT_PLACEHOLDERS:
            return float(text)
    except ValueError as exc:
        raise WorkflowPlaceholderError(
            f"placeholder {{{{{name}}}}} needs a number, got {value!r}"
        ) from exc
    return text


def substitute(
    nodes: dict[str, dict[str, Any]],
    params: dict[str, Any] | None = None,
    strict: bool = True,
) -> dict[str, dict[str, Any]]:
    """Return a deep copy of the graph with placeholders replaced.

    Whole-value placeholders are coerced to int/float when the name is
    numeric. Placeholders embedded inside longer strings stay strings.
    """

    def walk(value: Any) -> Any:
        if isinstance(value, str):
            matches = list(_PLACEHOLDER_RE.finditer(value))
            if not matches:
                return value
            if len(matches) == 1 and matches[0].span() == (0, len(value)):
                name = matches[0].group(1)
                if name not in params:
                    if strict:
                        raise WorkflowPlaceholderError(f"missing placeholder value: {name}")
                    return value
                return _coerce(name, params[name])

            def repl(match: re.Match[str]) -> str:
                name = match.group(1)
                if name not in params:
                    if strict:
                        raise WorkflowPlaceholderError(f"missing placeholder value: {name}")
                    return match.group(0)
                return str(params[name])

            return _PLACEHOLDER_RE.sub(repl, value)
        if isinstance(value, dict):
            return {k: walk(v) for k, v in value.items()}
        if isinstance(value, list):
            return [walk(v) for v in value]
        return value

    resolved = walk(nodes)
    if strict:
        leftover = unresolved_placeholders(resolved)
        if leftover:
            raise WorkflowPlaceholderError(f"unresolved placeholders: {leftover}")
    return resolved


def to_api_prompt(spec: WorkflowSpec, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build the payload body for ComfyUI ``POST /prompt``."""
    return substitute(spec.nodes, params, strict=True)


# ---------------------------------------------------------------------------
# UI-format export (for manual runs in the ComfyUI frontend)
# ---------------------------------------------------------------------------

# Widget order per class_type, matching ComfyUI node definitions. Anything
# absent falls back to sorted input names, which keeps the graph loadable.
_WIDGET_ORDER: dict[str, list[str]] = {
    "UNETLoader": ["unet_name", "weight_dtype"],
    "CLIPLoader": ["clip_name", "type", "device"],
    "DualCLIPLoader": ["clip_name1", "clip_name2", "type"],
    "VAELoader": ["vae_name"],
    "CheckpointLoaderSimple": ["ckpt_name"],
    "CLIPTextEncode": ["text"],
    "CLIPSetLastLayer": ["stop_at_clip_layer"],
    "ModelSamplingAuraFlow": ["shift", "sampling"],
    "ModelSamplingSD3": ["shift"],
    "EmptySD3LatentImage": ["width", "height", "batch_size"],
    "EmptyLatentImage": ["width", "height", "batch_size"],
    "LoadImage": ["image", "upload"],
    "LoadAudio": ["audio"],
    "KSampler": [
        "seed",
        "control_after_generate",
        "steps",
        "cfg",
        "sampler_name",
        "scheduler",
        "denoise",
    ],
    "Wan22ImageToVideoLatent": ["width", "height", "length", "batch_size"],
    "WanImageToVideo": ["width", "height", "length", "batch_size"],
    "CreateVideo": ["fps"],
    "SaveVideo": ["filename_prefix", "format"],
    "SaveImage": ["filename_prefix"],
}

_LINK_INPUT = "link"


def _is_link(value: Any) -> bool:
    return isinstance(value, list) and len(value) == 2 and isinstance(value[0], str)


def to_ui_format(
    spec: WorkflowSpec,
    params: dict[str, Any] | None = None,
    title: str | None = None,
) -> dict[str, Any]:
    """Export a workflow as ComfyUI UI-format JSON (nodes/links graph).

    Substitution is non-strict on purpose: placeholders that the caller
    does not fill stay visible in the UI so an artist can type the prompt
    in the frontend.
    """
    nodes_in = substitute(spec.nodes, params or {}, strict=False)

    # Topological order so node positions read left to right.
    order: list[str] = []
    seen: set[str] = set()

    def visit(node_id: str) -> None:
        if node_id in seen:
            return
        seen.add(node_id)
        for value in nodes_in[node_id]["inputs"].values():
            if _is_link(value) and value[0] in nodes_in:
                visit(value[0])
        order.append(node_id)

    for node_id in nodes_in:
        visit(node_id)

    links: list[list[Any]] = []
    ui_nodes: list[dict[str, Any]] = []
    link_id = 0
    output_links: dict[str, dict[int, list[int]]] = {}
    id_map: dict[str, int] = {
        node_id: int(node_id) if node_id.isdigit() else idx + 1 for idx, node_id in enumerate(order)
    }

    for node_id in order:
        node = nodes_in[node_id]
        for name, value in node["inputs"].items():
            if _is_link(value) and value[0] in nodes_in:
                src, src_slot = value[0], int(value[1])
                link_id += 1
                links.append([link_id, id_map[src], src_slot, id_map[node_id], _LINK_INPUT, name])
                output_links.setdefault(src, {}).setdefault(src_slot, []).append(link_id)

    for idx, node_id in enumerate(order):
        node = nodes_in[node_id]
        class_type = node["class_type"]
        inputs_meta = []
        for name, value in node["inputs"].items():
            entry: dict[str, Any] = {"name": name, "type": "*"}
            if _is_link(value) and value[0] in nodes_in:
                entry["link"] = next(
                    lid
                    for lid, src_id, _slot, dst_id, _t, _n in links
                    if src_id == id_map[value[0]] and dst_id == id_map[node_id] and _n == name
                )
            inputs_meta.append(entry)

        outputs_meta = [
            {
                "name": name,
                "type": "*",
                "links": output_links.get(node_id, {}).get(slot),
                "slot_index": slot,
            }
            for slot, name in enumerate(_output_names(class_type))
        ]

        widget_names = _WIDGET_ORDER.get(class_type) or sorted(
            n for n, v in node["inputs"].items() if not _is_link(v)
        )
        widgets_values = []
        widgets_named = {}
        for wname in widget_names:
            if wname in node["inputs"] and not _is_link(node["inputs"][wname]):
                value = node["inputs"][wname]
                widgets_values.append(value)
                widgets_named[wname] = value
            elif wname == "control_after_generate":
                widgets_values.append("fixed")
                widgets_named[wname] = "fixed"

        ui_nodes.append(
            {
                "id": id_map[node_id],
                "type": class_type,
                "pos": [idx * 320, (idx % 4) * 220],
                "size": [280, 160],
                "flags": {},
                "order": idx,
                "mode": 0,
                "inputs": inputs_meta,
                "outputs": outputs_meta,
                "properties": {"Node name for S&R": class_type},
                "widgets_values": widgets_values,
                "widgets_values_named": widgets_named,
            }
        )

    return {
        "last_node_id": max(id_map.values(), default=len(order)),
        "last_link_id": link_id,
        "nodes": ui_nodes,
        "links": links,
        "groups": [],
        "config": {},
        "extra": {"info": title or spec.description},
        "version": 0.4,
    }


def _output_names(class_type: str) -> list[str]:
    return {
        "UNETLoader": ["MODEL"],
        "CLIPLoader": ["CLIP"],
        "DualCLIPLoader": ["CLIP"],
        "VAELoader": ["VAE"],
        "CheckpointLoaderSimple": ["MODEL", "CLIP", "VAE"],
        "CLIPTextEncode": ["CONDITIONING"],
        "CLIPSetLastLayer": ["CLIP"],
        "ModelSamplingAuraFlow": ["MODEL"],
        "ModelSamplingSD3": ["MODEL"],
        "EmptySD3LatentImage": ["LATENT"],
        "EmptyLatentImage": ["LATENT"],
        "LoadImage": ["IMAGE", "MASK"],
        "LoadAudio": ["AUDIO"],
        "KSampler": ["LATENT"],
        "Wan22ImageToVideoLatent": ["LATENT"],
        "WanImageToVideo": ["LATENT"],
        "CreateVideo": ["VIDEO"],
        "SaveVideo": [],
        "SaveImage": ["IMAGE"],
    }.get(class_type, ["*"])


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def validate_against_object_info(
    spec: WorkflowSpec,
    object_info: dict[str, Any],
) -> list[str]:
    """Check node classes and input names against ComfyUI /object_info."""
    problems: list[str] = []
    for node_id, node in spec.nodes.items():
        class_type = node["class_type"]
        info = object_info.get(class_type)
        if info is None:
            problems.append(f"node {node_id}: unknown class_type '{class_type}'")
            continue
        valid_inputs = set()
        node_input = info.get("input", {})
        for group in ("required", "optional"):
            valid_inputs.update(node_input.get(group, {}).keys())
        for name in node["inputs"]:
            if name not in valid_inputs:
                problems.append(f"node {node_id} ({class_type}): unknown input '{name}'")
    return problems


def validate_links(spec: WorkflowSpec) -> list[str]:
    """Check every link reference resolves to an existing node.

    Placeholders are legal here: they resolve at run time. Use
    ``substitute(..., strict=True)`` to catch missing values.
    """
    problems: list[str] = []
    for node_id, node in spec.nodes.items():
        for name, value in node["inputs"].items():
            if _is_link(value):
                src = value[0]
                if src not in spec.nodes:
                    problems.append(f"node {node_id} input '{name}': dangling link to node {src}")
                elif not isinstance(value[1], int):
                    problems.append(
                        f"node {node_id} input '{name}': slot index must be int, got {value[1]!r}"
                    )
    return problems


def validate_model_files(
    spec: WorkflowSpec,
    models_root: Path,
) -> list[str]:
    """Check referenced model filenames exist somewhere under ComfyUI models."""
    problems: list[str] = []
    model_inputs = {
        "unet_name",
        "clip_name",
        "clip_name1",
        "clip_name2",
        "vae_name",
        "ckpt_name",
    }
    available: set[str] = set()
    if models_root.exists():
        for path in models_root.rglob("*"):
            if path.is_file() and path.suffix in {".safetensors", ".ckpt", ".pt", ".bin"}:
                available.add(path.name)

    for node_id, node in spec.nodes.items():
        for name, value in node["inputs"].items():
            if name in model_inputs and isinstance(value, str):
                if value not in available:
                    problems.append(
                        f"node {node_id} ({node['class_type']}): model file not on disk: {value}"
                    )
    return problems


def validate_settings_consistency(spec: WorkflowSpec) -> list[str]:
    """Check the metadata settings block matches the KSampler node values."""
    problems: list[str] = []
    settings = spec.settings
    if not settings:
        return problems

    key_map = {
        "steps": "steps",
        "cfg": "cfg",
        "sampler": "sampler_name",
        "scheduler": "scheduler",
        "length": "length",
    }
    for node_id, node in spec.nodes.items():
        target_classes = ("KSampler", "Wan22ImageToVideoLatent", "WanImageToVideo")
        if node["class_type"] not in target_classes:
            continue
        for setting_key, input_key in key_map.items():
            if setting_key in settings and input_key in node["inputs"]:
                want = settings[setting_key]
                got = node["inputs"][input_key]
                # Placeholder values are resolved at run time.
                if isinstance(got, str) and _PLACEHOLDER_RE.search(got):
                    continue
                if isinstance(want, (int, float)) and isinstance(got, (int, float)):
                    if float(want) != float(got):
                        problems.append(
                            f"node {node_id}: settings.{setting_key}={want} but {node['class_type']} {input_key}={got}"
                        )
                elif str(want) != str(got):
                    problems.append(
                        f"node {node_id}: settings.{setting_key}={want!r} but {node['class_type']} {input_key}={got!r}"
                    )
    return problems


def validate_workflow(
    spec: WorkflowSpec,
    object_info: dict[str, Any] | None = None,
    models_root: Path | None = None,
) -> list[str]:
    """Run every offline check available and return a problem list."""
    problems = validate_links(spec)
    problems += validate_settings_consistency(spec)
    if object_info is not None:
        problems += validate_against_object_info(spec, object_info)
    if models_root is not None:
        problems += validate_model_files(spec, models_root)
    return problems

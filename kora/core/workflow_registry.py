"""Workflow registry — YAML-backed workflow records with Pydantic validation.

Reference: docs/29-comfyui-lifecycle.md, contracts/
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class WorkflowStatus(StrEnum):
    """Workflow validation lifecycle status."""

    EXPERIMENTAL = "EXPERIMENTAL"
    CANDIDATE = "CANDIDATE"
    VALIDATED = "VALIDATED"
    PRODUCTION = "PRODUCTION"
    DEPRECATED = "DEPRECATED"
    BLOCKED = "BLOCKED"


class WorkflowRecord(BaseModel):
    """A single workflow entry in the registry."""

    id: str
    capability: str  # image, video, lipsync, upscale
    backend: str = "comfyui"
    revision: str = "0.1"
    benchmark_status: WorkflowStatus = WorkflowStatus.EXPERIMENTAL
    target_hardware: str = "RTX5000-TURING-16GB"
    model_refs: list[str] = Field(default_factory=list)
    expected_vram_class: str | None = None
    license_notes: str | None = None
    known_issues: list[str] = Field(default_factory=list)
    validated_at: datetime | None = None


class WorkflowRegistry(BaseModel):
    """Top-level registry containing all workflow records."""

    workflows: list[WorkflowRecord] = Field(default_factory=list)

    def get(self, workflow_id: str) -> WorkflowRecord | None:
        """Find a workflow by ID."""
        for w in self.workflows:
            if w.id == workflow_id:
                return w
        return None

    def list_by_capability(self, capability: str) -> list[WorkflowRecord]:
        """Filter workflows by capability type."""
        return [w for w in self.workflows if w.capability == capability]

    def list_production(self) -> list[WorkflowRecord]:
        """Return only production-validated workflows."""
        return [w for w in self.workflows if w.benchmark_status == WorkflowStatus.PRODUCTION]

    def add(self, record: WorkflowRecord) -> None:
        """Add a workflow record (fails if duplicate ID)."""
        if self.get(record.id):
            raise ValueError(f"Duplicate workflow ID: {record.id}")
        self.workflows.append(record)


def load_workflow_registry(path: Path) -> WorkflowRegistry:
    """Load and validate a workflow registry YAML file."""
    if not path.exists():
        return WorkflowRegistry()
    raw = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    if data is None:
        return WorkflowRegistry()
    return WorkflowRegistry.model_validate(data)


def save_workflow_registry(registry: WorkflowRegistry, path: Path) -> None:
    """Save a workflow registry to YAML."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = registry.model_dump(mode="json", exclude_none=True)
    path.write_text(
        yaml.dump(data, default_flow_style=False, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )

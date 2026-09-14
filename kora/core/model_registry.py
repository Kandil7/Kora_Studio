"""Model registry — YAML-backed model records with Pydantic validation.

Reference: docs/14-model-management.md, contracts/model.schema.json
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class BenchmarkStatus(StrEnum):
    """Model benchmark lifecycle status."""

    EXPERIMENTAL = "EXPERIMENTAL"
    BENCHMARKING = "BENCHMARKING"
    VALIDATED = "VALIDATED"
    PRODUCTION = "PRODUCTION"
    DEPRECATED = "DEPRECATED"
    BLOCKED = "BLOCKED"


class ModelRecord(BaseModel):
    """A single model entry in the registry."""

    id: str
    provider: str
    source: str
    revision: str | None = None
    target_architectures: list[str] = Field(default_factory=list)
    expected_vram_class: str | None = None
    benchmark_status: BenchmarkStatus = BenchmarkStatus.EXPERIMENTAL
    quality_score: float | None = Field(None, ge=0.0, le=10.0)
    peak_vram_mb: int | None = Field(None, ge=0)
    license_notes: str | None = None
    validated_at: datetime | None = None


class ModelRegistry(BaseModel):
    """Top-level registry containing all model records."""

    models: list[ModelRecord] = Field(default_factory=list)

    def get(self, model_id: str) -> ModelRecord | None:
        """Find a model by ID."""
        for m in self.models:
            if m.id == model_id:
                return m
        return None

    def list_by_status(self, status: BenchmarkStatus) -> list[ModelRecord]:
        """Filter models by benchmark status."""
        return [m for m in self.models if m.benchmark_status == status]

    def list_production(self) -> list[ModelRecord]:
        """Return only production-validated models."""
        return self.list_by_status(BenchmarkStatus.PRODUCTION)

    def add(self, record: ModelRecord) -> None:
        """Add a model record (fails if duplicate ID)."""
        if self.get(record.id):
            raise ValueError(f"Duplicate model ID: {record.id}")
        self.models.append(record)


def load_model_registry(path: Path) -> ModelRegistry:
    """Load and validate a model registry YAML file."""
    if not path.exists():
        return ModelRegistry()
    raw = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    if data is None:
        return ModelRegistry()
    return ModelRegistry.model_validate(data)


def save_model_registry(registry: ModelRegistry, path: Path) -> None:
    """Save a model registry to YAML."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = registry.model_dump(mode="json", exclude_none=True)
    path.write_text(
        yaml.dump(data, default_flow_style=False, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )

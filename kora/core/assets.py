"""Asset registry — tracks all production artifacts (images, audio, video, etc).

Reference: docs/08-domain-model.md, contracts/artifact.schema.json
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field


class AssetType(StrEnum):
    """Types of production assets."""

    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    SUBTITLE = "subtitle"
    THUMBNAIL = "thumbnail"
    TIMELINE = "timeline"
    RENDER = "render"
    SCRIPT = "script"
    OTHER = "other"


class AssetStatus(StrEnum):
    """Asset lifecycle status."""

    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"
    BLOCKED = "blocked"


class Asset(BaseModel):
    """A single tracked production asset."""

    id: str
    type: AssetType
    episode_id: str | None = None
    character_id: str | None = None
    tags: list[str] = Field(default_factory=list)
    path: str
    version: int = 1
    source: str = ""  # producer name or "manual"
    license_ref: str | None = None
    checksum: str = ""
    status: AssetStatus = AssetStatus.ACTIVE
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    # Production tracking fields
    seed: int | None = None  # RNG seed used for generation
    prompt: str = ""  # prompt used to generate this asset
    prompt_version: str = ""  # version of the prompt template
    workflow: str = ""  # workflow ID used to generate
    workflow_version: str = ""  # commit/version of workflow
    character_id_ref: str | None = None  # which character this is for
    expression: str = ""  # expression if character asset
    shot_id: str | None = None  # which shot this belongs to
    qc_status: str = "pending"  # pending, passed, rejected
    qc_notes: str = ""
    # Plan Section 12: missing fields
    project: str = ""  # project name (e.g., "alam_el_kora")
    location: str = ""  # location reference
    outfit: str = ""  # approved outfit key for character
    universe: str = "alam_el_kora"  # universe identifier
    canon_status: str = "approved"  # approved, pending, rejected
    controls: dict[str, str] = Field(default_factory=dict)  # ComfyUI control mappings
    dimensions: str = ""  # e.g., "1024x1024"
    fps: float = 24.0  # frames per second


def compute_checksum(path: Path, algorithm: str = "sha256") -> str:
    """Compute file checksum."""
    h = hashlib.new(algorithm)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


class AssetRegistry:
    """Persistent asset registry with YAML storage and seed/version tracking.

    Stores assets in YAML files under a data directory, enabling
    cross-session asset lookup, seed reuse, and workflow versioning.
    """

    def __init__(self, data_dir: str = "projects/.kora/assets") -> None:
        self._data_dir = Path(data_dir)
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._assets: dict[str, Asset] = {}
        self._load_assets()

    def _load_assets(self) -> None:
        """Load all assets from YAML files on disk."""
        import yaml

        for asset_file in self._data_dir.glob("*.yaml"):
            try:
                data = asset_file.read_text(encoding="utf-8")
                loaded = yaml.safe_load(data)
                if isinstance(loaded, dict) and "assets" in loaded:
                    for asset_data in loaded["assets"]:
                        asset = Asset(**asset_data)
                        self._assets[asset.id] = asset
            except Exception:
                continue

    def _save_all(self) -> None:
        """Persist all assets to a single YAML file."""
        import yaml

        assets_data = [a.model_dump(mode="json", exclude_none=True) for a in self._assets.values()]
        output = {"assets": assets_data}
        output_file = self._data_dir / "registry.yaml"
        output_file.write_text(
            yaml.dump(output, default_flow_style=False, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )

    def add(self, asset: Asset) -> None:
        """Register an asset. Persists to disk. Raises ValueError on duplicate ID."""
        if asset.id in self._assets:
            raise ValueError(f"Duplicate asset ID: {asset.id}")
        self._assets[asset.id] = asset
        self._save_all()

    def get(self, asset_id: str) -> Asset | None:
        """Look up an asset by ID."""
        return self._assets.get(asset_id)

    def list_all(self) -> list[Asset]:
        """Return all assets."""
        return list(self._assets.values())

    def list_by_type(self, asset_type: AssetType) -> list[Asset]:
        """Filter assets by type."""
        return [a for a in self._assets.values() if a.type == asset_type]

    def list_by_episode(self, episode_id: str) -> list[Asset]:
        """Filter assets by episode."""
        return [a for a in self._assets.values() if a.episode_id == episode_id]

    def list_by_character(self, character_id: str) -> list[Asset]:
        """Filter assets by character."""
        return [a for a in self._assets.values() if a.character_id == character_id]

    def find_by_seed(self, seed: int) -> list[Asset]:
        """Find all assets generated with a specific seed."""
        return [a for a in self._assets.values() if a.seed == seed]

    def find_by_workflow(self, workflow: str) -> list[Asset]:
        """Find all assets generated with a specific workflow."""
        return [a for a in self._assets.values() if a.workflow == workflow]

    def find_approved(self) -> list[Asset]:
        """Find all approved assets."""
        return [
            a
            for a in self._assets.values()
            if a.status == AssetStatus.ACTIVE and a.qc_status == "passed"
        ]

    def update_qc(self, asset_id: str, status: str, notes: str = "") -> bool:
        """Update QC status for an asset."""
        asset = self._assets.get(asset_id)
        if asset is None:
            return False
        asset.qc_status = status
        asset.qc_notes = notes
        self._save_all()
        return True

    def remove(self, asset_id: str) -> bool:
        """Remove an asset. Returns True if found."""
        if asset_id in self._assets:
            del self._assets[asset_id]
            self._save_all()
            return True
        return False

    def count(self) -> int:
        return len(self._assets)


class ShotRegistry:
    """Registry for shot-to-asset mappings (Plan Section 12.2).

    Maps shot IDs to their required and generated assets.
    """

    def __init__(self) -> None:
        self._shots: dict[str, dict[str, list[str]]] = {}

    def register_shot(
        self,
        shot_id: str,
        required_assets: list[str] | None = None,
        generated_assets: list[str] | None = None,
    ) -> None:
        """Register a shot with its asset requirements."""
        self._shots[shot_id] = {
            "required": required_assets or [],
            "generated": generated_assets or [],
        }

    def add_generated_asset(self, shot_id: str, asset_id: str) -> None:
        """Add a generated asset to a shot."""
        if shot_id not in self._shots:
            self._shots[shot_id] = {"required": [], "generated": []}
        if asset_id not in self._shots[shot_id]["generated"]:
            self._shots[shot_id]["generated"].append(asset_id)

    def get_shot_assets(self, shot_id: str) -> dict[str, list[str]]:
        """Get all assets for a shot."""
        return self._shots.get(shot_id, {"required": [], "generated": []})

    def get_missing_assets(self, shot_id: str) -> list[str]:
        """Get required assets that haven't been generated yet."""
        shot = self._shots.get(shot_id, {})
        required = set(shot.get("required", []))
        generated = set(shot.get("generated", []))
        return sorted(required - generated)

    def is_shot_complete(self, shot_id: str) -> bool:
        """Check if all required assets for a shot have been generated."""
        return len(self.get_missing_assets(shot_id)) == 0

    def list_incomplete_shots(self) -> list[str]:
        """List all shots with missing assets."""
        return [sid for sid in self._shots if not self.is_shot_complete(sid)]

    def list_complete_shots(self) -> list[str]:
        """List all complete shots."""
        return [sid for sid in self._shots if self.is_shot_complete(sid)]

    def get_completion_stats(self) -> dict[str, int]:
        """Get completion statistics."""
        total = len(self._shots)
        complete = len(self.list_complete_shots())
        return {
            "total_shots": total,
            "complete": complete,
            "incomplete": total - complete,
            "completion_pct": round(complete / total * 100, 1) if total > 0 else 0.0,
        }

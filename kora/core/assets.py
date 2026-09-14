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


def compute_checksum(path: Path, algorithm: str = "sha256") -> str:
    """Compute file checksum."""
    h = hashlib.new(algorithm)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


class AssetRegistry:
    """In-memory asset collection with lookup methods."""

    def __init__(self) -> None:
        self._assets: dict[str, Asset] = {}

    def add(self, asset: Asset) -> None:
        """Register an asset. Fails on duplicate ID."""
        if asset.id in self._assets:
            raise ValueError(f"Duplicate asset ID: {asset.id}")
        self._assets[asset.id] = asset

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

    def remove(self, asset_id: str) -> bool:
        """Remove an asset. Returns True if found."""
        if asset_id in self._assets:
            del self._assets[asset_id]
            return True
        return False

    def count(self) -> int:
        return len(self._assets)

"""Character Bible — canonical source of truth for IP characters.

Reference: docs/03-brand-architecture.md, docs/08-domain-model.md
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class VoiceConfig(BaseModel):
    """Voice configuration for a character."""

    provider: str = "tbd"  # TTS provider name
    model: str = "tbd"
    speaker: str = "default"
    pitch: str | None = None
    speed: str | None = None
    sample_audio_path: str | None = None


class VisualConstraints(BaseModel):
    """Visual identity constraints for consistent generation."""

    art_style: str = "cartoon"
    color_palette: list[str] = Field(default_factory=list)
    facial_features: str = ""
    body_type: str = ""
    clothing: str = ""
    reference_images: list[str] = Field(default_factory=list)
    negative_prompt: str = ""


class CharacterBible(BaseModel):
    """Full character bible — the canonical identity for a character."""

    id: str
    name: str
    name_arabic: str | None = None
    tagline: str | None = None
    bible_version: str = "0.1"

    # Personality
    personality: str = ""
    catchphrases: list[str] = Field(default_factory=list)
    humor_style: str = ""
    relationships: dict[str, str] = Field(default_factory=dict)

    # Visual
    visual: VisualConstraints = Field(default_factory=VisualConstraints)

    # Voice
    voice: VoiceConfig = Field(default_factory=VoiceConfig)

    # Asset references
    asset_refs: list[str] = Field(default_factory=list)

    # Metadata
    created_at: str | None = None
    notes: str = ""


def load_bible(path: Path) -> CharacterBible:
    """Load a character bible from YAML."""
    raw = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    return CharacterBible.model_validate(data)


def save_bible(bible: CharacterBible, path: Path) -> None:
    """Save a character bible to YAML."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = bible.model_dump(mode="json", exclude_none=True)
    path.write_text(
        yaml.dump(data, default_flow_style=False, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )

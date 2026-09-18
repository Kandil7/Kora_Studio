"""Character consistency engine — maintains visual identity across episodes.

Handles:
- Character profiles with visual descriptions
- Reference image management
- Prompt templates for consistent generation
- Cross-episode identity tracking

Reference: docs/GOLDEN-EPISODE-CRITERIA.md
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field


class CharacterAppearance(BaseModel):
    """Visual appearance details for a character."""

    age_range: str = "30-40"
    gender: str = "male"
    skin_tone: str = "medium"
    hair_color: str = "black"
    hair_style: str = "short"
    eye_color: str = "brown"
    facial_hair: str = "none"
    build: str = "average"
    height: str = "average"


class CharacterOutfit(BaseModel):
    """Default outfit for a character."""

    name: str = "default"
    description: str = ""
    top: str = ""
    bottom: str = ""
    shoes: str = ""
    accessories: list[str] = Field(default_factory=list)


class CharacterProfile(BaseModel):
    """Complete character profile for consistent generation."""

    id: str
    name: str
    name_arabic: str = ""
    description: str = ""
    personality: str = ""
    appearance: CharacterAppearance = Field(default_factory=CharacterAppearance)
    outfits: list[CharacterOutfit] = Field(default_factory=list)
    reference_images: list[str] = Field(default_factory=list)  # Paths to reference images
    voice_id: str | None = None  # TTS voice mapping
    tags: list[str] = Field(default_factory=list)
    # ComfyUI generation fields
    prompt_prefix: str = ""  # Stable prompt prefix for character consistency
    negative_prompt: str = "real person, celebrity, real football logo, watermark, distorted face, extra fingers, blurry, photorealistic"
    approved_seeds: list[int] = Field(default_factory=list)  # seeds that produced good results
    expression_library: dict[str, str] = Field(
        default_factory=dict
    )  # {"angry": "furrowed brows...", ...}
    style_lock: str = "premium stylized 2D Arabic football motion-comic"  # locked art style

    @property
    def default_outfit(self) -> CharacterOutfit | None:
        return self.outfits[0] if self.outfits else None

    def get_outfit(self, name: str) -> CharacterOutfit | None:
        for outfit in self.outfits:
            if outfit.name == name:
                return outfit
        return None


class PromptTemplate(BaseModel):
    """Template for generating consistent character images."""

    character_id: str
    template: str
    variables: dict[str, str] = Field(default_factory=dict)
    negative_prompt: str = "blurry, low quality, distorted, deformed"

    def render(self, **kwargs: str) -> str:
        """Render template with variables."""
        result = self.template
        all_vars = {**self.variables, **kwargs}
        for key, value in all_vars.items():
            result = result.replace(f"{{{key}}}", value)
        return result


class CharacterRegistry:
    """Registry of all characters with consistency tracking.

    Ensures characters look the same across episodes by maintaining
    canonical appearance descriptions and reference images.
    """

    def __init__(self, data_dir: str = "projects/.kora/characters") -> None:
        self._data_dir = Path(data_dir)
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._characters: dict[str, CharacterProfile] = {}
        self._templates: dict[str, PromptTemplate] = {}
        self._load_characters()

    def _load_characters(self) -> None:
        """Load all character profiles from disk."""
        for profile_file in self._data_dir.glob("*.json"):
            try:
                data = profile_file.read_text(encoding="utf-8")
                profile = CharacterProfile.model_validate_json(data)
                self._characters[profile.id] = profile
            except Exception:
                continue

    def add_character(self, profile: CharacterProfile) -> Path:
        """Add or update a character profile."""
        self._characters[profile.id] = profile
        profile_file = self._data_dir / f"{profile.id}.json"
        profile_file.write_text(
            profile.model_dump_json(indent=2),
            encoding="utf-8",
        )
        return profile_file

    def get_character(self, character_id: str) -> CharacterProfile | None:
        """Get a character profile by ID."""
        return self._characters.get(character_id)

    def list_characters(self) -> list[CharacterProfile]:
        """List all registered characters."""
        return list(self._characters.values())

    def remove_character(self, character_id: str) -> bool:
        """Remove a character profile."""
        if character_id in self._characters:
            del self._characters[character_id]
            profile_file = self._data_dir / f"{character_id}.json"
            if profile_file.exists():
                profile_file.unlink()
            return True
        return False

    def add_reference_image(self, character_id: str, image_path: str) -> bool:
        """Add a reference image for a character."""
        profile = self._characters.get(character_id)
        if profile is None:
            return False
        if image_path not in profile.reference_images:
            profile.reference_images.append(image_path)
            self.add_character(profile)
        return True

    def add_template(self, template: PromptTemplate) -> None:
        """Add a prompt template for a character."""
        self._templates[template.character_id] = template

    def get_template(self, character_id: str) -> PromptTemplate | None:
        """Get prompt template for a character."""
        return self._templates.get(character_id)

    def generate_prompt(
        self,
        character_id: str,
        scene_description: str = "",
        outfit: str = "default",
        expression: str = "",
    ) -> str:
        """Generate a consistent prompt for a character.

        When prompt_prefix is set, uses it as the stable identity base.
        Otherwise builds from appearance fields.
        """
        profile = self._characters.get(character_id)
        if profile is None:
            return scene_description

        # Use prompt_prefix if defined (preferred for consistency)
        if profile.prompt_prefix:
            parts = [profile.prompt_prefix]
        else:
            # Build from appearance
            appearance = profile.appearance
            parts = [
                f"{appearance.gender} character",
                f"{appearance.age_range} years old",
                f"{appearance.skin_tone} skin",
                f"{appearance.hair_color} hair, {appearance.hair_style}",
                f"{appearance.eye_color} eyes",
            ]

        # Add outfit
        outfit_obj = profile.get_outfit(outfit)
        if outfit_obj and outfit_obj.description:
            parts.append(f"wearing {outfit_obj.description}")

        # Add expression from expression library
        if expression and profile.expression_library:
            expr = profile.expression_library.get(expression, "")
            if expr:
                parts.append(expr)
        elif expression:
            parts.append(f"{expression} expression")

        # Add scene
        if scene_description:
            parts.append(scene_description)

        # Add style lock
        if profile.style_lock:
            parts.append(profile.style_lock)

        return ", ".join(parts)

    def get_negative_prompt(self, character_id: str) -> str:
        """Get the negative prompt for a character."""
        profile = self._characters.get(character_id)
        if profile is None:
            return "blurry, low quality, distorted"
        return profile.negative_prompt

    def get_master_reference(self, character_id: str) -> str | None:
        """Get the first reference image for a character (master reference)."""
        profile = self._characters.get(character_id)
        if profile is None or not profile.reference_images:
            return None
        return profile.reference_images[0]

    def get_consistency_report(self) -> dict[str, dict]:
        """Generate consistency report for all characters."""
        report: dict[str, dict] = {}
        for char_id, profile in self._characters.items():
            report[char_id] = {
                "name": profile.name,
                "has_appearance": bool(profile.appearance),
                "outfit_count": len(profile.outfits),
                "reference_images": len(profile.reference_images),
                "has_voice": profile.voice_id is not None,
            }
        return report

    def validate_consistency(self, character_id: str) -> list[str]:
        """Validate character has enough data for consistent generation."""
        issues: list[str] = []
        profile = self._characters.get(character_id)
        if profile is None:
            return ["Character not found"]

        if not profile.appearance:
            issues.append("No appearance defined")
        if not profile.outfits:
            issues.append("No outfits defined")
        if len(profile.reference_images) < 3:
            issues.append(f"Only {len(profile.reference_images)} reference images (recommend 3+)")
        if not profile.voice_id:
            issues.append("No voice ID assigned")

        return issues

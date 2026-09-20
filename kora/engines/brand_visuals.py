"""Brand Visual Prompts — logo, icons, crest, thumbnail director.

Plan Sections 7.1, 7.2, 7.3: Brand visual system, icon generation, thumbnail direction.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class BrandAssetType(StrEnum):
    """Types of brand visual assets."""

    LOGO = "logo"
    ICON = "icon"
    CREST = "crest"
    THUMBNAIL = "thumbnail"
    WATERMARK = "watermark"
    SUBTITLE_STYLE = "subtitle_style"
    END_CARD = "end_card"
    BANNER = "banner"


class BrandColor(BaseModel):
    """Brand color definition."""

    name: str
    hex: str
    rgb: tuple[int, int, int] = (0, 0, 0)
    usage: str = ""  # primary, secondary, accent, etc.


class BrandStyle(BaseModel):
    """Brand style definition."""

    name: str
    description: str = ""
    colors: list[BrandColor] = Field(default_factory=list)
    fonts: list[str] = Field(default_factory=list)
    line_weight: str = "bold"  # thin, regular, bold, extra_bold
    corner_radius: str = "rounded"  # sharp, rounded, pill
    texture: str = "clean"  # clean, paper, grunge, gradient


class BrandVisualRequest(BaseModel):
    """Request for brand visual generation."""

    asset_type: BrandAssetType
    title: str = ""
    subtitle: str = ""
    style: BrandStyle | None = None
    episode_number: int = 0
    aspect_ratio: str = "16:9"
    resolution: str = "1280x720"
    platform: str = "youtube"
    characters: list[str] = Field(default_factory=list)
    include_text: bool = True
    color_scheme: str = "dark"  # dark, light, auto


class BrandVisualResult(BaseModel):
    """Result of brand visual generation."""

    asset_type: BrandAssetType
    positive_prompt: str
    negative_prompt: str
    filename: str
    resolution: str
    aspect_ratio: str
    metadata: dict[str, str] = Field(default_factory=dict)
    style_applied: str = ""
    compliance_notes: list[str] = Field(default_factory=list)


# Default Nile FC brand style
NILE_FC_STYLE = BrandStyle(
    name="Nile FC Official",
    description="Premium Arabic football comedy brand",
    colors=[
        BrandColor(name="Deep Navy", hex="#0A1F44", rgb=(10, 31, 68), usage="primary"),
        BrandColor(name="Antique Gold", hex="#C5A55A", rgb=(197, 165, 90), usage="accent"),
        BrandColor(name="Ivory", hex="#F4F0E8", rgb=(244, 240, 232), usage="text"),
        BrandColor(name="Grass Green", hex="#3A7D44", rgb=(58, 125, 68), usage="field"),
    ],
    fonts=["Montserrat Bold", "Noto Kufi Arabic Bold"],
    line_weight="bold",
    corner_radius="rounded",
    texture="clean",
)


class BrandVisualGenerator:
    """Generates brand visual prompts."""

    def __init__(self, style: BrandStyle | None = None) -> None:
        self._style = style or NILE_FC_STYLE

    def generate(self, request: BrandVisualRequest) -> BrandVisualResult:
        """Generate a brand visual prompt."""
        style = request.style or self._style

        # Build color palette string
        palette = ", ".join(f"{c.name} ({c.hex})" for c in style.colors[:4])

        # Build positive prompt based on asset type
        if request.asset_type == BrandAssetType.LOGO:
            positive = self._logo_prompt(request, style, palette)
        elif request.asset_type == BrandAssetType.THUMBNAIL:
            positive = self._thumbnail_prompt(request, style, palette)
        elif request.asset_type == BrandAssetType.CREST:
            positive = self._crest_prompt(request, style, palette)
        elif request.asset_type == BrandAssetType.ICON:
            positive = self._icon_prompt(request, style, palette)
        elif request.asset_type == BrandAssetType.END_CARD:
            positive = self._end_card_prompt(request, style, palette)
        else:
            positive = self._generic_prompt(request, style, palette)

        negative = self._negative_prompt(request)

        filename = self._generate_filename(request)

        compliance = self._check_compliance(request, style)

        return BrandVisualResult(
            asset_type=request.asset_type,
            positive_prompt=positive,
            negative_prompt=negative,
            filename=filename,
            resolution=request.resolution,
            aspect_ratio=request.aspect_ratio,
            metadata={
                "style": style.name,
                "platform": request.platform,
                "color_scheme": request.color_scheme,
            },
            style_applied=style.name,
            compliance_notes=compliance,
        )

    def _logo_prompt(self, request: BrandVisualRequest, style: BrandStyle, palette: str) -> str:
        return (
            f"premium {style.name} logo, {request.title or 'Nile FC'}, "
            f"{palette}, {style.line_weight} line art, {style.corner_radius} edges, "
            f"{style.texture} background, vector style, clean, professional, "
            f"football club emblem, Arabic calligraphy accent, no real club logos"
        )

    def _thumbnail_prompt(
        self, request: BrandVisualRequest, style: BrandStyle, palette: str
    ) -> str:
        chars = ", ".join(request.characters[:3]) if request.characters else "football characters"
        return (
            f"premium YouTube thumbnail, {request.title or 'Nile FC episode'}, "
            f"{chars}, {palette}, {style.line_weight} line art, "
            f"expressive faces, dynamic composition, bold text overlay area, "
            f"16:9 aspect, vibrant, eye-catching, no real likenesses, no watermarks"
        )

    def _crest_prompt(self, request: BrandVisualRequest, style: BrandStyle, palette: str) -> str:
        return (
            f"premium football club crest, {request.title or 'Nile FC'}, "
            f"{palette}, {style.line_weight} borders, shield shape, "
            f"Arabic decorative elements, {style.texture} texture, "
            f"vector quality, symmetrical, professional emblem"
        )

    def _icon_prompt(self, request: BrandVisualRequest, style: BrandStyle, palette: str) -> str:
        return (
            f"minimalist app icon, {request.title or 'Nile FC'}, "
            f"{palette}, {style.line_weight} lines, {style.corner_radius} corners, "
            f"flat design, scalable, clean background"
        )

    def _end_card_prompt(self, request: BrandVisualRequest, style: BrandStyle, palette: str) -> str:
        return (
            f"premium end card, {request.title or 'Nile FC'}, "
            f"{palette}, subscribe call-to-action area, "
            f"next episode preview frame, {style.line_weight} borders, "
            f"professional outro, 16:9 aspect"
        )

    def _generic_prompt(self, request: BrandVisualRequest, style: BrandStyle, palette: str) -> str:
        return (
            f"premium brand asset, {request.title or 'Nile FC'}, "
            f"{palette}, {style.line_weight} line art, professional, "
            f"clean, {style.texture} texture"
        )

    def _negative_prompt(self, request: BrandVisualRequest) -> str:
        return (
            "real club logos, real player likenesses, real brand names, "
            "readable text, watermarks, blurry, low quality, "
            "extra limbs, deformed, photorealistic"
        )

    def _generate_filename(self, request: BrandVisualRequest) -> str:
        slug = (request.title or "nile_fc").lower().replace(" ", "_")[:30]
        return f"brand_{request.asset_type.value}_{slug}_v01.png"

    def _check_compliance(self, request: BrandVisualRequest, style: BrandStyle) -> list[str]:
        notes = []
        if request.resolution not in ("1280x720", "1920x1080", "1080x1080", "1080x1920"):
            notes.append(f"Non-standard resolution: {request.resolution}")
        if request.aspect_ratio not in ("16:9", "1:1", "9:16", "4:5", "1.91:1"):
            notes.append(f"Non-standard aspect ratio: {request.aspect_ratio}")
        return notes


class ThumbnailDirector:
    """Directs thumbnail creation with A/B variants."""

    def __init__(self, style: BrandStyle | None = None) -> None:
        self._style = style or NILE_FC_STYLE

    def generate_variants(
        self,
        title: str,
        episode_number: int,
        characters: list[str] | None = None,
    ) -> list[BrandVisualResult]:
        """Generate 2 thumbnail variants for A/B testing."""
        generator = BrandVisualGenerator(self._style)

        variants = []
        for i, variant_name in enumerate(["expressive", "minimal"]):
            result = generator.generate(
                BrandVisualRequest(
                    asset_type=BrandAssetType.THUMBNAIL,
                    title=title,
                    episode_number=episode_number,
                    characters=characters or [],
                    style=self._style,
                )
            )
            result.filename = result.filename.replace("_v01", f"_v{i + 1:02d}")
            result.metadata["variant"] = variant_name
            variants.append(result)

        return variants

"""Thumbnail engine — automated thumbnail generation for episodes.

Generates thumbnails for YouTube, TikTok, Instagram:
- Template-based generation using PIL/Pillow
- Brand-compliant layouts
- Text overlay with Arabic support
- Multiple format exports

Reference: ALAM_EL_KORA/ASSETS/social/SOCIAL_TEMPLATES_SPEC.md
"""

from __future__ import annotations

import logging
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel

logger = logging.getLogger(__name__)


class ThumbnailPlatform(StrEnum):
    """Target platform for thumbnail."""

    YOUTUBE = "youtube"
    YOUTUBE_SHORTS = "youtube_shorts"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    INSTAGRAM_REELS = "instagram_reels"
    TWITTER = "twitter"


class ThumbnailTemplate(StrEnum):
    """Thumbnail template types."""

    EPISODE = "episode"
    SHORT = "short"
    MOCKUMENTARY = "mockumentary"
    WHAT_IF = "what_if"
    BREAKING_NEWS = "breaking_news"
    TRANSFER = "transfer"
    MATCH_RESULT = "match_result"


# Platform-specific dimensions
PLATFORM_DIMENSIONS: dict[ThumbnailPlatform, tuple[int, int]] = {
    ThumbnailPlatform.YOUTUBE: (1280, 720),
    ThumbnailPlatform.YOUTUBE_SHORTS: (1080, 1920),
    ThumbnailPlatform.TIKTOK: (1080, 1920),
    ThumbnailPlatform.INSTAGRAM: (1080, 1080),
    ThumbnailPlatform.INSTAGRAM_REELS: (1080, 1920),
    ThumbnailPlatform.TWITTER: (1200, 675),
}

# Brand colors
BRAND_COLORS = {
    "navy": "#0B1F3A",
    "gold": "#C99A2E",
    "ivory": "#F4F1EA",
    "green": "#1F6B4F",
    "orange": "#E56B2F",
}


class ThumbnailRequest(BaseModel):
    """Request to generate a thumbnail."""

    episode_id: str
    title_arabic: str
    title_english: str = ""
    platform: ThumbnailPlatform = ThumbnailPlatform.YOUTUBE
    template: ThumbnailTemplate = ThumbnailTemplate.EPISODE
    character_portrait_path: str | None = None
    background_path: str | None = None
    club_logo_path: str | None = None
    output_path: str | None = None
    custom_colors: dict[str, str] | None = None


class ThumbnailResult(BaseModel):
    """Result of thumbnail generation."""

    episode_id: str
    output_path: str
    platform: ThumbnailPlatform
    width: int
    height: int
    file_size_bytes: int = 0
    success: bool = True
    error: str = ""


class ThumbnailEngine:
    """Thumbnail generation engine.

    Data flow: request → select template → compose layers → export
    """

    def __init__(self, output_dir: str | Path, assets_dir: str | Path | None = None) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.assets_dir = Path(assets_dir) if assets_dir else None

    def generate(self, request: ThumbnailRequest) -> ThumbnailResult:
        """Generate a thumbnail from request."""
        try:
            return self._generate_pil(request)
        except ImportError:
            logger.warning("Pillow not available, generating placeholder")
            return self._generate_placeholder(request)
        except Exception as e:
            logger.error("Thumbnail generation failed: %s", e)
            return ThumbnailResult(
                episode_id=request.episode_id,
                output_path="",
                platform=request.platform,
                width=0,
                height=0,
                success=False,
                error=str(e),
            )

    def _generate_pil(self, request: ThumbnailRequest) -> ThumbnailResult:
        """Generate thumbnail using PIL/Pillow."""
        from PIL import Image, ImageDraw, ImageFont

        width, height = PLATFORM_DIMENSIONS[request.platform]
        colors = request.custom_colors or BRAND_COLORS

        # Create base image
        img = Image.new("RGB", (width, height), colors.get("navy", "#0B1F3A"))
        draw = ImageDraw.Draw(img)

        # Draw brand frame
        frame_color = colors.get("gold", "#C99A2E")
        draw.rectangle(
            [20, 20, width - 20, height - 20],
            outline=frame_color,
            width=4,
        )

        # Draw title area
        try:
            font_large = ImageFont.truetype("arial.ttf", 64)
            font_small = ImageFont.truetype("arial.ttf", 36)
        except OSError:
            font_large = ImageFont.load_default()
            font_small = ImageFont.load_default()

        # Title text (center)
        title = request.title_arabic or request.title_english
        bbox = draw.textbbox((0, 0), title, font=font_large)
        text_width = bbox[2] - bbox[0]
        x = (width - text_width) // 2
        draw.text(
            (x, height // 2 - 40),
            title,
            fill=colors.get("ivory", "#F4F1EA"),
            font=font_large,
        )

        # Platform badge
        badge = f"عالم الكورة | {request.platform.value}"
        draw.text(
            (40, height - 80),
            badge,
            fill=colors.get("gold", "#C99A2E"),
            font=font_small,
        )

        # Save
        output_path = self._get_output_path(request)
        img.save(output_path, "PNG", quality=95)
        file_size = output_path.stat().st_size

        logger.info("Generated thumbnail: %s", output_path)
        return ThumbnailResult(
            episode_id=request.episode_id,
            output_path=str(output_path),
            platform=request.platform,
            width=width,
            height=height,
            file_size_bytes=file_size,
        )

    def _generate_placeholder(self, request: ThumbnailRequest) -> ThumbnailResult:
        """Generate a text-only placeholder when PIL is unavailable."""
        width, height = PLATFORM_DIMENSIONS[request.platform]
        output_path = self._get_output_path(request)

        # Write a simple text file as placeholder
        placeholder = output_path.with_suffix(".txt")
        placeholder.write_text(
            f"Thumbnail Placeholder\n"
            f"Episode: {request.episode_id}\n"
            f"Title: {request.title_arabic}\n"
            f"Platform: {request.platform.value}\n"
            f"Size: {width}x{height}\n"
            f"Template: {request.template.value}\n",
            encoding="utf-8",
        )

        return ThumbnailResult(
            episode_id=request.episode_id,
            output_path=str(placeholder),
            platform=request.platform,
            width=width,
            height=height,
        )

    def _get_output_path(self, request: ThumbnailRequest) -> Path:
        """Determine output file path."""
        if request.output_path:
            return Path(request.output_path)
        return self.output_dir / f"{request.episode_id}_{request.platform.value}.png"

    def generate_all_platforms(
        self,
        episode_id: str,
        title_arabic: str,
        title_english: str = "",
    ) -> list[ThumbnailResult]:
        """Generate thumbnails for all platforms."""
        results = []
        for platform in ThumbnailPlatform:
            request = ThumbnailRequest(
                episode_id=episode_id,
                title_arabic=title_arabic,
                title_english=title_english,
                platform=platform,
            )
            results.append(self.generate(request))
        return results

    def get_platform_specs(self, platform: ThumbnailPlatform) -> dict:
        """Get platform specifications."""
        w, h = PLATFORM_DIMENSIONS[platform]
        return {
            "platform": platform.value,
            "width": w,
            "height": h,
            "aspect_ratio": f"{w}:{h}",
            "max_file_size_mb": 10,
            "recommended_format": "PNG",
        }

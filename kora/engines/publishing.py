"""Publishing Enhancements — disclaimer, metadata prompts, platform optimization.

Plan Sections 8.1, 8.2, 8.3: Publishing metadata, disclaimer system,
platform-specific optimization.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class Platform(StrEnum):
    """Target publishing platforms."""

    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM_REELS = "instagram_reels"
    INSTAGRAM_POST = "instagram_post"
    TWITTER = "twitter"
    THREADS = "threads"
    SNAPCHAT = "snapchat"


class DisclaimerType(StrEnum):
    """Types of disclaimers."""

    FICTIONAL = "fictional"
    PARODY = "parody"
    NO_REAL_CLUBS = "no_real_clubs"
    NO_REAL_LIKENESS = "no_real_likeness"
    AI_GENERATED = "ai_generated"
    SATIRE = "satire"


class PublishingMetadata(BaseModel):
    """Publishing metadata for a platform."""

    platform: Platform
    title: str
    description: str
    tags: list[str] = Field(default_factory=list)
    hashtags: list[str] = Field(default_factory=list)
    category: str = ""
    language: str = "ar"
    visibility: str = "public"
    scheduled_time: str = ""
    thumbnail_text: str = ""


class PlatformConfig(BaseModel):
    """Platform-specific configuration."""

    platform: Platform
    max_title_length: int = 100
    max_description_length: int = 5000
    max_tags: int = 15
    max_hashtags: int = 30
    supported_languages: list[str] = Field(default_factory=lambda: ["ar", "en"])
    aspect_ratios: list[str] = Field(default_factory=lambda: ["16:9", "9:16", "1:1"])
    max_duration_seconds: float = 0.0  # 0 = unlimited


class PublishingRequest(BaseModel):
    """Request for publishing metadata generation."""

    episode_id: str
    title: str
    description: str = ""
    characters: list[str] = Field(default_factory=list)
    platforms: list[Platform] = Field(default_factory=list)
    episode_number: int = 0
    season: int = 1
    is_premiere: bool = False
    language: str = "ar"


class PublishingResult(BaseModel):
    """Result of publishing metadata generation."""

    episode_id: str
    metadata: list[PublishingMetadata] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    seo_keywords: list[str] = Field(default_factory=list)
    posting_schedule: dict[str, str] = Field(default_factory=dict)


# Platform configurations
PLATFORM_CONFIGS: dict[Platform, PlatformConfig] = {
    Platform.YOUTUBE: PlatformConfig(
        platform=Platform.YOUTUBE,
        max_title_length=100,
        max_description_length=5000,
        max_tags=15,
        max_hashtags=30,
        aspect_ratios=["16:9", "9:16", "1:1"],
        max_duration_seconds=43200,
    ),
    Platform.TIKTOK: PlatformConfig(
        platform=Platform.TIKTOK,
        max_title_length=150,
        max_description_length=2200,
        max_tags=10,
        max_hashtags=20,
        aspect_ratios=["9:16"],
        max_duration_seconds=600,
    ),
    Platform.INSTAGRAM_REELS: PlatformConfig(
        platform=Platform.INSTAGRAM_REELS,
        max_title_length=150,
        max_description_length=2200,
        max_tags=30,
        max_hashtags=30,
        aspect_ratios=["9:16"],
        max_duration_seconds=90,
    ),
    Platform.TWITTER: PlatformConfig(
        platform=Platform.TWITTER,
        max_title_length=280,
        max_description_length=280,
        max_tags=5,
        max_hashtags=10,
        aspect_ratios=["16:9", "1:1"],
        max_duration_seconds=140,
    ),
    Platform.THREADS: PlatformConfig(
        platform=Platform.THREADS,
        max_title_length=500,
        max_description_length=500,
        max_tags=10,
        max_hashtags=10,
        aspect_ratios=["16:9", "1:1", "9:16"],
    ),
    Platform.SNAPCHAT: PlatformConfig(
        platform=Platform.SNAPCHAT,
        max_title_length=80,
        max_description_length=200,
        max_tags=5,
        max_hashtags=5,
        aspect_ratios=["9:16"],
        max_duration_seconds=60,
    ),
}


class PublishingOptimizer:
    """Generates optimized publishing metadata."""

    def __init__(self) -> None:
        self._configs = PLATFORM_CONFIGS

    def generate(self, request: PublishingRequest) -> PublishingResult:
        """Generate publishing metadata for all requested platforms."""
        result = PublishingResult(episode_id=request.episode_id)

        platforms = request.platforms or [Platform.YOUTUBE, Platform.TIKTOK]

        for platform in platforms:
            metadata = self._generate_platform_metadata(request, platform)
            result.metadata.append(metadata)

        result.disclaimers = self._generate_disclaimers(request)
        result.seo_keywords = self._generate_seo_keywords(request)
        result.posting_schedule = self._generate_schedule(request)

        return result

    def _generate_platform_metadata(
        self, request: PublishingRequest, platform: Platform
    ) -> PublishingMetadata:
        """Generate metadata for a specific platform."""
        config = self._configs.get(platform, PlatformConfig(platform=platform))

        title = self._truncate(request.title, config.max_title_length)
        description = self._generate_description(request, platform)
        tags = self._generate_tags(request, config.max_tags)
        hashtags = self._generate_hashtags(request, config.max_hashtags)

        return PublishingMetadata(
            platform=platform,
            title=title,
            description=self._truncate(description, config.max_description_length),
            tags=tags,
            hashtags=hashtags,
            category="Entertainment" if platform == Platform.YOUTUBE else "Comedy",
            language=request.language,
        )

    def _generate_description(self, request: PublishingRequest, platform: Platform) -> str:
        """Generate platform-specific description."""
        base = request.description or f"Episode {request.episode_number} of Al Am El Kora"

        parts = [base]

        if request.characters:
            parts.append(f"Characters: {', '.join(request.characters)}")

        if platform == Platform.YOUTUBE:
            parts.append("\n#AlAmElKora #NileFC #Comedy")
            parts.append("\nSubscribe for more episodes!")
        elif platform == Platform.TIKTOK:
            parts.append("\n#fyp #comedy #arabic")

        return "\n".join(parts)

    def _generate_tags(self, request: PublishingRequest, max_tags: int) -> list[str]:
        """Generate relevant tags."""
        tags = ["arabic comedy", "football", "animation", "al am el kora"]
        if request.characters:
            tags.extend([f"{c} comedy" for c in request.characters[:3]])
        if request.episode_number:
            tags.append(f"episode {request.episode_number}")
        return tags[:max_tags]

    def _generate_hashtags(self, request: PublishingRequest, max_hashtags: int) -> list[str]:
        """Generate relevant hashtags."""
        hashtags = ["#AlAmElKora", "#NileFC", "#ArabicComedy", "#Football"]
        if request.characters:
            hashtags.extend([f"#{c.title()}" for c in request.characters[:3]])
        return hashtags[:max_hashtags]

    def _generate_disclaimers(self, request: PublishingRequest) -> list[str]:
        """Generate required disclaimers."""
        return [
            DisclaimerType.FICTIONAL.value,
            DisclaimerType.NO_REAL_CLUBS.value,
            DisclaimerType.NO_REAL_LIKENESS.value,
            DisclaimerType.AI_GENERATED.value,
        ]

    def _generate_seo_keywords(self, request: PublishingRequest) -> list[str]:
        """Generate SEO keywords."""
        keywords = [
            "arabic comedy",
            "football comedy",
            "animated series",
            "nile fc",
            "al am el kora",
            "arabic animation",
        ]
        if request.characters:
            keywords.extend([f"{c} comedy" for c in request.characters])
        return keywords

    def _generate_schedule(self, request: PublishingRequest) -> dict[str, str]:
        """Generate posting schedule."""
        return {
            "youtube": "friday_8pm_cairo",
            "tiktok": "friday_6pm_cairo",
            "instagram": "friday_7pm_cairo",
            "twitter": "friday_9pm_cairo",
        }

    def _truncate(self, text: str, max_length: int) -> str:
        if len(text) <= max_length:
            return text
        return text[: max_length - 3] + "..."


class DisclaimerGenerator:
    """Generates disclaimers for content."""

    DISCLAIMER_TEXTS = {
        DisclaimerType.FICTIONAL: (
            "All characters, clubs, and events in this content are entirely fictional. "
            "Any resemblance to real persons, clubs, or events is purely coincidental."
        ),
        DisclaimerType.NO_REAL_CLUBS: (
            "This content does not feature any real football clubs, logos, or trademarks. "
            "All club names and logos are fictional creations."
        ),
        DisclaimerType.NO_REAL_LIKENESS: (
            "No real person's likeness has been used in this content. "
            "All characters are original fictional creations."
        ),
        DisclaimerType.AI_GENERATED: (
            "This content was created with AI assistance. "
            "All visuals, audio, and scripts were generated using AI tools."
        ),
        DisclaimerType.PARODY: (
            "This content is a parody and is not intended to represent real events, "
            "persons, or organizations. It is protected under fair use/parody laws."
        ),
        DisclaimerType.SATIRE: (
            "This content is satirical in nature and should not be taken as factual. "
            "It is intended for entertainment purposes only."
        ),
    }

    def generate(self, types: list[DisclaimerType]) -> dict[str, str]:
        """Generate disclaimer texts."""
        return {dtype.value: self.DISCLAIMER_TEXTS.get(dtype, "") for dtype in types}

    def generate_default(self) -> str:
        """Generate default disclaimer block."""
        defaults = [
            DisclaimerType.FICTIONAL,
            DisclaimerType.NO_REAL_CLUBS,
            DisclaimerType.AI_GENERATED,
        ]
        texts = self.generate(defaults)
        return "\n\n".join(texts.values())

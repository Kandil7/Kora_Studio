"""Content Multiplier — event-to-multi-format, idea scorer, trend triage.

Plan Sections 9.1, 9.2, 9.3: Content multiplier, idea scoring, trend triage.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class OutputFormat(StrEnum):
    """Multi-format output types."""

    FULL_EPISODE = "full_episode"
    SHORT_CLIP = "short_clip"
    THUMBNAIL = "thumbnail"
    SOCIAL_POST = "social_post"
    BEHIND_THE_SCENES = "behind_the_scenes"
    REACTION_CLIP = "reaction_clip"
    QUOTE_CARD = "quote_card"
    POLL = "poll"
    THREAD = "thread"


class Platform(StrEnum):
    """Target platforms."""

    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    TWITTER = "twitter"
    THREADS = "threads"


class IdeaScore(BaseModel):
    """Score for a content idea."""

    virality: float = 0.0  # 0-10
    brand_alignment: float = 0.0  # 0-10
    effort: float = 0.0  # 0-10 (lower = easier)
    trend_relevance: float = 0.0  # 0-10
    audience_fit: float = 0.0  # 0-10
    total: float = 0.0

    def compute_total(self) -> float:
        self.total = (
            self.virality * 0.3
            + self.brand_alignment * 0.2
            + (10 - self.effort) * 0.2
            + self.trend_relevance * 0.15
            + self.audience_fit * 0.15
        )
        return round(self.total, 2)


class ContentEvent(BaseModel):
    """A content event to be multiplied."""

    event_id: str
    title: str
    description: str = ""
    characters: list[str] = Field(default_factory=list)
    location: str = ""
    emotion: str = "neutral"
    keywords: list[str] = Field(default_factory=list)
    platforms: list[Platform] = Field(default_factory=list)
    is_breaking: bool = False


class MultiFormatOutput(BaseModel):
    """A single format output specification."""

    format: OutputFormat
    platform: Platform
    title: str
    description: str = ""
    duration_seconds: float = 0.0
    resolution: str = ""
    aspect_ratio: str = ""
    prompt: str = ""
    metadata: dict[str, str] = Field(default_factory=dict)
    priority: int = 0  # 0=low, 1=medium, 2=high


class ContentMultiplierResult(BaseModel):
    """Result of content multiplication."""

    event: ContentEvent
    outputs: list[MultiFormatOutput] = Field(default_factory=list)
    estimated_total_hours: float = 0.0
    estimated_hours_by_stage: dict[str, float] = Field(default_factory=dict)
    priority_score: float = 0.0
    warnings: list[str] = Field(default_factory=list)

    @property
    def output_count(self) -> int:
        return len(self.outputs)

    @property
    def high_priority_count(self) -> int:
        return sum(1 for o in self.outputs if o.priority == 2)


class IdeaScorer:
    """Scores content ideas for viability."""

    def score(self, event: ContentEvent, trend_data: dict[str, Any] | None = None) -> IdeaScore:
        """Score a content idea."""
        score = IdeaScore()

        # Virality: based on emotion and keywords
        emotion_virality = {
            "angry": 7,
            "happy": 8,
            "sarcastic": 9,
            "surprised": 7,
            "neutral": 4,
            "sad": 3,
            "proud": 6,
            "scared": 5,
        }
        score.virality = emotion_virality.get(event.emotion, 5)
        if len(event.keywords) >= 3:
            score.virality = min(10, score.virality + 1)

        # Brand alignment
        brand_keywords = {"nile", "cup", "football", "comedy", "arabic"}
        matches = len(set(event.keywords) & brand_keywords)
        score.brand_alignment = min(10, 5 + matches * 1.5)

        # Effort: based on complexity
        score.effort = 3 + len(event.characters) * 0.5
        if event.is_breaking:
            score.effort = max(1, score.effort - 2)

        # Trend relevance
        if trend_data:
            trending = trend_data.get("trending_keywords", [])
            overlap = len(set(event.keywords) & set(trending))
            score.trend_relevance = min(10, 3 + overlap * 2)
        else:
            score.trend_relevance = 5.0

        # Audience fit
        score.audience_fit = 7.0 if event.characters else 5.0

        score.compute_total()
        return score


class ContentMultiplier:
    """Multiplies content into multiple formats."""

    def multiply(self, event: ContentEvent) -> ContentMultiplierResult:
        """Generate multi-format outputs from a single event."""
        result = ContentMultiplierResult(event=event)
        platforms = event.platforms or [Platform.YOUTUBE, Platform.TIKTOK]

        for platform in platforms:
            result.outputs.extend(self._generate_platform_outputs(event, platform))

        # Calculate total estimated hours
        result.estimated_hours_by_stage = self._estimate_hours(result.outputs)

        return result

    def _generate_platform_outputs(
        self, event: ContentEvent, platform: Platform
    ) -> list[MultiFormatOutput]:
        """Generate outputs for a specific platform."""
        outputs = []

        if platform == Platform.YOUTUBE:
            outputs.append(
                MultiFormatOutput(
                    format=OutputFormat.FULL_EPISODE,
                    platform=platform,
                    title=f"[Full Episode] {event.title}",
                    description=event.description,
                    duration_seconds=120.0,
                    resolution="1920x1080",
                    aspect_ratio="16:9",
                    priority=2,
                )
            )
            outputs.append(
                MultiFormatOutput(
                    format=OutputFormat.THUMBNAIL,
                    platform=platform,
                    title=f"[Thumbnail] {event.title}",
                    resolution="1280x720",
                    aspect_ratio="16:9",
                    priority=1,
                )
            )

        elif platform == Platform.TIKTOK:
            outputs.append(
                MultiFormatOutput(
                    format=OutputFormat.SHORT_CLIP,
                    platform=platform,
                    title=f"[Short] {event.title}",
                    description=event.description[:100],
                    duration_seconds=30.0,
                    resolution="1080x1920",
                    aspect_ratio="9:16",
                    priority=2,
                )
            )

        elif platform == Platform.INSTAGRAM:
            outputs.append(
                MultiFormatOutput(
                    format=OutputFormat.SOCIAL_POST,
                    platform=platform,
                    title=f"[IG Post] {event.title}",
                    resolution="1080x1080",
                    aspect_ratio="1:1",
                    priority=1,
                )
            )

        elif platform == Platform.TWITTER:
            outputs.append(
                MultiFormatOutput(
                    format=OutputFormat.THREAD,
                    platform=platform,
                    title=f"[Thread] {event.title}",
                    description=event.description[:280],
                    priority=1,
                )
            )

        # Common outputs for all platforms
        outputs.append(
            MultiFormatOutput(
                format=OutputFormat.QUOTE_CARD,
                platform=platform,
                title=f"[Quote] {event.title}",
                resolution="1200x628",
                aspect_ratio="1.91:1",
                priority=0,
            )
        )

        return outputs

    def _estimate_hours(self, outputs: list[MultiFormatOutput]) -> dict[str, float]:
        hours = {}
        for output in outputs:
            if output.format == OutputFormat.FULL_EPISODE:
                hours["full_episode"] = hours.get("full_episode", 0) + 8.0
            elif output.format == OutputFormat.SHORT_CLIP:
                hours["short_clips"] = hours.get("short_clips", 0) + 1.5
            elif output.format == OutputFormat.THUMBNAIL:
                hours["thumbnails"] = hours.get("thumbnails", 0) + 0.5
            else:
                hours["social"] = hours.get("social", 0) + 0.25
        return hours


class TrendTriage:
    """Triages content ideas based on trend relevance."""

    def triage(
        self, ideas: list[ContentEvent], trend_data: dict[str, Any] | None = None
    ) -> list[tuple[ContentEvent, IdeaScore]]:
        """Score and rank ideas by trend relevance."""
        scorer = IdeaScorer()
        scored = []
        for idea in ideas:
            score = scorer.score(idea, trend_data)
            scored.append((idea, score))

        scored.sort(key=lambda x: x[1].total, reverse=True)
        return scored

    def classify(self, score: IdeaScore) -> str:
        """Classify idea into GO/MAYBE/NO categories."""
        if score.total >= 7.0:
            return "GO"
        elif score.total >= 4.0:
            return "MAYBE"
        return "NO"

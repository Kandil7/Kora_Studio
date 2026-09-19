"""SEO engine -- YouTube/TikTok metadata optimization.

Handles:
- Title optimization (Arabic + English)
- Tag generation for YouTube/TikTok
- Description templates
- Hashtag generation for TikTok/Instagram
- Thumbnail A/B test variants
- SEO scoring

Reference: docs/GOLDEN-EPISODE-CRITERIA.md
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Platform(StrEnum):
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    TWITTER = "twitter"


class SEOMetadata(BaseModel):
    title_ar: str = ""
    title_en: str = ""
    description_ar: str = ""
    description_en: str = ""
    tags: list[str] = Field(default_factory=list)
    hashtags: list[str] = Field(default_factory=list)
    category_id: str = "24"
    language: str = "ar"


class SEORecommendation(BaseModel):
    category: str
    issue: str
    suggestion: str
    priority: str = "medium"


class SEOEngine:
    MAX_TITLE_LENGTH = {
        Platform.YOUTUBE: 100,
        Platform.TIKTOK: 150,
        Platform.INSTAGRAM: 2200,
        Platform.TWITTER: 280,
    }

    MAX_DESCRIPTION_LENGTH = {
        Platform.YOUTUBE: 5000,
        Platform.TIKTOK: 4000,
        Platform.INSTAGRAM: 2200,
        Platform.TWITTER: 280,
    }

    # Universal tags that work across all Arabic football content
    UNIVERSAL_TAGS = [
        "كورة",
        "كرة القدم",
        "عالم الكورة",
        "أبطال",
        "دراما",
        " Comedy",
        "Sketch",
        "Arabic football",
    ]

    # Platform-specific hashtags
    PLATFORM_HASHTAGS = {
        Platform.YOUTUBE: ["عالم الكورة", "كورة", "كرة القدم", "فيوزات"],
        Platform.TIKTOK: ["عالم الكورة", "كورة", "fyp", "foryou", "viral"],
        Platform.INSTAGRAM: ["عالم الكورة", "كورة", "reels", "trending"],
        Platform.TWITTER: ["عالم الكورة", "كورة", "كرة_القدم"],
    }

    def generate_metadata(
        self,
        episode_title_ar: str,
        episode_title_en: str,
        episode_number: int | None = None,
        universe: str = "PRIME",
        platform: Platform = Platform.YOUTUBE,
        extra_tags: list[str] | None = None,
    ) -> SEOMetadata:
        title = self._optimize_title(episode_title_ar, episode_title_en, episode_number, platform)
        tags = self._generate_tags(universe, extra_tags or [])
        hashtags = self._generate_hashtags(platform)
        desc_ar = self._generate_description_ar(episode_title_ar, episode_number, universe)
        desc_en = self._generate_description_en(episode_title_en, episode_number, universe)
        return SEOMetadata(
            title_ar=title["ar"],
            title_en=title["en"],
            description_ar=desc_ar,
            description_en=desc_en,
            tags=tags,
            hashtags=hashtags,
        )

    def _optimize_title(
        self, title_ar: str, title_en: str, episode_number: int | None, platform: Platform
    ) -> dict[str, str]:
        prefix = "عالم الكورة - " if episode_number else ""
        ep_suffix = f" | الحلقة {episode_number}" if episode_number else ""
        max_len = self.MAX_TITLE_LENGTH[platform]

        full_ar = f"{prefix}{title_ar}{ep_suffix}"
        if len(full_ar) > max_len:
            full_ar = full_ar[: max_len - 3] + "..."

        full_en = f"ALAM EL KORA - {title_en}"
        if episode_number:
            full_en += f" | Episode {episode_number}"
        if len(full_en) > max_len:
            full_en = full_en[: max_len - 3] + "..."

        return {"ar": full_ar, "en": full_en}

    def _generate_tags(self, universe: str, extra_tags: list[str]) -> list[str]:
        tags = list(self.UNIVERSAL_TAGS)
        universe_tags = {
            "PRIME": ["realistic", "drama", "football", "original"],
            "TRENDVERSE": ["trending", "viral", "social media", "reaction"],
            "WHAT IF": ["alternate history", "what if", "speculation", "football"],
            "CHAOS": ["comedy", "absurd", "meme", "funny"],
            "LEGENDS": ["legend", "history", "biography", "inspiration"],
            "MOCKUMENTARY": ["documentary", "behind the scenes", "real", "interview"],
        }
        tags.extend(universe_tags.get(universe, []))
        tags.extend(extra_tags)
        return list(dict.fromkeys(tags))

    def _generate_hashtags(self, platform: Platform) -> list[str]:
        return self.PLATFORM_HASHTAGS.get(platform, [])

    def _generate_description_ar(
        self, title: str, episode_number: int | None, universe: str
    ) -> str:
        lines = []
        if episode_number:
            lines.append(f"عالم الكورة - الحلقة {episode_number}")
        lines.append(f"العنوان: {title}")
        lines.append(f"الكائن: {universe}")
        lines.append("")
        lines.append("عالم الكورة -- كل كورة ليها حكاية")
        lines.append("عالم كورة عربي أصيل -- دراما كوميديا كرة قدم")
        lines.append("")
        lines.append("اشترك في القناة وفعّل الجرس عشان ما يفوتك أي حلقة جديدة!")
        return "\n".join(lines)

    def _generate_description_en(
        self, title: str, episode_number: int | None, universe: str
    ) -> str:
        lines = []
        if episode_number:
            lines.append(f"ALAM EL KORA - Episode {episode_number}")
        lines.append(f"Title: {title}")
        lines.append(f"Universe: {universe}")
        lines.append("")
        lines.append("ALAM EL KORA -- Every ball has a story")
        lines.append("Original Arabic football comedy drama")
        lines.append("")
        lines.append("Subscribe and hit the bell so you never miss a new episode!")
        return "\n".join(lines)

    def analyze_metadata(
        self, metadata: SEOMetadata, platform: Platform = Platform.YOUTUBE
    ) -> list[SEORecommendation]:
        recs = []
        max_title = self.MAX_TITLE_LENGTH[platform]

        if not metadata.title_ar:
            recs.append(
                SEORecommendation(
                    category="title",
                    issue="Missing Arabic title",
                    suggestion="Add an Arabic title for local audience engagement",
                    priority="high",
                )
            )
        elif len(metadata.title_ar) > max_title:
            recs.append(
                SEORecommendation(
                    category="title",
                    issue=f"Title exceeds {max_title} characters",
                    suggestion="Shorten the title to fit platform limits",
                    priority="high",
                )
            )

        if len(metadata.tags) < 5:
            recs.append(
                SEORecommendation(
                    category="tags",
                    issue=f"Only {len(metadata.tags)} tags",
                    suggestion="Add at least 10 tags for better discoverability",
                    priority="medium",
                )
            )

        if not metadata.description_ar:
            recs.append(
                SEORecommendation(
                    category="description",
                    issue="No Arabic description",
                    suggestion="Add Arabic description for SEO in Arab markets",
                    priority="medium",
                )
            )

        return recs

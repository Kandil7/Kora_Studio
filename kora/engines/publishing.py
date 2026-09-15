"""Publishing engine — export episodes for YouTube/social media.

Handles:
- Export to platform-specific formats (YouTube, TikTok, Instagram)
- Metadata generation (title, description, tags)
- Thumbnail generation from video frames
- Batch export for multiple platforms

Reference: docs/GOLDEN-EPISODE-CRITERIA.md
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field


class Platform(StrEnum):
    """Target publishing platforms."""

    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    TWITTER = "twitter"
    FACEBOOK = "facebook"


class ExportFormat(BaseModel):
    """Platform-specific export configuration."""

    platform: Platform
    max_duration_seconds: int = 60
    max_file_size_mb: int = 100
    resolution: tuple[int, int] = (1920, 1080)
    fps: int = 30
    codec: str = "h264"
    audio_codec: str = "aac"
    container: str = "mp4"
    max_title_length: int = 100
    max_description_length: int = 5000
    max_tags: int = 30


# Default export formats per platform
PLATFORM_FORMATS: dict[Platform, ExportFormat] = {
    Platform.YOUTUBE: ExportFormat(
        platform=Platform.YOUTUBE,
        max_duration_seconds=43200,  # 12 hours
        max_file_size_mb=12800,  # 128 GB
        resolution=(1920, 1080),
        max_title_length=100,
        max_description_length=5000,
        max_tags=500,
    ),
    Platform.TIKTOK: ExportFormat(
        platform=Platform.TIKTOK,
        max_duration_seconds=600,  # 10 minutes
        max_file_size_mb=287,
        resolution=(1080, 1920),  # Vertical
        max_title_length=150,
        max_description_length=2200,
    ),
    Platform.INSTAGRAM: ExportFormat(
        platform=Platform.INSTAGRAM,
        max_duration_seconds=90,  # Reels
        max_file_size_mb=100,
        resolution=(1080, 1080),  # Square or vertical
        max_title_length=150,
        max_description_length=2200,
    ),
    Platform.TWITTER: ExportFormat(
        platform=Platform.TWITTER,
        max_duration_seconds=140,  # 2:20
        max_file_size_mb=512,
        resolution=(1280, 720),
        max_title_length=280,
        max_description_length=280,
    ),
    Platform.FACEBOOK: ExportFormat(
        platform=Platform.FACEBOOK,
        max_duration_seconds=14400,  # 4 hours
        max_file_size_mb=10240,  # 10 GB
        resolution=(1920, 1080),
        max_title_length=255,
        max_description_length=10000,
    ),
}


class EpisodeMetadata(BaseModel):
    """Metadata for publishing an episode."""

    title: str
    title_arabic: str = ""
    description: str
    description_arabic: str = ""
    tags: list[str] = Field(default_factory=list)
    category: str = "Entertainment"
    language: str = "ar"
    is_kids_content: bool = False
    monetization: bool = True
    custom_thumbnail_path: str | None = None


class ExportResult(BaseModel):
    """Result of an export operation."""

    success: bool = False
    platform: Platform | None = None
    output_path: str | None = None
    file_size_bytes: int = 0
    duration_seconds: float = 0.0
    resolution: tuple[int, int] = (0, 0)
    error: str | None = None
    warnings: list[str] = Field(default_factory=list)


class PublishingEngine:
    """Handles episode export for different platforms.

    Validates episode against platform constraints and generates
    platform-ready output with metadata.
    """

    def __init__(self, output_dir: str = "projects/.kora/publish") -> None:
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def get_export_format(self, platform: Platform) -> ExportFormat:
        """Get export configuration for a platform."""
        return PLATFORM_FORMATS[platform].model_copy()

    def validate_for_platform(
        self, video_path: Path, platform: Platform, metadata: EpisodeMetadata
    ) -> list[str]:
        """Validate episode against platform constraints.

        Returns list of warnings/errors.
        """
        fmt = PLATFORM_FORMATS[platform]
        issues: list[str] = []

        # Check file exists
        if not video_path.exists():
            issues.append(f"File not found: {video_path}")
            return issues

        # Check file size
        file_size_mb = video_path.stat().st_size / (1024 * 1024)
        if file_size_mb > fmt.max_file_size_mb:
            issues.append(f"File too large: {file_size_mb:.1f}MB > {fmt.max_file_size_mb}MB")

        # Check title length
        if len(metadata.title) > fmt.max_title_length:
            issues.append(f"Title too long: {len(metadata.title)} > {fmt.max_title_length}")

        # Check description length
        if len(metadata.description) > fmt.max_description_length:
            issues.append(
                f"Description too long: {len(metadata.description)} > {fmt.max_description_length}"
            )

        # Check tags count
        if len(metadata.tags) > fmt.max_tags:
            issues.append(f"Too many tags: {len(metadata.tags)} > {fmt.max_tags}")

        return issues

    def generate_metadata(
        self,
        episode_id: str,
        script_title: str = "",
        script_summary: str = "",
        tags: list[str] | None = None,
    ) -> EpisodeMetadata:
        """Generate metadata from episode data."""
        title = script_title or f"Kora Studio Episode {episode_id}"
        description = script_summary or f"حلقة جديدة من كورا ستوديو - {episode_id}"

        default_tags = ["كوميدي", "عربي", "فلكة", "كوري", "kora", "comedy", "arabic"]
        all_tags = list(set(default_tags + (tags or [])))

        return EpisodeMetadata(
            title=title,
            title_arabic=title,
            description=description,
            description_arabic=description,
            tags=all_tags,
        )

    def export_for_platform(
        self,
        video_path: Path,
        platform: Platform,
        metadata: EpisodeMetadata,
        output_name: str | None = None,
    ) -> ExportResult:
        """Export video for a specific platform.

        This validates constraints and copies/converts the video
        to the platform-specific output directory.
        """
        # Validate
        issues = self.validate_for_platform(video_path, platform, metadata)
        if any("File not found" in i or "too large" in i for i in issues):
            return ExportResult(
                success=False,
                platform=platform,
                error="; ".join(issues),
            )

        # Prepare output
        platform_dir = self._output_dir / platform.value
        platform_dir.mkdir(parents=True, exist_ok=True)

        if output_name is None:
            # Use video filename stem as episode ID
            episode_id = video_path.stem
            output_name = f"{episode_id}_{platform.value}.mp4"

        output_path = platform_dir / output_name

        # For now, copy the file (FFmpeg transcoding would go here)
        import shutil

        try:
            shutil.copy2(video_path, output_path)
            file_size = output_path.stat().st_size
        except Exception as e:
            return ExportResult(
                success=False,
                platform=platform,
                error=str(e),
            )

        # Save metadata
        meta_path = platform_dir / f"{output_name}.metadata.json"
        meta_path.write_text(
            metadata.model_dump_json(indent=2),
            encoding="utf-8",
        )

        return ExportResult(
            success=True,
            platform=platform,
            output_path=str(output_path),
            file_size_bytes=file_size,
            warnings=issues,  # Non-blocking warnings
        )

    def export_all_platforms(
        self,
        video_path: Path,
        metadata: EpisodeMetadata,
    ) -> dict[Platform, ExportResult]:
        """Export episode to all supported platforms."""
        results: dict[Platform, ExportResult] = {}
        for platform in Platform:
            results[platform] = self.export_for_platform(video_path, platform, metadata)
        return results

    def list_platforms(self) -> list[dict[str, str | int]]:
        """List all supported platforms with their constraints."""
        return [
            {
                "platform": fmt.platform.value,
                "max_duration": fmt.max_duration_seconds,
                "max_file_size_mb": fmt.max_file_size_mb,
                "resolution": f"{fmt.resolution[0]}x{fmt.resolution[1]}",
            }
            for fmt in PLATFORM_FORMATS.values()
        ]

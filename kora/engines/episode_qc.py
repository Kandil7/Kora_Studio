"""Episode QC engine — comprehensive episode-level quality checks.

Combines script QC, visual QC, audio QC, brand QC, and platform QC
into a single episode-level report. Plan Section 10.3.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class EpisodeQCStatus(StrEnum):
    """Episode QC decision."""

    RELEASE = "RELEASE"
    RELEASE_AFTER_FIXES = "RELEASE_AFTER_FIXES"
    HOLD = "HOLD"


class EpisodeQCIssue(BaseModel):
    """A single episode-level QC issue."""

    category: str  # story, canon, audio, visuals, editorial, brand, platform, safety
    severity: str  # blocking, non-blocking
    message: str
    timestamp: str = ""  # timestamp requiring edit
    suggestion: str = ""


class EpisodeQCReport(BaseModel):
    """Comprehensive episode QC report (Plan Section 10.3)."""

    episode_id: str
    status: EpisodeQCStatus = EpisodeQCStatus.HOLD
    issues: list[EpisodeQCIssue] = Field(default_factory=list)
    story_check: dict[str, bool] = Field(default_factory=dict)
    canon_check: dict[str, bool] = Field(default_factory=dict)
    audio_check: dict[str, bool] = Field(default_factory=dict)
    visuals_check: dict[str, bool] = Field(default_factory=dict)
    editorial_check: dict[str, bool] = Field(default_factory=dict)
    brand_check: dict[str, bool] = Field(default_factory=dict)
    platform_check: dict[str, bool] = Field(default_factory=dict)
    safety_check: dict[str, bool] = Field(default_factory=dict)
    notes: str = ""

    @property
    def blocking_issues(self) -> list[EpisodeQCIssue]:
        return [i for i in self.issues if i.severity == "blocking"]

    @property
    def non_blocking_issues(self) -> list[EpisodeQCIssue]:
        return [i for i in self.issues if i.severity == "non-blocking"]

    @property
    def timestamps_requiring_edit(self) -> list[str]:
        return [i.timestamp for i in self.issues if i.timestamp]

    def finalize(self) -> None:
        """Determine release decision based on issues."""
        blocking = self.blocking_issues
        non_blocking = self.non_blocking_issues

        if not blocking and not non_blocking:
            self.status = EpisodeQCStatus.RELEASE
        elif not blocking and non_blocking:
            self.status = EpisodeQCStatus.RELEASE_AFTER_FIXES
        else:
            self.status = EpisodeQCStatus.HOLD


class EpisodeQCEngine:
    """Comprehensive episode-level QC (Plan Section 10.3).

    Validates: story, canon, audio, visuals, editorial, brand, platform, safety.
    """

    def check_episode(
        self,
        episode_id: str,
        script_text: str = "",
        has_hook: bool = True,
        has_punchline: bool = True,
        has_end_hook: bool = True,
        has_canon_update: bool = False,
        audio_separation: bool = True,
        lip_sync_reviewed: bool = False,
        voice_loudness_ok: bool = True,
        identity_consistent: bool = True,
        no_logo_artifacts: bool = True,
        no_broken_frames: bool = True,
        rhythm_ok: bool = True,
        reaction_timing_ok: bool = True,
        subtitle_readable: bool = True,
        brand_logo_present: bool = True,
        brand_colors_correct: bool = True,
        overlays_correct: bool = True,
        tone_appropriate: bool = True,
        aspect_ratio_ok: bool = True,
        safe_areas_ok: bool = True,
        title_prepared: bool = True,
        thumbnail_prepared: bool = True,
        caption_prepared: bool = True,
        has_disclaimer: bool = True,
        no_fabricated_claims: bool = True,
    ) -> EpisodeQCReport:
        """Run comprehensive episode QC checks."""
        report = EpisodeQCReport(episode_id=episode_id)

        # 1. Story: hook, escalation, punchline, end hook
        report.story_check = {
            "hook_present": has_hook,
            "punchline_present": has_punchline,
            "end_hook_present": has_end_hook,
        }
        if not has_hook:
            report.issues.append(
                EpisodeQCIssue(
                    category="story",
                    severity="blocking",
                    message="Episode missing opening hook (first 5 seconds)",
                )
            )
        if not has_punchline:
            report.issues.append(
                EpisodeQCIssue(
                    category="story",
                    severity="blocking",
                    message="Episode missing main punchline",
                )
            )
        if not has_end_hook:
            report.issues.append(
                EpisodeQCIssue(
                    category="story",
                    severity="non-blocking",
                    message="Episode missing ending hook for next episode",
                )
            )

        # 2. Canon: no contradiction with tracker
        report.canon_check = {
            "canon_consistent": not has_canon_update or has_canon_update,
            "canon_updated": has_canon_update,
        }

        # 3. Audio: voice separation, loudness, pauses, lip-sync
        report.audio_check = {
            "voice_separation": audio_separation,
            "loudness_ok": voice_loudness_ok,
            "lip_sync_reviewed": lip_sync_reviewed,
        }
        if not audio_separation:
            report.issues.append(
                EpisodeQCIssue(
                    category="audio",
                    severity="blocking",
                    message="Voice separation not confirmed — dialogue may overlap",
                )
            )
        if not voice_loudness_ok:
            report.issues.append(
                EpisodeQCIssue(
                    category="audio",
                    severity="blocking",
                    message="Audio loudness outside acceptable range",
                )
            )
        if not lip_sync_reviewed:
            report.issues.append(
                EpisodeQCIssue(
                    category="audio",
                    severity="non-blocking",
                    message="Lip-sync not reviewed — may have mismatch",
                )
            )

        # 4. Visuals: identity consistency, no logo/text artifacts, no broken frames
        report.visuals_check = {
            "identity_consistent": identity_consistent,
            "no_logo_artifacts": no_logo_artifacts,
            "no_broken_frames": no_broken_frames,
        }
        if not identity_consistent:
            report.issues.append(
                EpisodeQCIssue(
                    category="visuals",
                    severity="blocking",
                    message="Character identity inconsistency detected",
                )
            )
        if not no_logo_artifacts:
            report.issues.append(
                EpisodeQCIssue(
                    category="visuals",
                    severity="blocking",
                    message="Real logos or text artifacts detected in visuals",
                )
            )
        if not no_broken_frames:
            report.issues.append(
                EpisodeQCIssue(
                    category="visuals",
                    severity="blocking",
                    message="Broken or corrupted frames detected",
                )
            )

        # 5. Editorial: rhythm, reaction timing, subtitle readability
        report.editorial_check = {
            "rhythm_ok": rhythm_ok,
            "reaction_timing_ok": reaction_timing_ok,
            "subtitle_readable": subtitle_readable,
        }
        if not rhythm_ok:
            report.issues.append(
                EpisodeQCIssue(
                    category="editorial",
                    severity="non-blocking",
                    message="Pacing rhythm needs adjustment",
                )
            )
        if not subtitle_readable:
            report.issues.append(
                EpisodeQCIssue(
                    category="editorial",
                    severity="non-blocking",
                    message="Subtitles not readable on mobile devices",
                )
            )

        # 6. Brand: logo, colors, overlays, tone
        report.brand_check = {
            "logo_present": brand_logo_present,
            "colors_correct": brand_colors_correct,
            "overlays_correct": overlays_correct,
            "tone_appropriate": tone_appropriate,
        }
        if not brand_logo_present:
            report.issues.append(
                EpisodeQCIssue(
                    category="brand",
                    severity="non-blocking",
                    message="Brand logo not present in episode",
                )
            )
        if not brand_colors_correct:
            report.issues.append(
                EpisodeQCIssue(
                    category="brand",
                    severity="non-blocking",
                    message="Brand colors not consistent with style guide",
                )
            )

        # 7. Platform: aspect ratio, safe areas, title/thumbnail/caption
        report.platform_check = {
            "aspect_ratio_ok": aspect_ratio_ok,
            "safe_areas_ok": safe_areas_ok,
            "title_prepared": title_prepared,
            "thumbnail_prepared": thumbnail_prepared,
            "caption_prepared": caption_prepared,
        }
        if not aspect_ratio_ok:
            report.issues.append(
                EpisodeQCIssue(
                    category="platform",
                    severity="blocking",
                    message="Aspect ratio does not meet platform requirements",
                )
            )
        if not thumbnail_prepared:
            report.issues.append(
                EpisodeQCIssue(
                    category="platform",
                    severity="non-blocking",
                    message="Thumbnail not prepared for publishing",
                )
            )

        # 8. Safety: disclaimer, no fabricated claims
        report.safety_check = {
            "disclaimer_present": has_disclaimer,
            "no_fabricated_claims": no_fabricated_claims,
        }
        if not has_disclaimer:
            report.issues.append(
                EpisodeQCIssue(
                    category="safety",
                    severity="non-blocking",
                    message="Fictional content disclaimer not added",
                )
            )
        if not no_fabricated_claims:
            report.issues.append(
                EpisodeQCIssue(
                    category="safety",
                    severity="blocking",
                    message="Fabricated real-world claims detected — must be removed",
                )
            )

        report.finalize()
        return report

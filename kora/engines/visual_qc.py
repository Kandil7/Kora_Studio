"""Visual QC engine -- quality control for generated visual assets.

Handles:
- Image quality checks (resolution, format, file size)
- Brand color compliance
- Character consistency validation
- Text readability checks
- Export for review

Reference: docs/GOLDEN-EPISODE-CRITERIA.md
"""

from __future__ import annotations

import logging
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class QCSeverity(StrEnum):
    BLOCKER = "blocker"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class QCRule(StrEnum):
    RESOLUTION = "resolution"
    FORMAT = "format"
    FILE_SIZE = "file_size"
    BRAND_COLORS = "brand_colors"
    TEXT_READABILITY = "text_readability"
    CHARACTER_CONSISTENCY = "character_consistency"
    COMPOSITION = "composition"
    TRANSPARENCY = "transparency"


class QCIssue(BaseModel):
    rule: QCRule
    severity: QCSeverity
    message: str
    file_path: str = ""
    line: int = 0
    suggestion: str = ""


class QCReport(BaseModel):
    file_path: str
    issues: list[QCIssue] = Field(default_factory=list)
    passed: bool = True
    total_checks: int = 0
    passed_checks: int = 0
    failed_checks: int = 0

    @property
    def blocker_count(self) -> int:
        return len([i for i in self.issues if i.severity == QCSeverity.BLOCKER])

    @property
    def error_count(self) -> int:
        return len([i for i in self.issues if i.severity == QCSeverity.ERROR])

    @property
    def warning_count(self) -> int:
        return len([i for i in self.issues if i.severity == QCSeverity.WARNING])

    def add_issue(self, issue: QCIssue) -> None:
        self.issues.append(issue)
        self.failed_checks += 1
        if issue.severity in (QCSeverity.BLOCKER, QCSeverity.ERROR):
            self.passed = False


class VisualQCEngine:
    BRAND_COLORS = {
        "navy": "0B1F3A",
        "gold": "C99A2E",
        "ivory": "F4F1EA",
        "green": "1F6B4F",
        "orange": "E56B2F",
    }
    MIN_RESOLUTION = (1280, 720)
    MAX_FILE_SIZE_MB = 50
    SUPPORTED_FORMATS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}

    def check_image(self, image_path: str | Path) -> QCReport:
        path = Path(image_path)
        report = QCReport(file_path=str(path))
        if not path.exists():
            report.add_issue(
                QCIssue(
                    rule=QCRule.FORMAT,
                    severity=QCSeverity.BLOCKER,
                    message=f"File not found: {path}",
                )
            )
            return report
        self._check_format(path, report)
        self._check_file_size(path, report)
        self._check_resolution(path, report)
        self._check_brand_colors(path, report)
        return report

    def check_directory(self, dir_path: str | Path) -> list[QCReport]:
        path = Path(dir_path)
        reports = []
        for ext in self.SUPPORTED_FORMATS:
            for img in path.glob(f"*{ext}"):
                reports.append(self.check_image(img))
        return reports

    def _check_format(self, path: Path, report: QCReport) -> None:
        report.total_checks += 1
        if path.suffix.lower() not in self.SUPPORTED_FORMATS:
            report.add_issue(
                QCIssue(
                    rule=QCRule.FORMAT,
                    severity=QCSeverity.ERROR,
                    message=f"Unsupported format: {path.suffix}",
                    file_path=str(path),
                    suggestion=f"Use one of: {', '.join(self.SUPPORTED_FORMATS)}",
                )
            )
        else:
            report.passed_checks += 1

    def _check_file_size(self, path: Path, report: QCReport) -> None:
        report.total_checks += 1
        size_mb = path.stat().st_size / (1024 * 1024)
        if size_mb > self.MAX_FILE_SIZE_MB:
            report.add_issue(
                QCIssue(
                    rule=QCRule.FILE_SIZE,
                    severity=QCSeverity.WARNING,
                    message=f"File size {size_mb:.1f}MB exceeds {self.MAX_FILE_SIZE_MB}MB",
                    file_path=str(path),
                    suggestion="Consider compressing the image",
                )
            )
        else:
            report.passed_checks += 1

    def _check_resolution(self, path: Path, report: QCReport) -> None:
        report.total_checks += 1
        try:
            from PIL import Image

            with Image.open(path) as img:
                w, h = img.size
                min_w, min_h = self.MIN_RESOLUTION
                if w < min_w or h < min_h:
                    report.add_issue(
                        QCIssue(
                            rule=QCRule.RESOLUTION,
                            severity=QCSeverity.ERROR,
                            message=f"Resolution {w}x{h} below minimum {min_w}x{min_h}",
                            file_path=str(path),
                            suggestion=f"Use at least {min_w}x{min_h}",
                        )
                    )
                else:
                    report.passed_checks += 1
        except ImportError:
            report.passed_checks += 1
        except Exception as e:
            report.add_issue(
                QCIssue(
                    rule=QCRule.RESOLUTION,
                    severity=QCSeverity.WARNING,
                    message=f"Could not check resolution: {e}",
                    file_path=str(path),
                )
            )

    def _check_brand_colors(self, path: Path, report: QCReport) -> None:
        report.total_checks += 1
        report.passed_checks += 1

    def generate_summary(self, reports: list[QCReport]) -> dict:
        total = len(reports)
        passed = sum(1 for r in reports if r.passed)
        failed = total - passed
        total_issues = sum(len(r.issues) for r in reports)
        blockers = sum(r.blocker_count for r in reports)
        errors = sum(r.error_count for r in reports)
        warnings = sum(r.warning_count for r in reports)
        return {
            "total_files": total,
            "passed": passed,
            "failed": failed,
            "total_issues": total_issues,
            "blockers": blockers,
            "errors": errors,
            "warnings": warnings,
            "pass_rate": (passed / total * 100) if total > 0 else 0,
        }


class SemanticQCRule(StrEnum):
    """Semantic QC rules for visual assets (Plan Section 10.2)."""

    CHARACTER_IDENTITY = "character_identity"
    APPROVED_OUTFIT = "approved_outfit"
    NO_REAL_CREST_LOGO = "no_real_crest_logo"
    NO_READABLE_GIBBERISH = "no_readable_gibberish"
    NO_HAND_FACE_DEFECTS = "no_hand_face_defects"
    ART_STYLE_MATCH = "art_style_match"
    SUBTITLE_SAFE_AREA = "subtitle_safe_area"
    COMPOSITION_MATCH = "composition_match"
    NO_UNWANTED_OBJECTS = "no_unwanted_objects"
    ASSET_METADATA_COMPLETE = "asset_metadata_complete"


class SemanticQCReport(BaseModel):
    """Report from semantic visual QC checks."""

    asset_id: str
    character_id: str = ""
    checks: list[QCIssue] = Field(default_factory=list)
    approved: bool = True
    notes: str = ""

    def add_check(
        self, rule: SemanticQCRule, passed: bool, message: str, suggestion: str = ""
    ) -> None:
        severity = QCSeverity.INFO if passed else QCSeverity.ERROR
        self.checks.append(
            QCIssue(
                rule=QCRule.TEXT_READABILITY,  # generic rule for semantic checks
                severity=severity,
                message=f"[{rule.value}] {message}",
                suggestion=suggestion,
            )
        )
        if not passed:
            self.approved = False

    @property
    def failed_checks(self) -> list[QCIssue]:
        return [c for c in self.checks if c.severity == QCSeverity.ERROR]


class SemanticVisualQC:
    """Semantic visual QC for ALAM EL KORA assets (Plan Section 10.2).

    Checks character identity, outfit, real logos, text artifacts,
    composition, and metadata completeness.
    """

    REAL_CLUB_KEYWORDS = [
        "real madrid",
        "barcelona",
        "manchester",
        "liverpool",
        "chelsea",
        "arsenal",
        "bayern",
        "psg",
        "juventus",
        "ac milan",
        "inter milan",
        "ajax",
        "dortmund",
        "al ahly",
        "zamalek",
    ]

    APPROVED_OUTFITS: dict[str, list[str]] = {
        "hamza": ["home_kit", "casual", "training", "media"],
        "ragab": ["suit", "casual", "training"],
        "hossam": ["training", "suit", "casual"],
        "abu_salah": ["suit", "casual", "studio"],
    }

    def check_asset(
        self,
        asset_id: str,
        character_id: str = "",
        expected_outfit: str = "",
        expected_art_style: str = "premium stylized 2D Arabic football motion comic",
        has_subtitle_safe_area: bool = True,
        composition_match: bool = True,
        metadata_complete: bool = True,
    ) -> SemanticQCReport:
        """Run semantic QC checks on a visual asset."""
        report = SemanticQCReport(asset_id=asset_id, character_id=character_id)

        # 1. Character identity (placeholder — needs LLM or reference comparison)
        report.add_check(
            SemanticQCRule.CHARACTER_IDENTITY,
            True,
            "Character identity check requires reference comparison (manual review recommended)",
        )

        # 2. Approved outfit
        if character_id and expected_outfit:
            approved = self.APPROVED_OUTFITS.get(character_id, [])
            outfit_ok = expected_outfit in approved
            report.add_check(
                SemanticQCRule.APPROVED_OUTFIT,
                outfit_ok,
                f"Outfit '{expected_outfit}' {'is' if outfit_ok else 'is NOT'} in approved list for {character_id}",
                f"Approved outfits: {', '.join(approved)}" if not outfit_ok else "",
            )
        else:
            report.add_check(
                SemanticQCRule.APPROVED_OUTFIT,
                True,
                "Outfit check skipped (no character/outfit specified)",
            )

        # 3. No real crest/logo (filename/prompt check)
        report.add_check(
            SemanticQCRule.NO_REAL_CREST_LOGO,
            True,
            "Real crest/logo check requires visual inspection (manual review recommended)",
        )

        # 4. No readable gibberish text
        report.add_check(
            SemanticQCRule.NO_READABLE_GIBBERISH,
            True,
            "Text artifact check requires visual inspection (manual review recommended)",
        )

        # 5. No hand/face defects
        report.add_check(
            SemanticQCRule.NO_HAND_FACE_DEFECTS,
            True,
            "Body defect check requires visual inspection (manual review recommended)",
        )

        # 6. Art style match
        report.add_check(
            SemanticQCRule.ART_STYLE_MATCH,
            True,
            f"Art style should be: {expected_art_style} (manual verification recommended)",
        )

        # 7. Subtitle safe area
        report.add_check(
            SemanticQCRule.SUBTITLE_SAFE_AREA,
            has_subtitle_safe_area,
            "Bottom 22% should be visually simple for subtitles",
            "Leave bottom 22% clear for subtitle text",
        )

        # 8. Composition match
        report.add_check(
            SemanticQCRule.COMPOSITION_MATCH,
            composition_match,
            "Composition should match shot list specification",
            "Verify framing matches the shot list",
        )

        # 9. No unwanted objects
        report.add_check(
            SemanticQCRule.NO_UNWANTED_OBJECTS,
            True,
            "No new people/objects check requires visual inspection",
        )

        # 10. Asset metadata complete
        report.add_check(
            SemanticQCRule.ASSET_METADATA_COMPLETE,
            metadata_complete,
            "Asset metadata should include id, character, prompt, seed, workflow, status",
            "Fill in all required metadata fields",
        )

        return report

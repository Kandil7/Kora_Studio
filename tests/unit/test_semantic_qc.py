"""Tests for Semantic Visual QC and Episode QC (Plan Sections 10.2-10.3)."""

from __future__ import annotations

import pytest

from kora.engines.visual_qc import (
    QCSeverity,
    SemanticQCReport,
    SemanticQCRule,
    SemanticVisualQC,
)
from kora.engines.episode_qc import (
    EpisodeQCEngine,
    EpisodeQCIssue,
    EpisodeQCReport,
    EpisodeQCStatus,
)


class TestSemanticQCRule:
    def test_rule_values(self):
        assert SemanticQCRule.CHARACTER_IDENTITY.value == "character_identity"
        assert SemanticQCRule.APPROVED_OUTFIT.value == "approved_outfit"
        assert SemanticQCRule.NO_REAL_CREST_LOGO.value == "no_real_crest_logo"
        assert SemanticQCRule.NO_READABLE_GIBBERISH.value == "no_readable_gibberish"
        assert SemanticQCRule.NO_HAND_FACE_DEFECTS.value == "no_hand_face_defects"
        assert SemanticQCRule.ART_STYLE_MATCH.value == "art_style_match"
        assert SemanticQCRule.SUBTITLE_SAFE_AREA.value == "subtitle_safe_area"
        assert SemanticQCRule.COMPOSITION_MATCH.value == "composition_match"
        assert SemanticQCRule.NO_UNWANTED_OBJECTS.value == "no_unwanted_objects"
        assert SemanticQCRule.ASSET_METADATA_COMPLETE.value == "asset_metadata_complete"


class TestSemanticQCReport:
    def test_approved_report(self):
        report = SemanticQCReport(asset_id="test_asset_001")
        report.add_check(SemanticQCRule.CHARACTER_IDENTITY, True, "Identity OK")
        assert report.approved is True
        assert len(report.checks) == 1

    def test_failed_report(self):
        report = SemanticQCReport(asset_id="test_asset_002")
        report.add_check(
            SemanticQCRule.APPROVED_OUTFIT,
            False,
            "Outfit 'wrong_outfit' not approved for hamza",
            "Use approved outfit",
        )
        assert report.approved is False
        assert len(report.failed_checks) == 1

    def test_multiple_checks(self):
        report = SemanticQCReport(asset_id="test_asset_003")
        report.add_check(SemanticQCRule.CHARACTER_IDENTITY, True, "OK")
        report.add_check(SemanticQCRule.APPROVED_OUTFIT, True, "OK")
        report.add_check(SemanticQCRule.NO_REAL_CREST_LOGO, True, "OK")
        assert len(report.checks) == 3
        assert report.approved is True


class TestSemanticVisualQC:
    def test_check_asset_all_pass(self):
        qc = SemanticVisualQC()
        report = qc.check_asset(
            asset_id="ep001_shot01",
            character_id="hamza",
            expected_outfit="home_kit",
            has_subtitle_safe_area=True,
            composition_match=True,
            metadata_complete=True,
        )
        assert report.approved is True
        assert report.asset_id == "ep001_shot01"
        assert len(report.checks) == 10

    def test_check_asset_outfit_fail(self):
        qc = SemanticVisualQC()
        report = qc.check_asset(
            asset_id="ep001_shot02",
            character_id="hamza",
            expected_outfit="wrong_outfit",
        )
        assert report.approved is False
        outfit_issues = [c for c in report.checks if "approved_outfit" in c.message]
        assert len(outfit_issues) == 1
        assert outfit_issues[0].severity == QCSeverity.ERROR

    def test_check_asset_subtitle_safe_area_fail(self):
        qc = SemanticVisualQC()
        report = qc.check_asset(
            asset_id="ep001_shot03",
            has_subtitle_safe_area=False,
        )
        assert report.approved is False
        subtitle_issues = [c for c in report.checks if "subtitle_safe_area" in c.message]
        assert len(subtitle_issues) == 1
        assert subtitle_issues[0].severity == QCSeverity.ERROR

    def test_check_asset_metadata_incomplete(self):
        qc = SemanticVisualQC()
        report = qc.check_asset(
            asset_id="ep001_shot04",
            metadata_complete=False,
        )
        assert report.approved is False
        meta_issues = [c for c in report.checks if "asset_metadata_complete" in c.message]
        assert len(meta_issues) == 1
        assert meta_issues[0].severity == QCSeverity.ERROR

    def test_check_asset_no_character(self):
        qc = SemanticVisualQC()
        report = qc.check_asset(asset_id="ep001_bg01")
        assert report.approved is True


class TestEpisodeQCIssue:
    def test_issue_model(self):
        issue = EpisodeQCIssue(
            category="story",
            severity="blocking",
            message="Missing hook",
            timestamp="00:00:05",
            suggestion="Add opening hook in first 5 seconds",
        )
        assert issue.category == "story"
        assert issue.severity == "blocking"
        assert issue.timestamp == "00:00:05"


class TestEpisodeQCReport:
    def test_report_model(self):
        report = EpisodeQCReport(episode_id="ep001")
        assert report.episode_id == "ep001"
        assert report.status == EpisodeQCStatus.HOLD

    def test_blocking_issues(self):
        report = EpisodeQCReport(episode_id="ep001")
        report.issues.append(
            EpisodeQCIssue(category="story", severity="blocking", message="No hook")
        )
        report.issues.append(
            EpisodeQCIssue(category="editorial", severity="non-blocking", message="Pacing slow")
        )
        assert len(report.blocking_issues) == 1
        assert len(report.non_blocking_issues) == 1

    def test_timestamps_requiring_edit(self):
        report = EpisodeQCReport(episode_id="ep001")
        report.issues.append(
            EpisodeQCIssue(
                category="visuals",
                severity="blocking",
                message="Identity drift",
                timestamp="00:01:23",
            )
        )
        assert report.timestamps_requiring_edit == ["00:01:23"]

    def test_finalize_release(self):
        report = EpisodeQCReport(episode_id="ep001")
        report.finalize()
        assert report.status == EpisodeQCStatus.RELEASE

    def test_finalize_release_after_fixes(self):
        report = EpisodeQCReport(episode_id="ep001")
        report.issues.append(
            EpisodeQCIssue(category="editorial", severity="non-blocking", message="Pacing")
        )
        report.finalize()
        assert report.status == EpisodeQCStatus.RELEASE_AFTER_FIXES

    def test_finalize_hold(self):
        report = EpisodeQCReport(episode_id="ep001")
        report.issues.append(
            EpisodeQCIssue(category="story", severity="blocking", message="No hook")
        )
        report.finalize()
        assert report.status == EpisodeQCStatus.HOLD


class TestEpisodeQCEngine:
    def test_all_pass(self):
        engine = EpisodeQCEngine()
        report = engine.check_episode(
            episode_id="ep001",
            has_hook=True,
            has_punchline=True,
            has_end_hook=True,
            audio_separation=True,
            lip_sync_reviewed=True,
            voice_loudness_ok=True,
            identity_consistent=True,
            no_logo_artifacts=True,
            no_broken_frames=True,
            rhythm_ok=True,
            subtitle_readable=True,
            brand_logo_present=True,
            brand_colors_correct=True,
            overlays_correct=True,
            tone_appropriate=True,
            aspect_ratio_ok=True,
            safe_areas_ok=True,
            title_prepared=True,
            thumbnail_prepared=True,
            caption_prepared=True,
            has_disclaimer=True,
            no_fabricated_claims=True,
        )
        assert report.status == EpisodeQCStatus.RELEASE
        assert len(report.issues) == 0

    def test_missing_hook(self):
        engine = EpisodeQCEngine()
        report = engine.check_episode(
            episode_id="ep002",
            has_hook=False,
            has_punchline=True,
            has_end_hook=True,
        )
        assert report.status == EpisodeQCStatus.HOLD
        assert len(report.blocking_issues) >= 1
        assert any("hook" in i.message.lower() for i in report.issues)

    def test_missing_punchline(self):
        engine = EpisodeQCEngine()
        report = engine.check_episode(
            episode_id="ep003",
            has_hook=True,
            has_punchline=False,
            has_end_hook=True,
        )
        assert report.status == EpisodeQCStatus.HOLD
        assert any("punchline" in i.message.lower() for i in report.issues)

    def test_audio_issues(self):
        engine = EpisodeQCEngine()
        report = engine.check_episode(
            episode_id="ep004",
            has_hook=True,
            has_punchline=True,
            has_end_hook=True,
            audio_separation=False,
            voice_loudness_ok=False,
            lip_sync_reviewed=False,
        )
        assert report.status == EpisodeQCStatus.HOLD
        blocking_audio = [i for i in report.blocking_issues if i.category == "audio"]
        assert len(blocking_audio) >= 2

    def test_visual_issues(self):
        engine = EpisodeQCEngine()
        report = engine.check_episode(
            episode_id="ep005",
            has_hook=True,
            has_punchline=True,
            has_end_hook=True,
            identity_consistent=False,
            no_logo_artifacts=False,
            no_broken_frames=False,
        )
        assert report.status == EpisodeQCStatus.HOLD
        blocking_visual = [i for i in report.blocking_issues if i.category == "visuals"]
        assert len(blocking_visual) >= 2

    def test_safety_issues(self):
        engine = EpisodeQCEngine()
        report = engine.check_episode(
            episode_id="ep006",
            has_hook=True,
            has_punchline=True,
            has_end_hook=True,
            no_fabricated_claims=False,
        )
        assert report.status == EpisodeQCStatus.HOLD
        safety_issues = [i for i in report.issues if i.category == "safety"]
        assert len(safety_issues) >= 1

    def test_non_blocking_only(self):
        engine = EpisodeQCEngine()
        report = engine.check_episode(
            episode_id="ep007",
            has_hook=True,
            has_punchline=True,
            has_end_hook=False,
            rhythm_ok=False,
            subtitle_readable=False,
            has_disclaimer=False,
        )
        assert report.status == EpisodeQCStatus.RELEASE_AFTER_FIXES

    def test_check_categories_populated(self):
        engine = EpisodeQCEngine()
        report = engine.check_episode(episode_id="ep008")
        assert "hook_present" in report.story_check
        assert "voice_separation" in report.audio_check
        assert "identity_consistent" in report.visuals_check
        assert "rhythm_ok" in report.editorial_check
        assert "logo_present" in report.brand_check
        assert "aspect_ratio_ok" in report.platform_check
        assert "disclaimer_present" in report.safety_check

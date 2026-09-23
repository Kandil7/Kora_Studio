"""Tests for content multiplier (Plan Sections 9.1-9.3)."""

from __future__ import annotations

import pytest

from kora.engines.content_multiplier import (
    ContentEvent,
    ContentMultiplier,
    ContentMultiplierResult,
    IdeaScorer,
    IdeaScore,
    MultiFormatOutput,
    OutputFormat,
    Platform,
    TrendTriage,
)


def make_test_event() -> ContentEvent:
    return ContentEvent(
        event_id="evt001",
        title="Hamza scores winning goal",
        description="Hamza scores the winning goal in the final match",
        characters=["hamza", "ragab"],
        location="stadium",
        emotion="happy",
        keywords=["nile", "cup", "football", "comedy", "victory"],
        platforms=[Platform.YOUTUBE, Platform.TIKTOK],
    )


class TestIdeaScore:
    def test_compute_total(self):
        score = IdeaScore(
            virality=8, brand_alignment=7, effort=3, trend_relevance=6, audience_fit=7
        )
        total = score.compute_total()
        assert total > 5.0

    def test_compute_total_weights(self):
        score = IdeaScore(
            virality=10, brand_alignment=10, effort=1, trend_reversity=10, audience_fit=10
        )
        total = score.compute_total()
        assert total >= 8.0


class TestIdeaScorer:
    def test_score_event(self):
        scorer = IdeaScorer()
        event = make_test_event()
        score = scorer.score(event)
        assert isinstance(score, IdeaScore)
        assert score.total > 0

    def test_score_happy_emotion_high_virality(self):
        scorer = IdeaScorer()
        event = ContentEvent(event_id="e1", title="Test", emotion="happy", keywords=["comedy"])
        score = scorer.score(event)
        assert score.virality >= 7

    def test_score_sarcastic_highest_virality(self):
        scorer = IdeaScorer()
        event = ContentEvent(event_id="e1", title="Test", emotion="sarcastic", keywords=[])
        score = scorer.score(event)
        assert score.virality >= 8

    def test_score_brand_alignment(self):
        scorer = IdeaScorer()
        event = ContentEvent(event_id="e1", title="Test", keywords=["nile", "cup", "football"])
        score = scorer.score(event)
        assert score.brand_alignment >= 7

    def test_score_with_trend_data(self):
        scorer = IdeaScorer()
        event = ContentEvent(event_id="e1", title="Test", keywords=["nile", "cup"])
        trend = {"trending_keywords": ["nile", "cup", "comedy"]}
        score = scorer.score(event, trend_data=trend)
        assert score.trend_relevance >= 7

    def test_score_breaking降低了effort(self):
        scorer = IdeaScorer()
        event_normal = ContentEvent(event_id="e1", title="Test", is_breaking=False)
        event_breaking = ContentEvent(event_id="e2", title="Test", is_breaking=True)
        score_normal = scorer.score(event_normal)
        score_breaking = scorer.score(event_breaking)
        assert score_breaking.effort <= score_normal.effort


class TestContentMultiplier:
    def test_multiply_youtube(self):
        multiplier = ContentMultiplier()
        event = ContentEvent(
            event_id="e1",
            title="Test",
            platforms=[Platform.YOUTUBE],
        )
        result = multiplier.multiply(event)
        assert isinstance(result, ContentMultiplierResult)
        assert result.output_count >= 2
        formats = [o.format for o in result.outputs]
        assert OutputFormat.FULL_EPISODE in formats
        assert OutputFormat.THUMBNAIL in formats

    def test_multiply_tiktok(self):
        multiplier = ContentMultiplier()
        event = ContentEvent(
            event_id="e1",
            title="Test",
            platforms=[Platform.TIKTOK],
        )
        result = multiplier.multiply(event)
        formats = [o.format for o in result.outputs]
        assert OutputFormat.SHORT_CLIP in formats

    def test_multiply_multi_platform(self):
        multiplier = ContentMultiplier()
        event = make_test_event()
        result = multiplier.multiply(event)
        assert result.output_count >= 4
        platforms = set(o.platform for o in result.outputs)
        assert Platform.YOUTUBE in platforms
        assert Platform.TIKTOK in platforms

    def test_multiply_estimated_hours(self):
        multiplier = ContentMultiplier()
        event = ContentEvent(
            event_id="e1",
            title="Test",
            platforms=[Platform.YOUTUBE],
        )
        result = multiplier.multiply(event)
        assert result.estimated_hours_by_stage.get("full_episode", 0) > 0

    def test_multiply_quote_card_all_platforms(self):
        multiplier = ContentMultiplier()
        for platform in Platform:
            event = ContentEvent(event_id="e1", title="Test", platforms=[platform])
            result = multiplier.multiply(event)
            quote_cards = [o for o in result.outputs if o.format == OutputFormat.QUOTE_CARD]
            assert len(quote_cards) == 1

    def test_output_aspect_ratios(self):
        multiplier = ContentMultiplier()
        event = make_test_event()
        result = multiplier.multiply(event)
        for output in result.outputs:
            if output.format == OutputFormat.SHORT_CLIP:
                assert output.aspect_ratio == "9:16"
            elif output.format == OutputFormat.FULL_EPISODE:
                assert output.aspect_ratio == "16:9"


class TestTrendTriage:
    def test_triage_sorted_by_score(self):
        triage = TrendTriage()
        ideas = [
            ContentEvent(event_id="e1", title="Boring", emotion="neutral", keywords=[]),
            ContentEvent(
                event_id="e2", title="Funny", emotion="sarcastic", keywords=["nile", "cup"]
            ),
        ]
        result = triage.triage(ideas)
        assert len(result) == 2
        assert result[0][1].total >= result[1][1].total

    def test_classify_go(self):
        triage = TrendTriage()
        score = IdeaScore(
            virality=9, brand_alignment=9, effort=2, trend_relevance=8, audience_fit=9
        )
        score.compute_total()
        assert triage.classify(score) == "GO"

    def test_classify_maybe(self):
        triage = TrendTriage()
        score = IdeaScore(
            virality=5, brand_alignment=5, effort=5, trend_relevance=5, audience_fit=5
        )
        score.compute_total()
        result = triage.classify(score)
        assert result in ("GO", "MAYBE")

    def test_classify_no(self):
        triage = TrendTriage()
        score = IdeaScore(
            virality=1, brand_alignment=1, effort=9, trend_relevance=1, audience_fit=1
        )
        score.compute_total()
        assert triage.classify(score) == "NO"


class TestEnums:
    def test_output_formats(self):
        assert OutputFormat.FULL_EPISODE == "full_episode"
        assert len(list(OutputFormat)) == 9

    def test_platforms(self):
        assert Platform.YOUTUBE == "youtube"
        assert len(list(Platform)) == 5

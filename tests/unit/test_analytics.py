"""Tests for analytics feedback loop (Plan Sections 11.1-11.3)."""

from __future__ import annotations

import pytest

from kora.engines.analytics import (
    AnalyticsInterpreter,
    AnalyticsReport,
    Comment,
    CommentAnalyzer,
    CommentCluster,
    CommentSentiment,
    ClusteredComment,
    ContentCategory,
    MetricType,
    PerformanceMetric,
)


def make_test_comments() -> list[Comment]:
    return [
        Comment(comment_id="c1", text="The animation looks amazing! Love the art style"),
        Comment(comment_id="c2", text="The story is boring and too slow"),
        Comment(comment_id="c3", text="You should add more comedy scenes"),
        Comment(comment_id="c4", text="How do you make the lip sync so good?"),
        Comment(comment_id="c5", text="Hamza is the best character ever!"),
        Comment(comment_id="c6", text="The audio quality needs improvement"),
        Comment(comment_id="c7", text="Funny episode! Keep it up!"),
        Comment(comment_id="c8", text="I want more episodes like this"),
        Comment(comment_id="c9", text="The graphics are terrible this time"),
        Comment(comment_id="c10", text="Why is the episode so short?"),
    ]


def make_test_report() -> AnalyticsReport:
    return AnalyticsReport(
        episode_id="ep001",
        metrics=[
            PerformanceMetric(metric_type=MetricType.VIEWS, value=5000, previous_value=4000),
            PerformanceMetric(
                metric_type=MetricType.ENGAGEMENT_RATE, value=0.03, previous_value=0.04
            ),
            PerformanceMetric(metric_type=MetricType.COMMENTS, value=150, previous_value=100),
            PerformanceMetric(metric_type=MetricType.WATCH_TIME, value=120, previous_value=150),
        ],
    )


class TestPerformanceMetric:
    def test_change_pct(self):
        m = PerformanceMetric(metric_type=MetricType.VIEWS, value=150, previous_value=100)
        assert m.change_pct == 50.0

    def test_change_pct_decrease(self):
        m = PerformanceMetric(metric_type=MetricType.VIEWS, value=80, previous_value=100)
        assert m.change_pct == -20.0

    def test_target_pct(self):
        m = PerformanceMetric(metric_type=MetricType.VIEWS, value=80, target_value=100)
        assert m.target_pct == 80.0

    def test_no_previous_value(self):
        m = PerformanceMetric(metric_type=MetricType.VIEWS, value=100)
        assert m.change_pct == 0.0


class TestCommentAnalyzer:
    def test_analyze_comments(self):
        analyzer = CommentAnalyzer()
        comments = make_test_comments()
        result = analyzer.analyze_comments(comments)
        assert len(result) == 10
        assert all(isinstance(cc, ClusteredComment) for cc in result)

    def test_cluster_assignment(self):
        analyzer = CommentAnalyzer()
        comments = make_test_comments()
        result = analyzer.analyze_comments(comments)
        clusters = [cc.cluster for cc in result]
        assert "visual_quality" in clusters
        assert "story" in clusters
        assert "comedy" in clusters

    def test_sentiment_positive(self):
        analyzer = CommentAnalyzer()
        result = analyzer.analyze_comments(
            [Comment(comment_id="c1", text="I love this! Amazing work! Best episode!")]
        )
        assert result[0].sentiment == CommentSentiment.POSITIVE

    def test_sentiment_negative(self):
        analyzer = CommentAnalyzer()
        result = analyzer.analyze_comments(
            [Comment(comment_id="c1", text="This is terrible and boring. Worst episode ever.")]
        )
        assert result[0].sentiment == CommentSentiment.NEGATIVE

    def test_sentiment_suggestion(self):
        analyzer = CommentAnalyzer()
        result = analyzer.analyze_comments(
            [Comment(comment_id="c1", text="You should add more comedy scenes please")]
        )
        assert result[0].sentiment == CommentSentiment.SUGGESTION

    def test_sentiment_question(self):
        analyzer = CommentAnalyzer()
        result = analyzer.analyze_comments(
            [Comment(comment_id="c1", text="How do you make the lip sync? Why is it so good?")]
        )
        assert result[0].sentiment == CommentSentiment.QUESTION

    def test_get_clusters(self):
        analyzer = CommentAnalyzer()
        comments = make_test_comments()
        clustered = analyzer.analyze_comments(comments)
        clusters = analyzer.get_clusters(clustered)
        assert len(clusters) > 0
        assert all(isinstance(c, CommentCluster) for c in clusters)

    def test_cluster_priority(self):
        analyzer = CommentAnalyzer()
        # Create 10 comments in same cluster
        comments = [Comment(comment_id=f"c{i}", text="The animation is amazing") for i in range(10)]
        clustered = analyzer.analyze_comments(comments)
        clusters = analyzer.get_clusters(clustered)
        assert clusters[0].priority == 2  # high

    def test_keywords_extracted(self):
        analyzer = CommentAnalyzer()
        result = analyzer.analyze_comments(
            [Comment(comment_id="c1", text="The animation looks great")]
        )
        assert "animation" in result[0].keywords

    def test_confidence_score(self):
        analyzer = CommentAnalyzer()
        result = analyzer.analyze_comments(
            [Comment(comment_id="c1", text="The animation style looks amazing")]
        )
        assert result[0].confidence > 0.5


class TestAnalyticsInterpreter:
    def test_interpret_low_engagement(self):
        interpreter = AnalyticsInterpreter()
        report = make_test_report()
        result = interpreter.interpret(report)
        assert len(result.insights) > 0
        assert any("engagement" in i.lower() for i in result.insights)

    def test_interpret_high_comments(self):
        interpreter = AnalyticsInterpreter()
        report = make_test_report()
        result = interpreter.interpret(report)
        assert any("comment" in i.lower() for i in result.insights)

    def test_interpret_recommendations(self):
        interpreter = AnalyticsInterpreter()
        report = make_test_report()
        result = interpreter.interpret(report)
        assert len(result.recommendations) > 0

    def test_interpret_action_items(self):
        interpreter = AnalyticsInterpreter()
        report = make_test_report()
        report.top_clusters = [("comedy", 15), ("story", 8)]
        result = interpreter.interpret(report)
        assert len(result.action_items) > 0


class TestCommentCluster:
    def test_cluster_count(self):
        cluster = CommentCluster(
            cluster_id="test",
            name="Test",
            comments=[
                Comment(comment_id="c1", text="test"),
                Comment(comment_id="c2", text="test2"),
            ],
        )
        assert cluster.count == 2


class TestEnums:
    def test_metric_types(self):
        assert MetricType.VIEWS == "views"
        assert MetricType.ENGAGEMENT_RATE == "engagement_rate"

    def test_sentiments(self):
        assert CommentSentiment.POSITIVE == "positive"
        assert len(list(CommentSentiment)) == 5

    def test_content_categories(self):
        assert ContentCategory.COMEDY == "comedy"
        assert len(list(ContentCategory)) == 5

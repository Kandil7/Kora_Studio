"""Tests for SEO engine."""

from kora.engines.seo import (
    Platform,
    SEOEngine,
    SEOMetadata,
    SEORecommendation,
)


class TestPlatform:
    def test_platforms(self):
        assert Platform.YOUTUBE == "youtube"
        assert Platform.TIKTOK == "tiktok"
        assert Platform.INSTAGRAM == "instagram"
        assert Platform.TWITTER == "twitter"


class TestSEOMetadata:
    def test_default_metadata(self):
        meta = SEOMetadata()
        assert meta.language == "ar"
        assert meta.tags == []

    def test_metadata_with_tags(self):
        meta = SEOMetadata(tags=["kora", "football"], hashtags=["#kora"])
        assert len(meta.tags) == 2
        assert "#kora" in meta.hashtags


class TestSEORecommendation:
    def test_recommendation(self):
        rec = SEORecommendation(
            category="title",
            issue="Too short",
            suggestion="Add more keywords",
            priority="high",
        )
        assert rec.priority == "high"


class TestSEOEngine:
    def setup_method(self):
        self.engine = SEOEngine()

    def test_generate_metadata_youtube(self):
        meta = self.engine.generate_metadata(
            episode_title_ar="وعد أوروبا",
            episode_title_en="Europe's Promise",
            episode_number=1,
            universe="PRIME",
            platform=Platform.YOUTUBE,
        )
        assert "وعد أوروبا" in meta.title_ar
        assert "Episode 1" in meta.title_en
        assert len(meta.tags) >= 5
        assert len(meta.hashtags) > 0

    def test_generate_metadata_tiktok(self):
        meta = self.engine.generate_metadata(
            episode_title_ar="كورة",
            episode_title_en="football",
            platform=Platform.TIKTOK,
        )
        assert "fyp" in meta.hashtags

    def test_title_truncation(self):
        long_title = "هذا عنوان طويل جداً " * 20
        meta = self.engine.generate_metadata(
            episode_title_ar=long_title,
            episode_title_en="Very Long Title",
            platform=Platform.YOUTUBE,
        )
        assert len(meta.title_ar) <= 100

    def test_tags_include_universe(self):
        meta = self.engine.generate_metadata(
            episode_title_ar="test",
            episode_title_en="test",
            universe="CHAOS",
        )
        assert "comedy" in meta.tags

    def test_tags_no_duplicates(self):
        meta = self.engine.generate_metadata(
            episode_title_ar="test",
            episode_title_en="test",
            universe="PRIME",
            extra_tags=["كورة"],
        )
        assert len(meta.tags) == len(set(meta.tags))

    def test_description_arabic(self):
        meta = self.engine.generate_metadata(
            episode_title_ar="test",
            episode_title_en="test",
            episode_number=5,
        )
        assert "الحلقة 5" in meta.description_ar
        assert "كل كورة ليها حكاية" in meta.description_ar

    def test_description_english(self):
        meta = self.engine.generate_metadata(
            episode_title_ar="test",
            episode_title_en="My Episode",
            episode_number=3,
        )
        assert "Episode 3" in meta.description_en
        assert "Every ball has a story" in meta.description_en

    def test_analyze_metadata_clean(self):
        meta = SEOMetadata(
            title_ar="title",
            tags=["a", "b", "c", "d", "e", "f"],
            description_ar="desc",
        )
        recs = self.engine.analyze_metadata(meta, Platform.YOUTUBE)
        assert len(recs) == 0

    def test_analyze_metadata_missing_title(self):
        meta = SEOMetadata(tags=["a"] * 10, description_ar="desc")
        recs = self.engine.analyze_metadata(meta)
        assert any(r.issue == "Missing Arabic title" for r in recs)

    def test_analyze_metadata_few_tags(self):
        meta = SEOMetadata(title_ar="title", tags=["a", "b"], description_ar="desc")
        recs = self.engine.analyze_metadata(meta)
        assert any("tags" in r.issue.lower() for r in recs)

    def test_analyze_metadata_no_description(self):
        meta = SEOMetadata(title_ar="title", tags=["a"] * 10)
        recs = self.engine.analyze_metadata(meta)
        assert any("Arabic description" in r.issue for r in recs)

    def test_universal_tags(self):
        assert "كورة" in self.engine.UNIVERSAL_TAGS
        assert "كرة القدم" in self.engine.UNIVERSAL_TAGS

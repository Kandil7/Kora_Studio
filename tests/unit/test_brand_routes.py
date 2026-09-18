"""Tests for brand API routes — عالم الكورة (ALAM EL KORA)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from kora.apps.api.main import app


@pytest.fixture
def client():
    return TestClient(app)


class TestBrandSummary:
    def test_summary(self, client) -> None:
        r = client.get("/api/brand/summary")
        assert r.status_code == 200
        data = r.json()
        assert data["name"] == "ALAM EL KORA"
        assert data["name_ar"] == "عالم الكورة"
        assert data["tagline"] == "كل كورة ليها حكاية"
        assert data["type"] == "Storyworld IP"
        assert "colors" in data
        assert "fonts" in data

    def test_summary_has_description(self, client) -> None:
        r = client.get("/api/brand/summary")
        data = r.json()
        assert "description" in data
        assert len(data["description"]) > 10

    def test_summary_has_logo_concept(self, client) -> None:
        r = client.get("/api/brand/summary")
        data = r.json()
        assert "logo_concept" in data
        assert "بوابة المدرج" in data["logo_concept"]


class TestBrandColors:
    def test_colors(self, client) -> None:
        r = client.get("/api/brand/colors")
        assert r.status_code == 200
        data = r.json()
        palette = data["palette"]
        assert palette["primary"] == "#0B1F3A"
        assert palette["accent"] == "#C99A2E"
        assert palette["neutral"] == "#F4F1EA"
        assert palette["secondary"] == "#1F6B4F"
        assert palette["urgent"] == "#E56B2F"

    def test_colors_have_names(self, client) -> None:
        r = client.get("/api/brand/colors")
        data = r.json()
        assert "names" in data
        assert "primary" in data["names"]
        assert "كحلي ليلي" in data["names"]["primary"]

    def test_colors_have_ratio(self, client) -> None:
        r = client.get("/api/brand/colors")
        data = r.json()
        assert "ratio" in data
        assert "%" in data["ratio"]


class TestBrandFonts:
    def test_fonts(self, client) -> None:
        r = client.get("/api/brand/fonts")
        assert r.status_code == 200
        data = r.json()
        assert data["display"] == "Cairo Black"
        assert data["body"] == "Tajawal"
        assert data["data"] == "IBM Plex Sans Arabic"


class TestBrandRedLines:
    def test_red_lines_structure(self, client) -> None:
        r = client.get("/api/brand/red-lines")
        assert r.status_code == 200
        data = r.json()
        assert "absolute" in data
        assert "comedy_policy" in data
        assert "naming_policy" in data

    def test_red_lines_absolute(self, client) -> None:
        r = client.get("/api/brand/red-lines")
        data = r.json()
        assert isinstance(data["absolute"], list)
        assert len(data["absolute"]) >= 7

    def test_red_lines_comedy_policy(self, client) -> None:
        r = client.get("/api/brand/red-lines")
        data = r.json()
        comedy = data["comedy_policy"]
        assert "mock" in comedy
        assert "never_mock" in comedy
        assert len(comedy["mock"]) >= 5
        assert len(comedy["never_mock"]) >= 5

    def test_red_lines_naming_policy(self, client) -> None:
        r = client.get("/api/brand/red-lines")
        data = r.json()
        naming = data["naming_policy"]
        assert "original" in naming
        assert "real_names" in naming


class TestBrandPlatforms:
    def test_platforms(self, client) -> None:
        r = client.get("/api/brand/platforms")
        assert r.status_code == 200
        data = r.json()
        assert "youtube" in data
        assert "tiktok" in data
        assert data["youtube"]["universe"] == "PRIME"
        assert data["tiktok"]["universe"] == "TRENDVERSE"


class TestBrandTaglines:
    def test_taglines(self, client) -> None:
        r = client.get("/api/brand/taglines")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 3
        assert data[0]["primary"] is True
        assert data[0]["text"] == "كل كورة ليها حكاية"


class TestBrandReview:
    def test_review_clean(self, client) -> None:
        r = client.post("/api/brand/review", json={"text": "A funny sketch about the mascot"})
        assert r.status_code == 200
        data = r.json()
        assert data["passed"] is True
        assert len(data["issues"]) == 0

    def test_review_flagged(self, client) -> None:
        r = client.post("/api/brand/review", json={"text": "This is politics and hate speech"})
        assert r.status_code == 200
        data = r.json()
        assert len(data["issues"]) > 0

    def test_review_empty(self, client) -> None:
        r = client.post("/api/brand/review", json={"text": ""})
        assert r.status_code == 200
        data = r.json()
        assert data["text_length"] == 0

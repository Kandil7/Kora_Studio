"""Tests for brand API routes."""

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
        assert data["name"] == "Kora Comedy"
        assert data["mascot"] == "Kory"
        assert "colors" in data


class TestBrandColors:
    def test_colors(self, client) -> None:
        r = client.get("/api/brand/colors")
        assert r.status_code == 200
        data = r.json()
        assert data["primary"] == "#0A0A0A"
        assert data["secondary"] == "#00FF87"


class TestBrandRedLines:
    def test_red_lines(self, client) -> None:
        r = client.get("/api/brand/red-lines")
        assert r.status_code == 200
        lines = r.json()
        assert isinstance(lines, list)
        assert len(lines) >= 5


class TestBrandPlatforms:
    def test_platforms(self, client) -> None:
        r = client.get("/api/brand/platforms")
        assert r.status_code == 200
        data = r.json()
        assert "youtube" in data
        assert "tiktok" in data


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

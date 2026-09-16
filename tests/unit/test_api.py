"""Tests for FastAPI backend (P17a).

Covers:
- Health check endpoint
- Episode CRUD endpoints
- Character management endpoints
- Analytics queries
- Batch job listing
- System status
"""

import pytest
from fastapi.testclient import TestClient

from kora.apps.api.main import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


class TestHealth:
    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "version" in data
        assert "components" in data

    def test_root(self, client):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Kora Studio API"
        assert "docs" in data

    def test_dashboard(self, client):
        response = client.get("/dashboard")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]


class TestEpisodes:
    def test_list_episodes_empty(self, client):
        response = client.get("/api/episodes")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_get_episode_not_found(self, client):
        response = client.get("/api/episodes/nonexistent")
        assert response.status_code == 404

    def test_delete_episode_not_found(self, client):
        response = client.delete("/api/episodes/nonexistent")
        assert response.status_code == 404


class TestCharacters:
    def test_list_characters(self, client):
        response = client.get("/api/characters")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_character(self, client):
        response = client.post(
            "/api/characters",
            params={
                "character_id": "test_char",
                "name": "Test Character",
                "name_arabic": "شخص تجريبي",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "test_char"
        assert data["name"] == "Test Character"

    def test_validate_character_not_found(self, client):
        response = client.get("/api/characters/nonexistent/validate")
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is False
        assert len(data["issues"]) > 0


class TestAnalytics:
    def test_get_analytics(self, client):
        response = client.get("/api/analytics")
        assert response.status_code == 200
        data = response.json()
        assert "total_episodes" in data
        assert "avg_ctr" in data


class TestBatches:
    def test_list_batches(self, client):
        response = client.get("/api/batches")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestSystem:
    def test_system_status(self, client):
        response = client.get("/api/system/status")
        assert response.status_code == 200
        data = response.json()
        assert "gpu" in data
        assert "ram_gb" in data
        assert "version" in data

    def test_test_providers(self, client):
        response = client.get("/api/system/test-providers")
        assert response.status_code == 200
        data = response.json()
        assert "ollama" in data
        assert "comfyui" in data
        assert "ffmpeg" in data
        # Each provider should have available + error fields
        for provider in ["ollama", "comfyui", "ffmpeg"]:
            assert "available" in data[provider]
            assert "error" in data[provider]

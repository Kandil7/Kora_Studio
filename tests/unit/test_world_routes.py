"""Tests for world bible API routes."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from kora.apps.api.main import app


@pytest.fixture
def client():
    return TestClient(app)


class TestWorldSummary:
    def test_summary(self, client) -> None:
        r = client.get("/api/world/summary")
        assert r.status_code == 200
        data = r.json()
        assert "clubs" in data or "total_clubs" in data


class TestWorldClubs:
    def test_list_clubs(self, client) -> None:
        r = client.get("/api/world/clubs")
        assert r.status_code == 200
        clubs = r.json()
        assert isinstance(clubs, list)
        assert len(clubs) > 0

    def test_list_clubs_by_region(self, client) -> None:
        r = client.get("/api/world/clubs?region=egypt")
        assert r.status_code == 200
        clubs = r.json()
        assert isinstance(clubs, list)

    def test_get_club_not_found(self, client) -> None:
        r = client.get("/api/world/clubs/nonexistent")
        assert r.status_code == 404

    def test_get_club(self, client) -> None:
        # Get first club from list
        list_r = client.get("/api/world/clubs")
        clubs = list_r.json()
        if clubs:
            club_id = clubs[0]["id"]
            r = client.get(f"/api/world/clubs/{club_id}")
            assert r.status_code == 200
            data = r.json()
            assert data["id"] == club_id


class TestWorldCharacters:
    def test_list_characters(self, client) -> None:
        r = client.get("/api/world/characters")
        assert r.status_code == 200
        chars = r.json()
        assert isinstance(chars, list)

    def test_get_character_not_found(self, client) -> None:
        r = client.get("/api/world/characters/nonexistent")
        assert r.status_code == 404

    def test_get_character(self, client) -> None:
        list_r = client.get("/api/world/characters")
        chars = list_r.json()
        if chars:
            char_id = chars[0]["id"]
            r = client.get(f"/api/world/characters/{char_id}")
            assert r.status_code == 200


class TestWorldTournaments:
    def test_list_tournaments(self, client) -> None:
        r = client.get("/api/world/tournaments")
        assert r.status_code == 200
        tours = r.json()
        assert isinstance(tours, list)

    def test_get_tournament_not_found(self, client) -> None:
        r = client.get("/api/world/tournaments/nonexistent")
        assert r.status_code == 404


class TestWorldCoaches:
    def test_list_coaches(self, client) -> None:
        r = client.get("/api/world/coaches")
        assert r.status_code == 200
        coaches = r.json()
        assert isinstance(coaches, list)

    def test_get_coach_not_found(self, client) -> None:
        r = client.get("/api/world/coaches/nonexistent")
        assert r.status_code == 404


class TestWorldMedia:
    def test_list_media(self, client) -> None:
        r = client.get("/api/world/media")
        assert r.status_code == 200
        media = r.json()
        assert isinstance(media, list)

    def test_get_media_not_found(self, client) -> None:
        r = client.get("/api/world/media/nonexistent")
        assert r.status_code == 404


class TestWorldStadiums:
    def test_list_stadiums(self, client) -> None:
        r = client.get("/api/world/stadiums")
        assert r.status_code == 200
        stadiums = r.json()
        assert isinstance(stadiums, list)

    def test_get_stadium_not_found(self, client) -> None:
        r = client.get("/api/world/stadiums/nonexistent")
        assert r.status_code == 404


class TestWorldUniverses:
    def test_list_universes(self, client) -> None:
        r = client.get("/api/world/universes")
        assert r.status_code == 200
        universes = r.json()
        assert isinstance(universes, list)


class TestWorldMap:
    def test_world_map(self, client) -> None:
        r = client.get("/api/world/map")
        assert r.status_code == 200


class TestWorldPipeline:
    def test_content_pipeline(self, client) -> None:
        r = client.get("/api/world/pipeline")
        assert r.status_code == 200

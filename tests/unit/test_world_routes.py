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


class TestWorldClubsAdvanced:
    def test_list_clubs_by_country(self, client) -> None:
        r = client.get("/api/world/clubs?country=مصر")
        assert r.status_code == 200
        clubs = r.json()
        assert isinstance(clubs, list)

    def test_get_club_rival(self, client) -> None:
        # Get a club that has a rival
        list_r = client.get("/api/world/clubs")
        clubs = list_r.json()
        for club in clubs:
            if club.get("rival"):
                r = client.get(f"/api/world/clubs/{club['id']}/rival")
                assert r.status_code == 200
                data = r.json()
                assert "club" in data or "rival" in data
                return
        # If no club has rival, test the endpoint anyway
        if clubs:
            r = client.get(f"/api/world/clubs/{clubs[0]['id']}/rival")
            assert r.status_code == 200


class TestWorldCharactersAdvanced:
    def test_list_characters_by_role(self, client) -> None:
        r = client.get("/api/world/characters?role=hero")
        assert r.status_code == 200
        chars = r.json()
        assert isinstance(chars, list)

    def test_list_characters_by_type(self, client) -> None:
        r = client.get("/api/world/characters?type=original")
        assert r.status_code == 200
        chars = r.json()
        assert isinstance(chars, list)


class TestWorldTournamentsAdvanced:
    def test_list_tournaments_by_type(self, client) -> None:
        r = client.get("/api/world/tournaments?type=world")
        assert r.status_code == 200
        tours = r.json()
        assert isinstance(tours, list)

    def test_get_tournament(self, client) -> None:
        list_r = client.get("/api/world/tournaments")
        tours = list_r.json()
        if tours:
            tour_id = tours[0]["id"]
            r = client.get(f"/api/world/tournaments/{tour_id}")
            assert r.status_code == 200


class TestWorldCoachesAdvanced:
    def test_list_coaches_by_club(self, client) -> None:
        r = client.get("/api/world/coaches?club=nile_fc")
        assert r.status_code == 200
        coaches = r.json()
        assert isinstance(coaches, list)

    def test_get_coach(self, client) -> None:
        list_r = client.get("/api/world/coaches")
        coaches = list_r.json()
        if coaches:
            coach_id = coaches[0]["id"]
            r = client.get(f"/api/world/coaches/{coach_id}")
            assert r.status_code == 200


class TestWorldMediaAdvanced:
    def test_list_media_by_type(self, client) -> None:
        r = client.get("/api/world/media?type=commentator")
        assert r.status_code == 200
        media = r.json()
        assert isinstance(media, list)

    def test_get_media(self, client) -> None:
        list_r = client.get("/api/world/media")
        media = list_r.json()
        if media:
            media_id = media[0]["id"]
            r = client.get(f"/api/world/media/{media_id}")
            assert r.status_code == 200


class TestWorldStadiumsAdvanced:
    def test_list_stadiums_by_country(self, client) -> None:
        r = client.get("/api/world/stadiums?country=مصر")
        assert r.status_code == 200
        stadiums = r.json()
        assert isinstance(stadiums, list)

    def test_get_stadium(self, client) -> None:
        list_r = client.get("/api/world/stadiums")
        stadiums = list_r.json()
        if stadiums:
            stadium_id = stadiums[0]["id"]
            r = client.get(f"/api/world/stadiums/{stadium_id}")
            assert r.status_code == 200

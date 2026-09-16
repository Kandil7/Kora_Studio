"""Tests for the World Bible system (ALAM_EL_KORA)."""

from __future__ import annotations

from pathlib import Path

from kora.core.world_bible import load_world_bible

ALAM_DIR = Path(__file__).parent.parent.parent / "ALAM_EL_KORA"


class TestWorldBibleLoading:
    """Test world bible loading from YAML files."""

    def test_load_world_bible(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        assert bible is not None
        assert bible._loaded is True

    def test_load_clubs(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        assert len(bible.clubs) >= 15  # At least 15 clubs

    def test_load_characters(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        assert len(bible.characters) >= 8  # At least 8 characters

    def test_load_tournaments(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        assert len(bible.tournaments) >= 5  # At least 5 tournaments

    def test_load_universes(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        assert len(bible.universes) == 6  # 6 universes


class TestClubData:
    """Test club data structures."""

    def test_nile_fc_exists(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        assert "nile_fc" in bible.clubs

    def test_nile_fc_fields(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        nile = bible.clubs["nile_fc"]
        assert nile.name_ar == "نادي النيل"
        assert nile.name_en == "Nile FC"
        assert nile.city == "القاهرة"
        assert nile.country == "مصر"
        assert nile.founded == 1907

    def test_fortress_fc_rival(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        fortress = bible.clubs["fortress_fc"]
        assert fortress.rival == "nile_fc"

    def test_clubs_by_region(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        egypt_clubs = bible.get_clubs_by_region("mena")
        assert len(egypt_clubs) >= 5

    def test_clubs_by_country(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        saudi_clubs = bible.get_clubs_by_country("السعودية")
        assert len(saudi_clubs) >= 3

    def test_search_clubs(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        results = bible.search_clubs("نيل")
        assert len(results) >= 1
        assert any(c.id == "nile_fc" for c in results)

    def test_rivalry(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        club, rival = bible.get_rivalry("nile_fc")
        assert club is not None
        assert rival is not None
        assert rival.id == "fortress_fc"


class TestCharacterData:
    """Test character data structures."""

    def test_kory_exists(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        assert "kory" in bible.characters

    def test_kory_fields(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        kory = bible.characters["kory"]
        assert kory.name_ar == "كورى"
        assert kory.type == "original"
        assert kory.role == "hero"
        assert "prime" in kory.universe

    def test_hamza_exists(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        assert "hamza" in bible.characters

    def test_characters_by_role(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        heroes = bible.get_characters_by_role("hero")
        assert len(heroes) >= 2

    def test_characters_by_type(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        originals = bible.get_characters_by_type("original")
        assert len(originals) >= 5

    def test_search_characters(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        results = bible.search_characters("حمزة")
        assert len(results) >= 1


class TestTournamentData:
    """Test tournament data structures."""

    def test_galaxy_cup_exists(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        assert "kora_galaxy_cup" in bible.tournaments

    def test_galaxy_cup_fields(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        cup = bible.tournaments["kora_galaxy_cup"]
        assert cup.name_ar == "كأس مجرة الكرة"
        assert cup.type == "world"
        assert cup.teams == 32

    def test_tournaments_by_type(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        special = bible.get_tournaments_by_type("special")
        assert len(special) >= 2


class TestUniverseData:
    """Test universe definitions."""

    def test_prime_universe(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        assert "prime" in bible.universes
        prime = bible.universes["prime"]
        assert prime.name_ar == "الكون الأساسي"

    def test_six_universes(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        expected = {"prime", "what_if", "chaos", "legends", "mockumentary", "trendverse"}
        assert set(bible.universes.keys()) == expected


class TestWorldBibleSummary:
    """Test world bible summary and pipeline."""

    def test_summary(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        s = bible.summary()
        assert s["clubs"] >= 15
        assert s["characters"] >= 8
        assert s["tournaments"] >= 5
        assert s["universes"] == 6
        assert "mena" in s["regions"]
        assert "مصر" in s["countries"]

    def test_world_map(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        wm = bible.get_world_map()
        assert "مصر" in wm
        assert len(wm["مصر"]) >= 3

    def test_content_pipeline(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        pipeline = bible.get_content_pipeline()
        assert "step_1" in pipeline
        assert "step_8" in pipeline
        assert len(pipeline) == 8

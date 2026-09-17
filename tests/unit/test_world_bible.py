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


class TestWorldBibleQueryMethods:
    """Test query methods not previously covered."""

    def test_get_coaches_by_club(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        coaches = bible.get_coaches_by_club("nile_fc")
        assert isinstance(coaches, list)

    def test_get_media_by_type(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        # Try with a type that may exist
        media = bible.get_media_by_type("commentator")
        assert isinstance(media, list)

    def test_get_stadiums_by_country(self) -> None:
        bible = load_world_bible(ALAM_DIR)
        stadiums = bible.get_stadiums_by_country("مصر")
        assert isinstance(stadiums, list)

    def test_get_rivalry_no_rival(self) -> None:
        """Club with no rival should return (club, None)."""
        bible = load_world_bible(ALAM_DIR)
        # Find a club with no rival
        for club in bible.clubs.values():
            if not club.rival:
                club_result, rival_result = bible.get_rivalry(club.id)
                assert club_result is not None
                assert rival_result is None
                return
        # If all clubs have rivals, test with a non-existent club
        club_result, rival_result = bible.get_rivalry("nonexistent_club")
        assert club_result is None
        assert rival_result is None

    def test_get_rivalry_nonexistent_club(self) -> None:
        """Non-existent club should return (None, None)."""
        bible = load_world_bible(ALAM_DIR)
        club, rival = bible.get_rivalry("does_not_exist")
        assert club is None
        assert rival is None


class TestWorldBibleMissingDirs:
    """Test behavior when world bible directories are missing."""

    def test_missing_dirs_loads_empty(self, tmp_path) -> None:
        """Loading from a dir with no subdirs should result in empty collections."""
        from kora.core.world_bible import WorldBible

        bible = WorldBible(base_dir=tmp_path)
        bible.load()
        assert len(bible.clubs) == 0
        assert len(bible.characters) == 0
        assert len(bible.coaches) == 0
        assert len(bible.media) == 0
        assert len(bible.stadiums) == 0
        assert len(bible.tournaments) == 0
        assert len(bible.universes) == 0  # _load_universes returns early when dir missing

    def test_corrupt_yaml_in_clubs(self, tmp_path) -> None:
        """Corrupt YAML files should be skipped without crashing."""
        from kora.core.world_bible import WorldBible

        clubs_dir = tmp_path / "CLUBS"
        clubs_dir.mkdir()
        (clubs_dir / "bad.yaml").write_text("{{{{invalid yaml", encoding="utf-8")

        bible = WorldBible(base_dir=tmp_path)
        bible._load_clubs()
        assert len(bible.clubs) == 0

    def test_corrupt_yaml_in_characters(self, tmp_path) -> None:
        from kora.core.world_bible import WorldBible

        chars_dir = tmp_path / "CHARACTERS"
        chars_dir.mkdir()
        (chars_dir / "bad.yaml").write_text("not: [valid: yaml: {broken", encoding="utf-8")

        bible = WorldBible(base_dir=tmp_path)
        bible._load_characters()
        assert len(bible.characters) == 0

    def test_corrupt_yaml_in_coaches(self, tmp_path) -> None:
        from kora.core.world_bible import WorldBible

        coaches_dir = tmp_path / "COACHES"
        coaches_dir.mkdir()
        (coaches_dir / "bad.yaml").write_text(":::bad", encoding="utf-8")

        bible = WorldBible(base_dir=tmp_path)
        bible._load_coaches()
        assert len(bible.coaches) == 0

    def test_corrupt_yaml_in_media(self, tmp_path) -> None:
        from kora.core.world_bible import WorldBible

        media_dir = tmp_path / "MEDIA"
        media_dir.mkdir()
        (media_dir / "bad.yaml").write_text("{{bad}}", encoding="utf-8")

        bible = WorldBible(base_dir=tmp_path)
        bible._load_media()
        assert len(bible.media) == 0

    def test_corrupt_yaml_in_stadiums(self, tmp_path) -> None:
        from kora.core.world_bible import WorldBible

        stadiums_dir = tmp_path / "STADIUMS"
        stadiums_dir.mkdir()
        (stadiums_dir / "bad.yaml").write_text(":[{broken", encoding="utf-8")

        bible = WorldBible(base_dir=tmp_path)
        bible._load_stadiums()
        assert len(bible.stadiums) == 0

    def test_corrupt_yaml_in_tournaments(self, tmp_path) -> None:
        from kora.core.world_bible import WorldBible

        tours_dir = tmp_path / "TOURNAMENTS"
        tours_dir.mkdir()
        (tours_dir / "bad.yaml").write_text("invalid: {{yaml", encoding="utf-8")

        bible = WorldBible(base_dir=tmp_path)
        bible._load_tournaments()
        assert len(bible.tournaments) == 0

    def test_load_idempotent(self) -> None:
        """Calling load() twice should not re-read files."""
        bible = load_world_bible(ALAM_DIR)
        count_first = len(bible.clubs)
        bible.load()
        assert len(bible.clubs) == count_first

"""Tests for sound effects engine.

Covers:
- SFXEntry model
- SFXLibrary add/remove/search
- SFXPlacement creation
- SFXTimeline creation
- Football SFX lookup
"""

import pytest

from kora.engines.sound_effects import (
    SFXCategory,
    SFXEntry,
    SFXLibrary,
    SFXPlacement,
    SFXTimeline,
)


class TestSFXEntry:
    def test_defaults(self):
        entry = SFXEntry(id="s1", title="Test", file_path="/tmp/s.wav")
        assert entry.category == SFXCategory.AMBIENT
        assert entry.universal == "ALL"


class TestSFXPlacement:
    def test_defaults(self):
        placement = SFXPlacement(sfx_id="s1", start_seconds=5.0)
        assert placement.volume == 0.5
        assert placement.repeat_count == 1


class TestSFXTimeline:
    def test_defaults(self):
        timeline = SFXTimeline(episode_id="ep01")
        assert timeline.master_volume == 0.5
        assert len(timeline.placements) == 0


class TestSFXLibrary:
    def test_init_creates_dir(self, tmp_path):
        lib_dir = tmp_path / "sfx"
        lib = SFXLibrary(lib_dir)
        assert lib_dir.exists()
        assert lib.sfx_count == 0

    def test_add_sfx(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        src = tmp_path / "whistle.wav"
        src.write_bytes(b"fake wav")

        entry = lib.add_sfx(src, "Whistle", category=SFXCategory.WHISTLE)
        assert entry.title == "Whistle"
        assert entry.category == SFXCategory.WHISTLE
        assert lib.sfx_count == 1

    def test_add_sfx_not_found(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        with pytest.raises(FileNotFoundError):
            lib.add_sfx(tmp_path / "missing.wav", "Missing")

    def test_add_sfx_bad_format(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        src = tmp_path / "bad.txt"
        src.write_text("not audio")
        with pytest.raises(ValueError, match="Unsupported format"):
            lib.add_sfx(src, "Bad")

    def test_search_by_category(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        cats = [SFXCategory.WHISTLE, SFXCategory.GOAL, SFXCategory.WHISTLE]
        for i, cat in enumerate(cats):
            src = tmp_path / f"sfx_{i}_{cat.value}.wav"
            src.write_bytes(b"fake")
            lib.add_sfx(src, f"SFX {i} {cat.value}", category=cat)

        whistles = lib.search(category=SFXCategory.WHISTLE)
        assert len(whistles) == 2
        goals = lib.search(category=SFXCategory.GOAL)
        assert len(goals) == 1

    def test_search_by_universal(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        for u in ["PRIME", "ALL", "CHAOS"]:
            src = tmp_path / f"sfx_{u}.wav"
            src.write_bytes(b"fake")
            lib.add_sfx(src, f"SFX {u}", universal=u)

        prime = lib.search(universal="PRIME")
        assert len(prime) == 2  # PRIME + ALL

    def test_remove_sfx(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        src = tmp_path / "remove.wav"
        src.write_bytes(b"fake")
        entry = lib.add_sfx(src, "Remove Me")

        assert lib.remove_sfx(entry.id)
        assert lib.sfx_count == 0

    def test_remove_nonexistent(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        assert not lib.remove_sfx("nonexistent")

    def test_get_football_sfx(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        for cat in [SFXCategory.WHISTLE, SFXCategory.CROWD_CHEER, SFXCategory.GOAL]:
            src = tmp_path / f"fb_{cat.value}.wav"
            src.write_bytes(b"fake")
            lib.add_sfx(src, f"Football {cat.value}", category=cat)

        football = lib.get_football_sfx()
        assert football["whistle"] is not None
        assert football["crowd_cheer"] is not None
        assert football["goal_net"] is not None
        assert football["ball_kick"] is None

    def test_get_football_sfx_empty(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        football = lib.get_football_sfx()
        assert all(v is None for v in football.values())

    def test_place_sfx(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        placement = lib.place_sfx("s1", start_seconds=5.0, volume=0.7)
        assert placement.sfx_id == "s1"
        assert placement.start_seconds == 5.0
        assert placement.volume == 0.7

    def test_create_timeline(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        timeline = lib.create_timeline("ep01", master_volume=0.6)
        assert timeline.episode_id == "ep01"
        assert timeline.master_volume == 0.6

    def test_all_sfx(self, tmp_path):
        lib = SFXLibrary(tmp_path / "sfx")
        for i in range(3):
            src = tmp_path / f"s{i}.wav"
            src.write_bytes(b"fake")
            lib.add_sfx(src, f"SFX {i}")
        assert len(lib.all_sfx) == 3

"""Tests for background music engine.

Covers:
- MusicTrack model
- MusicLibrary add/remove/search
- MusicCue creation
- MusicMix creation
- Scene selection logic
"""

import tempfile
from pathlib import Path

import pytest

from kora.engines.music import (
    MusicCue,
    MusicGenre,
    MusicLibrary,
    MusicMix,
    MusicMood,
    MusicTrack,
)


class TestMusicTrack:
    def test_defaults(self):
        track = MusicTrack(id="t1", title="Test", file_path="/tmp/t.wav")
        assert track.mood == MusicMood.NEUTRAL
        assert track.loopable is True

    def test_with_mood(self):
        track = MusicTrack(
            id="t1",
            title="Epic",
            file_path="/tmp/t.wav",
            mood=MusicMood.EPIC,
            genre=MusicGenre.ORCHESTRAL,
        )
        assert track.mood == MusicMood.EPIC
        assert track.genre == MusicGenre.ORCHESTRAL


class TestMusicCue:
    def test_defaults(self):
        cue = MusicCue(track_id="t1", start_seconds=0.0, end_seconds=30.0)
        assert cue.volume == 0.3
        assert cue.duck_under_voice is True

    def test_custom_volume(self):
        cue = MusicCue(track_id="t1", start_seconds=0, end_seconds=10, volume=0.6)
        assert cue.volume == 0.6


class TestMusicMix:
    def test_defaults(self):
        mix = MusicMix(episode_id="ep01")
        assert mix.master_volume == 0.3
        assert len(mix.cues) == 0


class TestMusicLibrary:
    def test_init_creates_dir(self, tmp_path):
        lib_dir = tmp_path / "music"
        lib = MusicLibrary(lib_dir)
        assert lib_dir.exists()
        assert lib.track_count == 0

    def test_add_track(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        src = tmp_path / "test.wav"
        src.write_bytes(b"fake wav data")

        track = lib.add_track(src, "Test Track", mood=MusicMood.EPIC)
        assert track.title == "Test Track"
        assert track.mood == MusicMood.EPIC
        assert lib.track_count == 1

    def test_add_track_not_found(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        with pytest.raises(FileNotFoundError):
            lib.add_track(tmp_path / "missing.wav", "Missing")

    def test_add_track_bad_format(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        src = tmp_path / "test.txt"
        src.write_text("not audio")
        with pytest.raises(ValueError, match="Unsupported format"):
            lib.add_track(src, "Bad Format")

    def test_search_by_mood(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        moods = [MusicMood.EPIC, MusicMood.COMEDIC, MusicMood.EPIC]
        for i, mood in enumerate(moods):
            src = tmp_path / f"track_{i}_{mood.value}.wav"
            src.write_bytes(b"fake")
            lib.add_track(src, f"Track {i} {mood.value}", mood=mood)

        epic = lib.search(mood=MusicMood.EPIC)
        assert len(epic) == 2
        comedic = lib.search(mood=MusicMood.COMEDIC)
        assert len(comedic) == 1

    def test_search_by_universal(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        for u in ["PRIME", "CHAOS", "ALL"]:
            src = tmp_path / f"track_{u}.wav"
            src.write_bytes(b"fake")
            lib.add_track(src, f"Track {u}", universal=u)

        prime = lib.search(universal="PRIME")
        assert len(prime) == 2  # PRIME + ALL

    def test_remove_track(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        src = tmp_path / "test.wav"
        src.write_bytes(b"fake")
        track = lib.add_track(src, "Remove Me")

        assert lib.remove_track(track.id)
        assert lib.track_count == 0

    def test_remove_nonexistent(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        assert not lib.remove_track("nonexistent")

    def test_select_for_scene(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        src = tmp_path / "epic.wav"
        src.write_bytes(b"fake")
        lib.add_track(src, "Epic Track", mood=MusicMood.EPIC)

        selected = lib.select_for_scene(MusicMood.EPIC, 60.0)
        assert selected is not None
        assert selected.mood == MusicMood.EPIC

    def test_select_empty_library(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        assert lib.select_for_scene(MusicMood.EPIC, 60.0) is None

    def test_create_cue(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        cue = lib.create_cue("t1", start_seconds=10, duration_seconds=30)
        assert cue.track_id == "t1"
        assert cue.end_seconds == 40.0

    def test_create_episode_mix(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        mix = lib.create_episode_mix("ep01", master_volume=0.5)
        assert mix.episode_id == "ep01"
        assert mix.master_volume == 0.5

    def test_all_tracks(self, tmp_path):
        lib = MusicLibrary(tmp_path / "music")
        for i in range(3):
            src = tmp_path / f"t{i}.wav"
            src.write_bytes(b"fake")
            lib.add_track(src, f"Track {i}")
        assert len(lib.all_tracks) == 3

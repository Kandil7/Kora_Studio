"""Background music engine — library management and track selection.

Manages background music for episodes:
- Library management (add, search, tag tracks)
- Track selection based on mood/scene
- Volume mixing and ducking rules
- Music placement in timeline

Reference: docs/GOLDEN-EPISODE-CRITERIA.md
"""

from __future__ import annotations

import hashlib
import logging
import shutil
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class MusicMood(StrEnum):
    """Mood categories for music selection."""

    EPIC = "epic"
    COMEDIC = "comedic"
    DRAMATIC = "dramatic"
    SUSPENSE = "suspense"
    CELEBRATION = "celebration"
    MELANCHOLY = "melancholy"
    CHAOS = "chaos"
    ROMANTIC = "romantic"
    NEUTRAL = "neutral"


class MusicGenre(StrEnum):
    """Music genre categories."""

    ORCHESTRAL = "orchestral"
    ELECTRONIC = "electronic"
    ARABIC_TRADITIONAL = "arabic_traditional"
    ARABIC_POP = "arabic_pop"
    ROCK = "rock"
    JAZZ = "jazz"
    HIPHOP = "hiphop"
    FOLK = "folk"
    CINEMATIC = "cinematic"


class MusicTrack(BaseModel):
    """A single music track in the library."""

    id: str
    title: str
    file_path: str
    duration_seconds: float = 0.0
    mood: MusicMood = MusicMood.NEUTRAL
    genre: MusicGenre = MusicGenre.CINEMATIC
    bpm: int = 0
    tags: list[str] = Field(default_factory=list)
    loopable: bool = True
    universal: str = "PRIME"  # Which universe this fits
    created_at: str = ""
    hash_sha256: str = ""


class MusicCue(BaseModel):
    """A music placement in a timeline."""

    track_id: str
    start_seconds: float = 0.0
    end_seconds: float = 0.0
    volume: float = 0.3  # 0.0-1.0, background level
    fade_in_seconds: float = 1.0
    fade_out_seconds: float = 2.0
    duck_under_voice: bool = True
    loop: bool = True


class MusicMix(BaseModel):
    """Complete music mix for an episode."""

    episode_id: str
    cues: list[MusicCue] = Field(default_factory=list)
    master_volume: float = 0.3
    duck_volume: float = 0.1  # Volume when voice is active


class MusicLibrary:
    """Background music library manager.

    Data flow: add tracks → search by mood/genre → select → place in timeline
    """

    SUPPORTED_FORMATS = {".mp3", ".wav", ".ogg", ".flac", ".m4a"}

    def __init__(self, library_dir: str | Path) -> None:
        self.library_dir = Path(library_dir)
        self.library_dir.mkdir(parents=True, exist_ok=True)
        self._tracks: dict[str, MusicTrack] = {}
        self._index_file = self.library_dir / "music_index.json"
        self._load_index()

    def _load_index(self) -> None:
        """Load track index from disk."""
        if self._index_file.exists():
            import json

            data = json.loads(self._index_file.read_text(encoding="utf-8"))
            for t in data.get("tracks", []):
                track = MusicTrack(**t)
                self._tracks[track.id] = track
            logger.info("Loaded %d tracks from library index", len(self._tracks))

    def _save_index(self) -> None:
        """Save track index to disk."""
        import json

        data = {"tracks": [t.model_dump() for t in self._tracks.values()]}
        self._index_file.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def add_track(
        self,
        file_path: str | Path,
        title: str,
        mood: MusicMood = MusicMood.NEUTRAL,
        genre: MusicGenre = MusicGenre.CINEMATIC,
        tags: list[str] | None = None,
        universal: str = "PRIME",
        loopable: bool = True,
    ) -> MusicTrack:
        """Add a music track to the library."""
        src = Path(file_path)
        if not src.exists():
            raise FileNotFoundError(f"Music file not found: {src}")
        if src.suffix.lower() not in self.SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported format: {src.suffix}")

        track_id = hashlib.sha256(src.name.encode()).hexdigest()[:12]
        dest = self.library_dir / f"{track_id}{src.suffix}"
        shutil.copy2(src, dest)

        track = MusicTrack(
            id=track_id,
            title=title,
            file_path=str(dest),
            mood=mood,
            genre=genre,
            tags=tags or [],
            universal=universal,
            loopable=loopable,
            hash_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
        )
        self._tracks[track_id] = track
        self._save_index()
        logger.info("Added track: %s (%s)", title, track_id)
        return track

    def search(
        self,
        mood: MusicMood | None = None,
        genre: MusicGenre | None = None,
        tags: list[str] | None = None,
        universal: str | None = None,
    ) -> list[MusicTrack]:
        """Search tracks by mood, genre, tags, or universe."""
        results = list(self._tracks.values())
        if mood:
            results = [t for t in results if t.mood == mood]
        if genre:
            results = [t for t in results if t.genre == genre]
        if tags:
            results = [t for t in results if all(tag in t.tags for tag in tags)]
        if universal:
            results = [t for t in results if t.universal == universal or t.universal == "ALL"]
        return results

    def get_track(self, track_id: str) -> MusicTrack | None:
        """Get a track by ID."""
        return self._tracks.get(track_id)

    def remove_track(self, track_id: str) -> bool:
        """Remove a track from the library."""
        if track_id not in self._tracks:
            return False
        track = self._tracks.pop(track_id)
        dest = Path(track.file_path)
        if dest.exists():
            dest.unlink()
        self._save_index()
        logger.info("Removed track: %s", track_id)
        return True

    def select_for_scene(
        self,
        mood: MusicMood,
        duration_seconds: float,
        universal: str = "PRIME",
    ) -> MusicTrack | None:
        """Select the best track for a scene based on mood and duration."""
        candidates = self.search(mood=mood, universal=universal)
        if not candidates:
            candidates = self.search(universal=universal)
        if not candidates:
            candidates = list(self._tracks.values())
        if not candidates:
            return None

        # Prefer loopable tracks that can cover the duration
        loopable = [t for t in candidates if t.loopable]
        if loopable:
            return loopable[0]
        return candidates[0]

    def create_cue(
        self,
        track_id: str,
        start_seconds: float,
        duration_seconds: float,
        volume: float = 0.3,
        fade_in: float = 1.0,
        fade_out: float = 2.0,
        duck: bool = True,
    ) -> MusicCue:
        """Create a music cue for a timeline."""
        return MusicCue(
            track_id=track_id,
            start_seconds=start_seconds,
            end_seconds=start_seconds + duration_seconds,
            volume=volume,
            fade_in_seconds=fade_in,
            fade_out_seconds=fade_out,
            duck_under_voice=duck,
        )

    def create_episode_mix(
        self,
        episode_id: str,
        cues: list[MusicCue] | None = None,
        master_volume: float = 0.3,
    ) -> MusicMix:
        """Create a complete music mix for an episode."""
        return MusicMix(
            episode_id=episode_id,
            cues=cues or [],
            master_volume=master_volume,
        )

    @property
    def track_count(self) -> int:
        """Number of tracks in library."""
        return len(self._tracks)

    @property
    def all_tracks(self) -> list[MusicTrack]:
        """All tracks in library."""
        return list(self._tracks.values())

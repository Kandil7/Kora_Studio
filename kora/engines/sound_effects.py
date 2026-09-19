"""Sound effects engine — SFX library and placement.

Manages sound effects for episodes:
- SFX library management (add, search, categorize)
- SFX placement in timeline
- Football-specific sounds (crowd, whistle, goal, etc.)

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


class SFXCategory(StrEnum):
    """Sound effect categories."""

    CROWD = "crowd"
    WHISTLE = "whistle"
    GOAL = "goal"
    BALL = "ball"
    DRAMA = "drama"
    COMEDY = "comedy"
    NOTIFICATION = "notification"
    MUSIC_STING = "music_sting"
    AMBIENT = "ambient"
    FOOTSTEPS = "footsteps"
    DOOR = "door"
    PHONE = "phone"
    CAMERA = "camera"
    WEATHER = "weather"
    CROWD_CHEER = "crowd_cheer"
    CROWD_GROAN = "crowd_groan"
    CROWDCHANT = "crowd_chant"
    IMPACT = "impact"
    SWOOSH = "swoosh"
    DRUMROLL = "drumroll"
    HEARTBEAT = "heartbeat"
    ALARM = "alarm"
    LAUGH_TRACK = "laugh_track"


class SFXEntry(BaseModel):
    """A single sound effect in the library."""

    id: str
    title: str
    file_path: str
    duration_seconds: float = 0.0
    category: SFXCategory = SFXCategory.AMBIENT
    tags: list[str] = Field(default_factory=list)
    universal: str = "ALL"
    created_at: str = ""
    hash_sha256: str = ""


class SFXPlacement(BaseModel):
    """A sound effect placement in a timeline."""

    sfx_id: str
    start_seconds: float = 0.0
    volume: float = 0.5  # 0.0-1.0
    fade_in_seconds: float = 0.0
    fade_out_seconds: float = 0.0
    repeat_count: int = 1
    repeat_gap_seconds: float = 0.0


class SFXTimeline(BaseModel):
    """Complete SFX timeline for an episode."""

    episode_id: str
    placements: list[SFXPlacement] = Field(default_factory=list)
    master_volume: float = 0.5


class SFXLibrary:
    """Sound effects library manager.

    Data flow: add SFX → search by category → select → place in timeline
    """

    SUPPORTED_FORMATS = {".mp3", ".wav", ".ogg", ".flac", ".m4a"}

    def __init__(self, library_dir: str | Path) -> None:
        self.library_dir = Path(library_dir)
        self.library_dir.mkdir(parents=True, exist_ok=True)
        self._entries: dict[str, SFXEntry] = {}
        self._index_file = self.library_dir / "sfx_index.json"
        self._load_index()

    def _load_index(self) -> None:
        """Load SFX index from disk."""
        if self._index_file.exists():
            import json

            data = json.loads(self._index_file.read_text(encoding="utf-8"))
            for e in data.get("entries", []):
                entry = SFXEntry(**e)
                self._entries[entry.id] = entry
            logger.info("Loaded %d SFX from library index", len(self._entries))

    def _save_index(self) -> None:
        """Save SFX index to disk."""
        import json

        data = {"entries": [e.model_dump() for e in self._entries.values()]}
        self._index_file.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def add_sfx(
        self,
        file_path: str | Path,
        title: str,
        category: SFXCategory = SFXCategory.AMBIENT,
        tags: list[str] | None = None,
        universal: str = "ALL",
    ) -> SFXEntry:
        """Add a sound effect to the library."""
        src = Path(file_path)
        if not src.exists():
            raise FileNotFoundError(f"SFX file not found: {src}")
        if src.suffix.lower() not in self.SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported format: {src.suffix}")

        sfx_id = hashlib.sha256(src.name.encode()).hexdigest()[:12]
        dest = self.library_dir / f"{sfx_id}{src.suffix}"
        shutil.copy2(src, dest)

        entry = SFXEntry(
            id=sfx_id,
            title=title,
            file_path=str(dest),
            category=category,
            tags=tags or [],
            universal=universal,
            hash_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
        )
        self._entries[sfx_id] = entry
        self._save_index()
        logger.info("Added SFX: %s (%s)", title, sfx_id)
        return entry

    def search(
        self,
        category: SFXCategory | None = None,
        tags: list[str] | None = None,
        universal: str | None = None,
    ) -> list[SFXEntry]:
        """Search SFX by category, tags, or universe."""
        results = list(self._entries.values())
        if category:
            results = [e for e in results if e.category == category]
        if tags:
            results = [e for e in results if all(tag in e.tags for tag in tags)]
        if universal:
            results = [e for e in results if e.universal == universal or e.universal == "ALL"]
        return results

    def get_sfx(self, sfx_id: str) -> SFXEntry | None:
        """Get an SFX by ID."""
        return self._entries.get(sfx_id)

    def remove_sfx(self, sfx_id: str) -> bool:
        """Remove an SFX from the library."""
        if sfx_id not in self._entries:
            return False
        entry = self._entries.pop(sfx_id)
        dest = Path(entry.file_path)
        if dest.exists():
            dest.unlink()
        self._save_index()
        logger.info("Removed SFX: %s", sfx_id)
        return True

    def get_football_sfx(self) -> dict[str, SFXEntry | None]:
        """Get common football sound effects."""
        return {
            "whistle": self._find_first(SFXCategory.WHISTLE),
            "crowd_cheer": self._find_first(SFXCategory.CROWD_CHEER),
            "crowd_groan": self._find_first(SFXCategory.CROWD_GROAN),
            "goal_net": self._find_first(SFXCategory.GOAL),
            "ball_kick": self._find_first(SFXCategory.BALL),
        }

    def _find_first(self, category: SFXCategory) -> SFXEntry | None:
        """Find first SFX in a category."""
        results = self.search(category=category)
        return results[0] if results else None

    def place_sfx(
        self,
        sfx_id: str,
        start_seconds: float,
        volume: float = 0.5,
        repeat_count: int = 1,
        repeat_gap: float = 0.0,
    ) -> SFXPlacement:
        """Create an SFX placement for a timeline."""
        return SFXPlacement(
            sfx_id=sfx_id,
            start_seconds=start_seconds,
            volume=volume,
            repeat_count=repeat_count,
            repeat_gap_seconds=repeat_gap,
        )

    def create_timeline(
        self,
        episode_id: str,
        placements: list[SFXPlacement] | None = None,
        master_volume: float = 0.5,
    ) -> SFXTimeline:
        """Create a complete SFX timeline for an episode."""
        return SFXTimeline(
            episode_id=episode_id,
            placements=placements or [],
            master_volume=master_volume,
        )

    @property
    def sfx_count(self) -> int:
        """Number of SFX in library."""
        return len(self._entries)

    @property
    def all_sfx(self) -> list[SFXEntry]:
        """All SFX in library."""
        return list(self._entries.values())

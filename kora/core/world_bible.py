"""World Bible engine for Alam El Kora.

Loads and queries the ALAM_EL_KORA/ world bible structure:
clubs, characters, coaches, media, stadiums, tournaments,
universes, and content pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml  # noqa: I001

WORLD_BIBLE_DIR = Path(__file__).parent.parent.parent / "ALAM_EL_KORA"


@dataclass
class ClubData:
    """A club from the world bible."""

    id: str
    name_ar: str
    name_en: str
    short_name: str
    city: str
    country: str
    region: str
    founded: int
    identity: str = ""
    motto: str = ""
    colors: dict[str, str] = field(default_factory=dict)
    stadium: dict[str, Any] = field(default_factory=dict)
    rival: str = ""
    comedy_traits: list[str] = field(default_factory=list)
    universe: str = "prime"
    status: str = "active"
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class CharacterData:
    """A character from the world bible."""

    id: str
    name_ar: str
    name_en: str
    type: str
    role: str
    universe: list[str] = field(default_factory=list)
    personality: dict[str, Any] = field(default_factory=dict)
    catchphrases: dict[str, Any] = field(default_factory=dict)
    relationships: list[dict[str, Any]] = field(default_factory=list)
    quotes: list[str] = field(default_factory=list)
    comedy_scenes: list[str] = field(default_factory=list)
    status: str = "active"
    voice_reference: str | None = None  # Absolute path to 10-30s WAV for cloning
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class TournamentData:
    """A tournament from the world bible."""

    id: str
    name_ar: str
    name_en: str
    short_name: str
    type: str
    level: str
    format: str
    teams: int
    season: str
    comedy_elements: list[str] = field(default_factory=list)
    universe: str = "prime"
    status: str = "active"
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class CoachData:
    """A coach from the world bible."""

    id: str
    name_ar: str
    name_en: str
    short_name: str
    nationality: str
    current_club: str
    tactics: dict[str, Any] = field(default_factory=dict)
    personality: dict[str, Any] = field(default_factory=dict)
    quotes: list[str] = field(default_factory=list)
    universe: str = "prime"
    status: str = "active"
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class MediaData:
    """A media personality from the world bible."""

    id: str
    name_ar: str
    name_en: str
    short_name: str
    type: str
    channel: str
    show: str
    specialty: str
    personality: dict[str, Any] = field(default_factory=dict)
    catchphrases: dict[str, Any] = field(default_factory=dict)
    comedy_style: str = ""
    universe: str = "prime"
    status: str = "active"
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class StadiumData:
    """A stadium from the world bible."""

    id: str
    name_ar: str
    name_en: str
    city: str
    country: str
    capacity: int
    home_clubs: list[str] = field(default_factory=list)
    surface: str = ""
    atmosphere: dict[str, Any] = field(default_factory=dict)
    universe: str = "prime"
    status: str = "active"
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class UniverseData:
    """A universe definition."""

    code: str
    name_ar: str
    name_en: str
    purpose: str
    rules: list[str] = field(default_factory=list)
    content_types: list[str] = field(default_factory=list)


DEFAULT_VOICE_DIR = Path("projects/.kora/voices")


class VoiceBible:
    """Maps character IDs to voice reference WAVs for NAMAA cloning.

    Looks up WAV files in `voice_dir/<character_id>.wav` (and a few common
    extensions). Returns absolute paths so downstream TTS engines can pass
    them directly to chatterbox's `audio_prompt_path`.
    """

    VALID_EXTS = (".wav", ".mp3", ".ogg", ".flac")

    def __init__(self, voice_dir: Path | None = None) -> None:
        self.voice_dir = voice_dir or DEFAULT_VOICE_DIR

    def get_reference(self, character_id: str) -> str | None:
        """Return absolute path to a voice reference file for a character, or None."""
        if not self.voice_dir.exists():
            return None
        for ext in self.VALID_EXTS:
            candidate = self.voice_dir / f"{character_id}{ext}"
            if candidate.is_file():
                return str(candidate.resolve())
        return None

    def list_characters(self) -> list[str]:
        """Return all character IDs that have a voice reference on disk."""
        if not self.voice_dir.exists():
            return []
        ids: set[str] = set()
        for p in self.voice_dir.iterdir():
            if p.is_file() and p.suffix in self.VALID_EXTS:
                ids.add(p.stem)
        return sorted(ids)


class WorldBible:
    """Main world bible loader and query interface."""

    def __init__(
        self,
        base_dir: Path | None = None,
        voice_dir: Path | None = None,
    ) -> None:
        self.base_dir = base_dir or WORLD_BIBLE_DIR
        self.voice_dir = voice_dir or DEFAULT_VOICE_DIR
        self.voice_bible = VoiceBible(self.voice_dir)
        self.clubs: dict[str, ClubData] = {}
        self.characters: dict[str, CharacterData] = {}
        self.coaches: dict[str, CoachData] = {}
        self.media: dict[str, MediaData] = {}
        self.stadiums: dict[str, StadiumData] = {}
        self.tournaments: dict[str, TournamentData] = {}
        self.universes: dict[str, UniverseData] = {}
        self._loaded = False

    def load(self) -> None:
        """Load all world bible data."""
        if self._loaded:
            return
        self._load_clubs()
        self._load_characters()
        self._load_coaches()
        self._load_media()
        self._load_stadiums()
        self._load_tournaments()
        self._load_universes()
        self._loaded = True

    def _load_clubs(self) -> None:
        clubs_dir = self.base_dir / "CLUBS"
        if not clubs_dir.exists():
            return
        for f in clubs_dir.glob("*.yaml"):
            try:
                data = yaml.safe_load(f.read_text(encoding="utf-8"))
                if data and "club" in data:
                    c = data["club"]
                    self.clubs[c["id"]] = ClubData(
                        id=c["id"],
                        name_ar=c.get("name_ar", ""),
                        name_en=c.get("name_en", ""),
                        short_name=c.get("short_name", ""),
                        city=c.get("city", ""),
                        country=c.get("country", ""),
                        region=c.get("region", ""),
                        founded=c.get("founded", 0),
                        identity=c.get("identity", ""),
                        motto=c.get("motto", ""),
                        colors=c.get("colors", {}),
                        stadium=c.get("stadium", {}),
                        rival=c.get("rival", ""),
                        comedy_traits=c.get("comedy_traits", []),
                        universe=c.get("universe", "prime"),
                        status=c.get("status", "active"),
                        raw=data,
                    )
            except Exception:
                continue

    def _load_characters(self) -> None:
        chars_dir = self.base_dir / "CHARACTERS"
        if not chars_dir.exists():
            return
        for f in chars_dir.glob("*.yaml"):
            try:
                data = yaml.safe_load(f.read_text(encoding="utf-8"))
                if data and "character" in data:
                    c = data["character"]
                    self.characters[c["id"]] = CharacterData(
                        id=c["id"],
                        name_ar=c.get("name_ar", ""),
                        name_en=c.get("name_en", ""),
                        type=c.get("type", ""),
                        role=c.get("role", ""),
                        universe=c.get("universe", []),
                        personality=c.get("personality", {}),
                        catchphrases=c.get("catchphrases", {}),
                        relationships=c.get("relationships", []),
                        quotes=c.get("quotes", []),
                        comedy_scenes=c.get("comedy_scenes", []),
                        status=c.get("status", "active"),
                        voice_reference=self.voice_bible.get_reference(c["id"]),
                        raw=data,
                    )
            except Exception:
                continue

    def _load_coaches(self) -> None:
        coaches_dir = self.base_dir / "COACHES"
        if not coaches_dir.exists():
            return
        for f in coaches_dir.glob("*.yaml"):
            try:
                data = yaml.safe_load(f.read_text(encoding="utf-8"))
                if data and "coach" in data:
                    c = data["coach"]
                    self.coaches[c["id"]] = CoachData(
                        id=c["id"],
                        name_ar=c.get("name_ar", ""),
                        name_en=c.get("name_en", ""),
                        short_name=c.get("short_name", ""),
                        nationality=c.get("nationality", ""),
                        current_club=c.get("current_club", ""),
                        tactics=c.get("tactics", {}),
                        personality=c.get("personality", {}),
                        quotes=c.get("quotes", []),
                        universe=c.get("universe", "prime"),
                        status=c.get("status", "active"),
                        raw=data,
                    )
            except Exception:
                continue

    def _load_media(self) -> None:
        media_dir = self.base_dir / "MEDIA"
        if not media_dir.exists():
            return
        for f in media_dir.glob("*.yaml"):
            try:
                data = yaml.safe_load(f.read_text(encoding="utf-8"))
                if data and "media_personality" in data:
                    m = data["media_personality"]
                    self.media[m["id"]] = MediaData(
                        id=m["id"],
                        name_ar=m.get("name_ar", ""),
                        name_en=m.get("name_en", ""),
                        short_name=m.get("short_name", ""),
                        type=m.get("type", ""),
                        channel=m.get("channel", ""),
                        show=m.get("show", ""),
                        specialty=m.get("specialty", ""),
                        personality=m.get("personality", {}),
                        catchphrases=m.get("catchphrases", {}),
                        comedy_style=m.get("comedy_style", ""),
                        universe=m.get("universe", "prime"),
                        status=m.get("status", "active"),
                        raw=data,
                    )
            except Exception:
                continue

    def _load_stadiums(self) -> None:
        stadiums_dir = self.base_dir / "STADIUMS"
        if not stadiums_dir.exists():
            return
        for f in stadiums_dir.glob("*.yaml"):
            try:
                data = yaml.safe_load(f.read_text(encoding="utf-8"))
                if data and "stadium" in data:
                    s = data["stadium"]
                    self.stadiums[s["id"]] = StadiumData(
                        id=s["id"],
                        name_ar=s.get("name_ar", ""),
                        name_en=s.get("name_en", ""),
                        city=s.get("city", ""),
                        country=s.get("country", ""),
                        capacity=s.get("capacity", 0),
                        home_clubs=s.get("home_clubs", []),
                        surface=s.get("surface", ""),
                        atmosphere=s.get("atmosphere", {}),
                        universe=s.get("universe", "prime"),
                        status=s.get("status", "active"),
                        raw=data,
                    )
            except Exception:
                continue

    def _load_tournaments(self) -> None:
        tours_dir = self.base_dir / "TOURNAMENTS"
        if not tours_dir.exists():
            return
        for f in tours_dir.glob("*.yaml"):
            try:
                data = yaml.safe_load(f.read_text(encoding="utf-8"))
                if data and "tournament" in data:
                    t = data["tournament"]
                    self.tournaments[t["id"]] = TournamentData(
                        id=t["id"],
                        name_ar=t.get("name_ar", ""),
                        name_en=t.get("name_en", ""),
                        short_name=t.get("short_name", ""),
                        type=t.get("type", ""),
                        level=t.get("level", ""),
                        format=t.get("format", ""),
                        teams=t.get("teams", 0),
                        season=t.get("season", ""),
                        comedy_elements=t.get("comedy_elements", []),
                        universe=t.get("universe", "prime"),
                        status=t.get("status", "active"),
                        raw=data,
                    )
            except Exception:
                continue

    def _load_universes(self) -> None:
        universes_dir = self.base_dir / "UNIVERSES"
        if not universes_dir.exists():
            return
        universe_defs = {
            "prime": ("الكون الأساسي", "Prime", "Foundation reality"),
            "what_if": ("كون ماذا لو؟", "What If", "Speculative scenarios"),
            "chaos": ("كون الفوضى", "Chaos", "Pure comedy"),
            "legends": ("كون الأساطير", "Legends", "Mythic versions"),
            "mockumentary": ("وثائقيات خيالية", "Mockumentary", "Fake documentaries"),
            "trendverse": ("كون التريندات", "Trendverse", "Real-time reactions"),
        }
        for code, (name_ar, name_en, purpose) in universe_defs.items():
            self.universes[code] = UniverseData(
                code=code,
                name_ar=name_ar,
                name_en=name_en,
                purpose=purpose,
            )

    # ── Query Methods ──────────────────────────────────────────────────────

    def get_clubs_by_region(self, region: str) -> list[ClubData]:
        """Get clubs filtered by region."""
        self.load()
        return [c for c in self.clubs.values() if c.region == region]

    def get_clubs_by_country(self, country: str) -> list[ClubData]:
        """Get clubs filtered by country."""
        self.load()
        return [c for c in self.clubs.values() if c.country == country]

    def get_characters_by_role(self, role: str) -> list[CharacterData]:
        """Get characters filtered by role."""
        self.load()
        return [c for c in self.characters.values() if c.role == role]

    def get_characters_by_type(self, char_type: str) -> list[CharacterData]:
        """Get characters filtered by type."""
        self.load()
        return [c for c in self.characters.values() if c.type == char_type]

    def get_characters_with_voice(self) -> list[CharacterData]:
        """Get characters that have a voice reference available."""
        self.load()
        return [c for c in self.characters.values() if c.voice_reference]

    def resolve_voice_for(self, character_id: str) -> str | None:
        """Return absolute path to voice reference for a character, or None."""
        self.load()
        char = self.characters.get(character_id)
        if char and char.voice_reference:
            return char.voice_reference
        return self.voice_bible.get_reference(character_id)

    def get_tournaments_by_type(self, t_type: str) -> list[TournamentData]:
        """Get tournaments filtered by type."""
        self.load()
        return [t for t in self.tournaments.values() if t.type == t_type]

    def get_coaches_by_club(self, club_id: str) -> list[CoachData]:
        """Get coaches for a specific club."""
        self.load()
        return [c for c in self.coaches.values() if c.current_club == club_id]

    def get_media_by_type(self, media_type: str) -> list[MediaData]:
        """Get media personalities filtered by type."""
        self.load()
        return [m for m in self.media.values() if m.type == media_type]

    def get_stadiums_by_country(self, country: str) -> list[StadiumData]:
        """Get stadiums filtered by country."""
        self.load()
        return [s for s in self.stadiums.values() if s.country == country]

    def get_rivalry(self, club_id: str) -> tuple[ClubData | None, ClubData | None]:
        """Get a club and its rival."""
        self.load()
        club = self.clubs.get(club_id)
        if not club or not club.rival:
            return club, None
        rival = self.clubs.get(club.rival)
        return club, rival

    def search_clubs(self, query: str) -> list[ClubData]:
        """Search clubs by name (Arabic or English)."""
        self.load()
        q = query.lower()
        return [
            c
            for c in self.clubs.values()
            if q in c.name_ar or q in c.name_en.lower() or q in c.short_name
        ]

    def search_characters(self, query: str) -> list[CharacterData]:
        """Search characters by name."""
        self.load()
        q = query.lower()
        return [c for c in self.characters.values() if q in c.name_ar or q in c.name_en.lower()]

    def get_world_map(self) -> dict[str, list[dict[str, str]]]:
        """Get a summary of clubs grouped by country."""
        self.load()
        result: dict[str, list[dict[str, str]]] = {}
        for club in self.clubs.values():
            if club.country not in result:
                result[club.country] = []
            result[club.country].append(
                {
                    "id": club.id,
                    "name_ar": club.name_ar,
                    "name_en": club.name_en,
                    "city": club.city,
                }
            )
        return result

    def get_content_pipeline(self) -> dict[str, str]:
        """Get the content engine pipeline steps."""
        return {
            "step_1": "EVENT — What happened?",
            "step_2": "IDEA — What story can we tell?",
            "step_3": "UNIVERSE — Where does this fit?",
            "step_4": "CHARACTERS — Who is involved?",
            "step_5": "CONFLICT — What's the tension?",
            "step_6": "JOKE — What's the comedy beat?",
            "step_7": "FORMAT — Which format fits?",
            "step_8": "CONTENT — Produce the content",
        }

    def summary(self) -> dict[str, Any]:
        """Get a summary of the world bible."""
        self.load()
        return {
            "clubs": len(self.clubs),
            "characters": len(self.characters),
            "characters_with_voice": len(self.get_characters_with_voice()),
            "coaches": len(self.coaches),
            "media": len(self.media),
            "stadiums": len(self.stadiums),
            "tournaments": len(self.tournaments),
            "universes": len(self.universes),
            "regions": list({c.region for c in self.clubs.values()}),
            "countries": list({c.country for c in self.clubs.values()}),
            "character_roles": list({c.role for c in self.characters.values()}),
            "tournament_types": list({t.type for t in self.tournaments.values()}),
        }


def load_world_bible(
    base_dir: Path | None = None,
    voice_dir: Path | None = None,
) -> WorldBible:
    """Load and return the world bible."""
    bible = WorldBible(base_dir, voice_dir=voice_dir)
    bible.load()
    return bible

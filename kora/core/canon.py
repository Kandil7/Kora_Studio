"""Canon tracker — enforces story continuity for ALAM EL KORA.

Tracks chronology, character state, events, and detects conflicts.
Every episode that changes the PRIME universe must update the Canon Tracker.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class CanonEntryType(StrEnum):
    """Types of canon events."""

    TRANSFER = "transfer"
    INJURY = "injury"
    TROPHY = "trophy"
    MATCH_RESULT = "match_result"
    RELATIONSHIP = "relationship"
    CHARACTER_DEVELOPMENT = "character_development"
    CLUB_EVENT = "club_event"
    SEASON_ARC = "season_arc"
    OTHER = "other"


class CanonVerdict(StrEnum):
    """Canon check result."""

    APPROVE = "APPROVE"
    APPROVE_WITH_CHANGES = "APPROVE_WITH_CHANGES"
    REJECT = "REJECT"


class ConflictType(StrEnum):
    """Types of canon conflicts."""

    CHRONOLOGY = "chronology"
    IMPOSSIBLE_KNOWLEDGE = "impossible_knowledge"
    DUPLICATED_EVENT = "duplicated_event"
    MOTIVATION_CONFLICT = "motivation_conflict"
    CLUB_HISTORY_CONFLICT = "club_history_conflict"
    REAL_WORLD_CONFUSION = "real_world_confusion"
    PRODUCTION_COMPLEXITY = "production_complexity"


class CanonEntry(BaseModel):
    """A single canon record in the storyworld."""

    id: str
    episode_id: str
    entry_type: CanonEntryType
    title: str
    description: str
    characters_involved: list[str] = Field(default_factory=list)
    clubs_involved: list[str] = Field(default_factory=list)
    tournament: str = ""
    season: str = "season_1"
    timeline_position: float = 0.0  # relative chronological order
    universe: str = "prime"
    affects_canon: bool = True  # False for TRENDVERSE-only events
    dependencies: list[str] = Field(default_factory=list)  # prerequisite canon entry IDs
    consequences: list[str] = Field(default_factory=list)  # what this event causes
    character_states: dict[str, dict[str, Any]] = Field(default_factory=dict)
    # e.g. {"hamza": {"club": "nile_fc", "status": "injured"}}
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    status: str = "active"  # active, retconned, superseded


class CanonConflict(BaseModel):
    """A detected conflict between a proposed event and existing canon."""

    conflict_type: ConflictType
    check_name: str
    passed: bool
    explanation: str
    fix_suggestion: str = ""


class CanonCheckResult(BaseModel):
    """Result of a canon check against existing entries."""

    verdict: CanonVerdict
    conflicts: list[CanonConflict] = Field(default_factory=list)
    proposed_entry: CanonEntry | None = None
    canon_entry_yaml: str = ""  # YAML representation if approved

    @property
    def has_conflicts(self) -> bool:
        return any(not c.passed for c in self.conflicts)

    @property
    def blocking_conflicts(self) -> list[CanonConflict]:
        return [c for c in self.conflicts if not c.passed]


class CharacterState(BaseModel):
    """Current state of a character at a point in the story."""

    character_id: str
    club: str = ""
    status: str = "active"  # active, injured, suspended, transferred, retired
    position: str = ""
    mood: str = ""
    relationships: dict[str, str] = Field(default_factory=dict)
    last_updated_entry: str = ""  # which canon entry last modified this


class CanonTracker:
    """Tracks all canon events and character states for the PRIME universe.

    Loads from YAML files under ALAM_EL_KORA/CANON/ or a specified directory.
    Provides conflict detection, chronology validation, and state queries.
    """

    def __init__(self, canon_dir: Path | None = None) -> None:
        self._canon_dir = canon_dir or Path("ALAM_EL_KORA/CANON")
        self._entries: dict[str, CanonEntry] = {}
        self._character_states: dict[str, CharacterState] = {}
        self._timeline_counter: float = 0.0
        self._load_canon()

    def _load_canon(self) -> None:
        """Load all canon entries from YAML files."""
        if not self._canon_dir.exists():
            self._canon_dir.mkdir(parents=True, exist_ok=True)
            return

        for f in sorted(self._canon_dir.glob("*.yaml")):
            try:
                data = yaml.safe_load(f.read_text(encoding="utf-8"))
                if data and "entries" in data:
                    for entry_data in data["entries"]:
                        entry = CanonEntry(**entry_data)
                        self._entries[entry.id] = entry
                        self._apply_entry_to_states(entry)
                        self._timeline_counter = max(
                            self._timeline_counter, entry.timeline_position
                        )
            except Exception:
                continue

        self._timeline_counter += 1.0

    def _apply_entry_to_states(self, entry: CanonEntry) -> None:
        """Apply a canon entry to character states."""
        if not entry.character_states:
            return
        for char_id, state_update in entry.character_states.items():
            if char_id not in self._character_states:
                self._character_states[char_id] = CharacterState(character_id=char_id)
            state = self._character_states[char_id]
            for key, value in state_update.items():
                setattr(state, key, value)
            state.last_updated_entry = entry.id

    # ── Query Methods ───────────────────────────────────────────────────

    def get_entry(self, entry_id: str) -> CanonEntry | None:
        return self._entries.get(entry_id)

    def list_entries(
        self,
        entry_type: CanonEntryType | None = None,
        character_id: str | None = None,
        club_id: str | None = None,
        season: str | None = None,
    ) -> list[CanonEntry]:
        """List canon entries with optional filters."""
        results = list(self._entries.values())
        if entry_type:
            results = [e for e in results if e.entry_type == entry_type]
        if character_id:
            results = [e for e in results if character_id in e.characters_involved]
        if club_id:
            results = [e for e in results if club_id in e.clubs_involved]
        if season:
            results = [e for e in results if e.season == season]
        return sorted(results, key=lambda e: e.timeline_position)

    def get_character_state(self, character_id: str) -> CharacterState | None:
        return self._character_states.get(character_id)

    def get_all_character_states(self) -> dict[str, CharacterState]:
        return dict(self._character_states)

    def get_events_at_position(self, position: float) -> list[CanonEntry]:
        """Get all events at a specific timeline position."""
        return [e for e in self._entries.values() if abs(e.timeline_position - position) < 0.01]

    def get_consequences(self, entry_id: str) -> list[CanonEntry]:
        """Get all entries that are consequences of a given entry."""
        entry = self._entries.get(entry_id)
        if not entry:
            return []
        return [e for e in self._entries.values() if entry_id in e.dependencies]

    # ── Conflict Detection ──────────────────────────────────────────────

    def check_proposed_event(
        self,
        entry_type: CanonEntryType,
        title: str,
        description: str,
        characters_involved: list[str] | None = None,
        clubs_involved: list[str] | None = None,
        season: str = "season_1",
    ) -> CanonCheckResult:
        """Check a proposed event against existing canon for conflicts."""
        chars = characters_involved or []
        clubs = clubs_involved or []
        conflicts: list[CanonConflict] = []

        # 1. Chronology conflict
        chronology_conflict = self._check_chronology(entry_type, chars, clubs, season)
        if chronology_conflict:
            conflicts.append(chronology_conflict)

        # 2. Impossible character knowledge
        knowledge_conflict = self._check_impossible_knowledge(chars, description)
        if knowledge_conflict:
            conflicts.append(knowledge_conflict)

        # 3. Duplicated event
        dup_conflict = self._check_duplicated_event(entry_type, title, chars, clubs)
        if dup_conflict:
            conflicts.append(dup_conflict)

        # 4. Motivation conflict
        motivation_conflict = self._check_motivation_conflict(chars, entry_type, description)
        if motivation_conflict:
            conflicts.append(motivation_conflict)

        # 5. Club history conflict
        club_conflict = self._check_club_history(clubs, entry_type, description)
        if club_conflict:
            conflicts.append(club_conflict)

        # 6. Production complexity
        prod_conflict = self._check_production_complexity(entry_type, chars, clubs)
        if prod_conflict:
            conflicts.append(prod_conflict)

        # Determine verdict
        blocking = [c for c in conflicts if not c.passed]
        # IP/legal conflicts always reject
        has_ip_conflict = any(
            c.conflict_type == ConflictType.REAL_WORLD_CONFUSION for c in blocking
        )
        if not blocking:
            verdict = CanonVerdict.APPROVE
        elif has_ip_conflict:
            verdict = CanonVerdict.REJECT
        elif len(blocking) <= 2 and all(
            c.conflict_type != ConflictType.CHRONOLOGY for c in blocking
        ):
            verdict = CanonVerdict.APPROVE_WITH_CHANGES
        else:
            verdict = CanonVerdict.REJECT

        # Build YAML entry if approved
        yaml_entry = ""
        if verdict != CanonVerdict.REJECT:
            yaml_entry = self._build_yaml_entry(
                entry_type, title, description, chars, clubs, season
            )

        return CanonCheckResult(
            verdict=verdict,
            conflicts=conflicts,
            proposed_entry=None,
            canon_entry_yaml=yaml_entry,
        )

    def _check_chronology(
        self,
        entry_type: CanonEntryType,
        chars: list[str],
        clubs: list[str],
        season: str,
    ) -> CanonConflict | None:
        """Check if event conflicts with chronology."""
        existing = self.list_entries(entry_type=entry_type, season=season)

        if entry_type == CanonEntryType.TRANSFER and chars:
            for char_id in chars:
                # Check if character already transferred this season
                transfers = [e for e in existing if char_id in e.characters_involved]
                if transfers:
                    return CanonConflict(
                        conflict_type=ConflictType.CHRONOLOGY,
                        check_name="chronology_transfer",
                        passed=False,
                        explanation=(
                            f"Character '{char_id}' already has {len(transfers)} "
                            f"transfer event(s) this season"
                        ),
                        fix_suggestion="Retcon previous transfer or make this a loan",
                    )

        if entry_type == CanonEntryType.INJURY and chars:
            for char_id in chars:
                injuries = [
                    e
                    for e in existing
                    if char_id in e.characters_involved and e.entry_type == CanonEntryType.INJURY
                ]
                if injuries:
                    # Check if previous injury has resolved
                    latest = max(injuries, key=lambda e: e.timeline_position)
                    if latest.character_states.get(char_id, {}).get("status") == "injured":
                        return CanonConflict(
                            conflict_type=ConflictType.CHRONOLOGY,
                            check_name="chronology_injury",
                            passed=False,
                            explanation=(
                                f"Character '{char_id}' is already injured "
                                f"(from entry: {latest.title})"
                            ),
                            fix_suggestion="Resolve previous injury first",
                        )

        return None

    def _check_impossible_knowledge(
        self, chars: list[str], description: str
    ) -> CanonConflict | None:
        """Check if characters could know what's described."""
        # Simple heuristic: if description mentions future events
        future_words = ["will", "going to", "next season", "future"]
        desc_lower = description.lower()
        for word in future_words:
            if word in desc_lower:
                return CanonConflict(
                    conflict_type=ConflictType.IMPOSSIBLE_KNOWLEDGE,
                    check_name="impossible_knowledge",
                    passed=False,
                    explanation=(
                        f"Description contains forward-looking language ('{word}') "
                        f"that characters may not know"
                    ),
                    fix_suggestion="Frame as speculation or rumors, not confirmed knowledge",
                )
        return None

    def _check_duplicated_event(
        self,
        entry_type: CanonEntryType,
        title: str,
        chars: list[str],
        clubs: list[str],
    ) -> CanonConflict | None:
        """Check if event already exists."""
        title_lower = title.lower()
        for entry in self._entries.values():
            if entry.entry_type != entry_type:
                continue
            if entry.title.lower() == title_lower:
                return CanonConflict(
                    conflict_type=ConflictType.DUPLICATED_EVENT,
                    check_name="duplicated_event",
                    passed=False,
                    explanation=(
                        f"Event '{title}' already exists "
                        f"(entry: {entry.id}, episode: {entry.episode_id})"
                    ),
                    fix_suggestion="Use a different title or update the existing entry",
                )
        return None

    def _check_motivation_conflict(
        self, chars: list[str], entry_type: CanonEntryType, description: str
    ) -> CanonConflict | None:
        """Check if event conflicts with character motivations."""
        # Hamza wants to go to Europe — check if transfer to local club makes sense
        if "hamza" in [c.lower() for c in chars]:
            local_clubs = ["nile_fc", "citadel_fc"]
            desc_lower = description.lower()
            for club in local_clubs:
                if club.replace("_", " ") in desc_lower:
                    if entry_type == CanonEntryType.TRANSFER:
                        return CanonConflict(
                            conflict_type=ConflictType.MOTIVATION_CONFLICT,
                            check_name="motivation_conflict",
                            passed=False,
                            explanation=(
                                "Hamza's core motivation is to reach Europe. "
                                f"A transfer to {club} conflicts with this unless "
                                f"it's a stepping-stone narrative"
                            ),
                            fix_suggestion=(
                                "Frame as a loan or strategic move toward European transfer"
                            ),
                        )
        return None

    def _check_club_history(
        self, clubs: list[str], entry_type: CanonEntryType, description: str
    ) -> CanonConflict | None:
        """Check if event conflicts with established club history."""
        # Check for real-world club references
        real_clubs = [
            "real madrid",
            "barcelona",
            "manchester",
            "liverpool",
            "chelsea",
            "arsenal",
            "bayern",
            "psg",
            "juventus",
            "ac milan",
            "inter milan",
            "ajax",
            "dortmund",
            "al ahly",
            "zamalek",
            "almasry",
            "gazl el mahalla",
        ]
        desc_lower = description.lower()
        for real in real_clubs:
            if real in desc_lower:
                return CanonConflict(
                    conflict_type=ConflictType.REAL_WORLD_CONFUSION,
                    check_name="real_world_confusion",
                    passed=False,
                    explanation=(
                        f"Description references real club '{real}'. "
                        f"PRIME universe must use only original fictional clubs"
                    ),
                    fix_suggestion="Replace with an original fictional club",
                )
        # Check clubs list directly
        for club in clubs:
            club_lower = club.lower().replace("_", " ")
            for real in real_clubs:
                if real in club_lower or club_lower in real:
                    return CanonConflict(
                        conflict_type=ConflictType.REAL_WORLD_CONFUSION,
                        check_name="real_world_confusion",
                        passed=False,
                        explanation=(
                            f"Club '{club}' references real club '{real}'. "
                            f"PRIME universe must use only original fictional clubs"
                        ),
                        fix_suggestion="Replace with an original fictional club",
                    )
        return None

    def _check_production_complexity(
        self, entry_type: CanonEntryType, chars: list[str], clubs: list[str]
    ) -> CanonConflict | None:
        """Check if event is producible in motion-comic format."""
        if entry_type == CanonEntryType.MATCH_RESULT and len(clubs) > 2:
            return CanonConflict(
                conflict_type=ConflictType.PRODUCTION_COMPLEXITY,
                check_name="production_complexity",
                passed=False,
                explanation=(
                    f"Match with {len(clubs)} clubs exceeds motion-comic production capacity. "
                    f"Maximum 2 clubs per match scene"
                ),
                fix_suggestion="Split into separate match events or reduce clubs",
            )
        if len(chars) > 6:
            return CanonConflict(
                conflict_type=ConflictType.PRODUCTION_COMPLEXITY,
                check_name="production_complexity",
                passed=False,
                explanation=(
                    f"Event involves {len(chars)} characters. "
                    f"Motion-comic production works best with 2-4 characters per scene"
                ),
                fix_suggestion="Split into multiple scenes or reduce character count",
            )
        return None

    # ── Entry Management ────────────────────────────────────────────────

    def add_entry(
        self,
        entry_id: str,
        episode_id: str,
        entry_type: CanonEntryType,
        title: str,
        description: str,
        characters_involved: list[str] | None = None,
        clubs_involved: list[str] | None = None,
        tournament: str = "",
        season: str = "season_1",
        affects_canon: bool = True,
        dependencies: list[str] | None = None,
        consequences: list[str] | None = None,
        character_states: dict[str, dict[str, Any]] | None = None,
    ) -> CanonEntry:
        """Add a new canon entry after passing conflict checks."""
        chars = characters_involved or []
        clubs = clubs_involved or []
        deps = dependencies or []
        cons = consequences or []
        states = character_states or {}

        self._timeline_counter += 1.0
        entry = CanonEntry(
            id=entry_id,
            episode_id=episode_id,
            entry_type=entry_type,
            title=title,
            description=description,
            characters_involved=chars,
            clubs_involved=clubs,
            tournament=tournament,
            season=season,
            timeline_position=self._timeline_counter,
            universe="prime",
            affects_canon=affects_canon,
            dependencies=deps,
            consequences=cons,
            character_states=states,
        )

        self._entries[entry.id] = entry
        self._apply_entry_to_states(entry)
        return entry

    def retcon_entry(self, entry_id: str, reason: str) -> bool:
        """Mark an entry as retconned."""
        entry = self._entries.get(entry_id)
        if not entry:
            return False
        entry.status = "retconned"
        return True

    def supersed_entry(self, old_id: str, new_entry: CanonEntry) -> bool:
        """Replace an entry with a new version."""
        old = self._entries.get(old_id)
        if not old:
            return False
        old.status = "superseded"
        new_entry.dependencies.append(old_id)
        self._entries[new_entry.id] = new_entry
        self._apply_entry_to_states(new_entry)
        return True

    # ── YAML Builder ────────────────────────────────────────────────────

    def _build_yaml_entry(
        self,
        entry_type: CanonEntryType,
        title: str,
        description: str,
        chars: list[str],
        clubs: list[str],
        season: str,
    ) -> str:
        """Build a YAML entry string for a proposed canon event."""
        data = {
            "entry": {
                "entry_type": entry_type.value,
                "title": title,
                "description": description,
                "characters_involved": chars,
                "clubs_involved": clubs,
                "season": season,
                "universe": "prime",
                "affects_canon": True,
            }
        }
        return yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False)

    # ── Export ──────────────────────────────────────────────────────────

    def export_yaml(self) -> str:
        """Export all active canon entries as YAML."""
        active = [e for e in self._entries.values() if e.status == "active"]
        active.sort(key=lambda e: e.timeline_position)

        data = {
            "canon": {
                "universe": "prime",
                "season": "season_1",
                "total_entries": len(active),
                "entries": [e.model_dump() for e in active],
            }
        }
        return yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False)

    def export_character_states_yaml(self) -> str:
        """Export current character states as YAML."""
        data = {
            "character_states": {
                cid: state.model_dump() for cid, state in self._character_states.items()
            }
        }
        return yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False)

    def save(self) -> None:
        """Save canon to disk."""
        self._canon_dir.mkdir(parents=True, exist_ok=True)
        output = self._canon_dir / "canon_tracker.yaml"
        output.write_text(self.export_yaml(), encoding="utf-8")

        states_output = self._canon_dir / "character_states.yaml"
        states_output.write_text(self.export_character_states_yaml(), encoding="utf-8")

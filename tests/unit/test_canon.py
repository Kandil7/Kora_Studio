"""Tests for canon tracker - story continuity enforcement."""

from __future__ import annotations

from pathlib import Path

import pytest

from kora.core.canon import (
    CanonCheckResult,
    CanonConflict,
    CanonEntry,
    CanonEntryType,
    CanonTracker,
    CanonVerdict,
    CharacterState,
    ConflictType,
)


@pytest.fixture
def tmp_canon_dir(tmp_path: Path) -> Path:
    d = tmp_path / "CANON"
    d.mkdir()
    return d


@pytest.fixture
def tracker(tmp_canon_dir: Path) -> CanonTracker:
    return CanonTracker(canon_dir=tmp_canon_dir)


class TestCanonEntry:
    def test_create_entry(self):
        entry = CanonEntry(
            id="canon_001",
            episode_id="ep001",
            entry_type=CanonEntryType.TRANSFER,
            title="Hamza Joins Nile FC",
            description="Hamza signs with Nile FC from street pitch",
            characters_involved=["hamza"],
            clubs_involved=["nile_fc"],
        )
        assert entry.id == "canon_001"
        assert entry.entry_type == CanonEntryType.TRANSFER
        assert entry.universe == "prime"
        assert entry.affects_canon is True
        assert entry.status == "active"

    def test_entry_types(self):
        assert CanonEntryType.TRANSFER.value == "transfer"
        assert CanonEntryType.INJURY.value == "injury"
        assert CanonEntryType.TROPHY.value == "trophy"
        assert CanonEntryType.MATCH_RESULT.value == "match_result"
        assert CanonEntryType.RELATIONSHIP.value == "relationship"
        assert CanonEntryType.CHARACTER_DEVELOPMENT.value == "character_development"
        assert CanonEntryType.CLUB_EVENT.value == "club_event"
        assert CanonEntryType.SEASON_ARC.value == "season_arc"

    def test_entry_with_states(self):
        entry = CanonEntry(
            id="canon_002",
            episode_id="ep002",
            entry_type=CanonEntryType.INJURY,
            title="Hamza Knee Injury",
            description="Hamza injures his knee in training",
            characters_involved=["hamza"],
            character_states={"hamza": {"status": "injured", "club": "nile_fc"}},
        )
        assert entry.character_states["hamza"]["status"] == "injured"


class TestCanonTracker:
    def test_empty_tracker(self, tracker: CanonTracker):
        assert len(tracker.list_entries()) == 0
        assert tracker.get_character_state("hamza") is None

    def test_add_entry(self, tracker: CanonTracker):
        entry = tracker.add_entry(
            entry_id="canon_001",
            episode_id="ep001",
            entry_type=CanonEntryType.CHARACTER_DEVELOPMENT,
            title="Hamza Dreams of Europe",
            description="Hamza watches Champions League",
            characters_involved=["hamza"],
        )
        assert entry.id == "canon_001"
        assert len(tracker.list_entries()) == 1
        assert entry.timeline_position > 0

    def test_add_entry_updates_character_state(self, tracker: CanonTracker):
        tracker.add_entry(
            entry_id="canon_001",
            episode_id="ep001",
            entry_type=CanonEntryType.TRANSFER,
            title="Hamza Signs with Nile FC",
            description="Hamza signs a professional contract",
            characters_involved=["hamza"],
            character_states={"hamza": {"club": "nile_fc", "status": "active"}},
        )
        state = tracker.get_character_state("hamza")
        assert state is not None
        assert state.club == "nile_fc"
        assert state.status == "active"

    def test_list_entries_by_type(self, tracker: CanonTracker):
        tracker.add_entry(
            entry_id="c1",
            episode_id="ep001",
            entry_type=CanonEntryType.TRANSFER,
            title="Transfer 1",
            description="First transfer",
        )
        tracker.add_entry(
            entry_id="c2",
            episode_id="ep001",
            entry_type=CanonEntryType.INJURY,
            title="Injury 1",
            description="First injury",
        )
        transfers = tracker.list_entries(entry_type=CanonEntryType.TRANSFER)
        assert len(transfers) == 1
        assert transfers[0].entry_type == CanonEntryType.TRANSFER

    def test_list_entries_by_character(self, tracker: CanonTracker):
        tracker.add_entry(
            entry_id="c1",
            episode_id="ep001",
            entry_type=CanonEntryType.TRANSFER,
            title="Hamza Transfer",
            description="Hamza moves",
            characters_involved=["hamza"],
        )
        tracker.add_entry(
            entry_id="c2",
            episode_id="ep001",
            entry_type=CanonEntryType.INJURY,
            title="Ragab Injury",
            description="Ragab gets hurt",
            characters_involved=["ragab"],
        )
        hamza_events = tracker.list_entries(character_id="hamza")
        assert len(hamza_events) == 1
        assert "hamza" in hamza_events[0].characters_involved

    def test_retcon_entry(self, tracker: CanonTracker):
        tracker.add_entry(
            entry_id="c1",
            episode_id="ep001",
            entry_type=CanonEntryType.TRANSFER,
            title="Bad Transfer",
            description="This should be retconned",
        )
        assert tracker.retcon_entry("c1", "Story revision") is True
        entry = tracker.get_entry("c1")
        assert entry is not None
        assert entry.status == "retconned"

    def test_retcon_nonexistent(self, tracker: CanonTracker):
        assert tracker.retcon_entry("nonexistent", "reason") is False

    def test_timeline_ordering(self, tracker: CanonTracker):
        tracker.add_entry(
            entry_id="c1",
            episode_id="ep001",
            entry_type=CanonEntryType.CHARACTER_DEVELOPMENT,
            title="First",
            description="First event",
        )
        tracker.add_entry(
            entry_id="c2",
            episode_id="ep002",
            entry_type=CanonEntryType.CHARACTER_DEVELOPMENT,
            title="Second",
            description="Second event",
        )
        entries = tracker.list_entries()
        assert entries[0].timeline_position < entries[1].timeline_position


class TestConflictDetection:
    def test_no_conflicts(self, tracker: CanonTracker):
        result = tracker.check_proposed_event(
            entry_type=CanonEntryType.CHARACTER_DEVELOPMENT,
            title="Hamza Training",
            description="Hamza trains hard",
            characters_involved=["hamza"],
        )
        assert result.verdict == CanonVerdict.APPROVE
        assert not result.has_conflicts

    def test_duplicate_event(self, tracker: CanonTracker):
        tracker.add_entry(
            entry_id="c1",
            episode_id="ep001",
            entry_type=CanonEntryType.TRANSFER,
            title="Hamza Joins Nile FC",
            description="First transfer",
            characters_involved=["hamza"],
        )
        result = tracker.check_proposed_event(
            entry_type=CanonEntryType.TRANSFER,
            title="Hamza Joins Nile FC",
            description="Same transfer again",
            characters_involved=["hamza"],
        )
        assert result.verdict == CanonVerdict.REJECT
        assert any(c.conflict_type == ConflictType.DUPLICATED_EVENT for c in result.conflicts)

    def test_real_world_club_reference(self, tracker: CanonTracker):
        result = tracker.check_proposed_event(
            entry_type=CanonEntryType.TRANSFER,
            title="Big Transfer",
            description="Hamza signs with Real Madrid for 100 million euros",
            characters_involved=["hamza"],
            clubs_involved=["real_madrid"],
        )
        assert result.verdict == CanonVerdict.REJECT
        assert any(c.conflict_type == ConflictType.REAL_WORLD_CONFUSION for c in result.conflicts)

    def test_impossible_knowledge(self, tracker: CanonTracker):
        result = tracker.check_proposed_event(
            entry_type=CanonEntryType.SEASON_ARC,
            title="Future Vision",
            description="Hamza will become the best player in the world next season",
            characters_involved=["hamza"],
        )
        assert any(c.conflict_type == ConflictType.IMPOSSIBLE_KNOWLEDGE for c in result.conflicts)

    def test_production_complexity_too_many_chars(self, tracker: CanonTracker):
        result = tracker.check_proposed_event(
            entry_type=CanonEntryType.MATCH_RESULT,
            title="Big Match",
            description="Seven characters play a match",
            characters_involved=["a", "b", "c", "d", "e", "f", "g"],
        )
        assert any(c.conflict_type == ConflictType.PRODUCTION_COMPLEXITY for c in result.conflicts)

    def test_motivation_conflict_hamza(self, tracker: CanonTracker):
        result = tracker.check_proposed_event(
            entry_type=CanonEntryType.TRANSFER,
            title="Hamza to Local Club",
            description="Hamza transfers to Nile FC permanently",
            characters_involved=["hamza"],
        )
        assert any(c.conflict_type == ConflictType.MOTIVATION_CONFLICT for c in result.conflicts)

    def test_approve_with_changes(self, tracker: CanonTracker):
        result = tracker.check_proposed_event(
            entry_type=CanonEntryType.TRANSFER,
            title="Hamza Loan to Nile",
            description="Hamza goes on loan to Nile FC as a stepping stone to Europe",
            characters_involved=["hamza"],
        )
        assert result.verdict in (CanonVerdict.APPROVE, CanonVerdict.APPROVE_WITH_CHANGES)

    def test_yaml_output_on_approve(self, tracker: CanonTracker):
        result = tracker.check_proposed_event(
            entry_type=CanonEntryType.CHARACTER_DEVELOPMENT,
            title="Hamza Grows Up",
            description="Hamza matures as a player",
            characters_involved=["hamza"],
        )
        assert result.verdict == CanonVerdict.APPROVE
        assert result.canon_entry_yaml != ""
        assert "title" in result.canon_entry_yaml

    def test_production_complexity_many_clubs(self, tracker: CanonTracker):
        result = tracker.check_proposed_event(
            entry_type=CanonEntryType.MATCH_RESULT,
            title="Tournament Final",
            description="Multi-club tournament final",
            characters_involved=["a", "b", "c"],
            clubs_involved=["nile_fc", "citadel_fc", "hilal"],
        )
        assert any(c.conflict_type == ConflictType.PRODUCTION_COMPLEXITY for c in result.conflicts)

    def test_multiple_real_clubs(self, tracker: CanonTracker):
        result = tracker.check_proposed_event(
            entry_type=CanonEntryType.TRANSFER,
            title="European Tour",
            description="Hamza visits Barcelona and Manchester United",
            characters_involved=["hamza"],
        )
        assert any(c.conflict_type == ConflictType.REAL_WORLD_CONFUSION for c in result.conflicts)


class TestExport:
    def test_export_yaml(self, tracker: CanonTracker):
        tracker.add_entry(
            entry_id="c1",
            episode_id="ep001",
            entry_type=CanonEntryType.CHARACTER_DEVELOPMENT,
            title="Hamza Journey",
            description="Hamza starts his journey",
            characters_involved=["hamza"],
        )
        yaml_str = tracker.export_yaml()
        assert "canon" in yaml_str
        assert "Hamza Journey" in yaml_str
        assert "prime" in yaml_str

    def test_export_character_states(self, tracker: CanonTracker):
        tracker.add_entry(
            entry_id="c1",
            episode_id="ep001",
            entry_type=CanonEntryType.TRANSFER,
            title="Transfer",
            description="Hamza moves",
            character_states={"hamza": {"club": "nile_fc"}},
        )
        yaml_str = tracker.export_character_states_yaml()
        assert "hamza" in yaml_str
        assert "nile_fc" in yaml_str

    def test_save_to_disk(self, tracker: CanonTracker, tmp_canon_dir: Path):
        tracker.add_entry(
            entry_id="c1",
            episode_id="ep001",
            entry_type=CanonEntryType.CHARACTER_DEVELOPMENT,
            title="Test",
            description="Test entry",
        )
        tracker.save()
        assert (tmp_canon_dir / "canon_tracker.yaml").exists()
        assert (tmp_canon_dir / "character_states.yaml").exists()


class TestEdgeCases:
    def test_multiple_seasons(self, tracker: CanonTracker):
        tracker.add_entry(
            entry_id="c1",
            episode_id="ep001",
            entry_type=CanonEntryType.TRANSFER,
            title="Season 1 Transfer",
            description="Transfer in season 1",
            season="season_1",
        )
        tracker.add_entry(
            entry_id="c2",
            episode_id="ep005",
            entry_type=CanonEntryType.TRANSFER,
            title="Season 2 Transfer",
            description="Transfer in season 2",
            season="season_2",
        )
        s1 = tracker.list_entries(season="season_1")
        s2 = tracker.list_entries(season="season_2")
        assert len(s1) == 1
        assert len(s2) == 1

    def test_dependencies(self, tracker: CanonTracker):
        tracker.add_entry(
            entry_id="c1",
            episode_id="ep001",
            entry_type=CanonEntryType.CHARACTER_DEVELOPMENT,
            title="Setup",
            description="Setup event",
        )
        tracker.add_entry(
            entry_id="c2",
            episode_id="ep002",
            entry_type=CanonEntryType.SEASON_ARC,
            title="Payoff",
            description="Payoff event",
            dependencies=["c1"],
        )
        consequences = tracker.get_consequences("c1")
        assert len(consequences) == 1
        assert consequences[0].id == "c2"

    def test_no_conflicts_fresh_tracker(self, tracker: CanonTracker):
        result = tracker.check_proposed_event(
            entry_type=CanonEntryType.TRANSFER,
            title="First Ever Transfer",
            description="New transfer event",
        )
        assert result.verdict == CanonVerdict.APPROVE

    def test_get_nonexistent_entry(self, tracker: CanonTracker):
        assert tracker.get_entry("nonexistent") is None

    def test_all_character_states(self, tracker: CanonTracker):
        tracker.add_entry(
            entry_id="c1",
            episode_id="ep001",
            entry_type=CanonEntryType.TRANSFER,
            title="Transfer",
            description="Hamza moves",
            character_states={
                "hamza": {"club": "nile_fc"},
                "ragab": {"club": "nile_fc"},
            },
        )
        states = tracker.get_all_character_states()
        assert "hamza" in states
        assert "ragab" in states

"""Tests for the episode state machine.

Reference: docs/11-episode-state-machine.md
"""

import pytest

from kora.core.state_machine import (
    EpisodeState,
    InvalidTransitionError,
    get_allowed_transitions,
    get_episode_states,
    validate_transition,
)


class TestEpisodeStates:
    """Verify all expected states exist."""

    def test_all_states_defined(self) -> None:
        states = get_episode_states()
        assert len(states) == 15
        assert "DRAFT" in states
        assert "PUBLISHED" in states
        assert "FAILED" in states
        assert "BLOCKED" in states


class TestHappyPathTransitions:
    """The canonical pipeline: DRAFT -> ... -> ANALYTICS."""

    def test_full_happy_path(self) -> None:
        happy_path = [
            EpisodeState.DRAFT,
            EpisodeState.IDEA_APPROVED,
            EpisodeState.SCRIPTING,
            EpisodeState.SCRIPT_APPROVED,
            EpisodeState.AUDIO_READY,
            EpisodeState.VISUALS_READY,
            EpisodeState.RENDERING,
            EpisodeState.QC,
            EpisodeState.READY_TO_PUBLISH,
            EpisodeState.PRIVATE_UPLOADED,
            EpisodeState.PUBLISHED,
            EpisodeState.ANALYTICS,
        ]
        for i in range(len(happy_path) - 1):
            assert validate_transition(happy_path[i], happy_path[i + 1])

    def test_draft_to_idea_approved(self) -> None:
        assert validate_transition(EpisodeState.DRAFT, EpisodeState.IDEA_APPROVED)

    def test_rendering_to_qc(self) -> None:
        assert validate_transition(EpisodeState.RENDERING, EpisodeState.QC)

    def test_qc_to_ready_to_publish(self) -> None:
        assert validate_transition(EpisodeState.QC, EpisodeState.READY_TO_PUBLISH)


class TestFailureTransitions:
    """Any production state may enter FAILED."""

    @pytest.mark.parametrize(
        "state",
        [
            EpisodeState.DRAFT,
            EpisodeState.IDEA_APPROVED,
            EpisodeState.SCRIPTING,
            EpisodeState.SCRIPT_APPROVED,
            EpisodeState.AUDIO_READY,
            EpisodeState.VISUALS_READY,
            EpisodeState.RENDERING,
            EpisodeState.QC,
            EpisodeState.READY_TO_PUBLISH,
            EpisodeState.PRIVATE_UPLOADED,
            EpisodeState.PUBLISHED,
        ],
    )
    def test_any_state_can_fail(self, state: EpisodeState) -> None:
        assert validate_transition(state, EpisodeState.FAILED)

    def test_failed_to_retry_pending(self) -> None:
        assert validate_transition(EpisodeState.FAILED, EpisodeState.RETRY_PENDING)

    def test_failed_to_blocked(self) -> None:
        assert validate_transition(EpisodeState.FAILED, EpisodeState.BLOCKED)


class TestInvalidTransitions:
    """Verify illegal transitions raise InvalidTransitionError."""

    def test_skip_from_draft_to_rendering(self) -> None:
        with pytest.raises(InvalidTransitionError) as exc_info:
            validate_transition(EpisodeState.DRAFT, EpisodeState.RENDERING)
        assert exc_info.value.current == EpisodeState.DRAFT
        assert exc_info.value.target == EpisodeState.RENDERING

    def test_blocked_has_no_transitions(self) -> None:
        with pytest.raises(InvalidTransitionError):
            validate_transition(EpisodeState.BLOCKED, EpisodeState.DRAFT)

    def test_analytics_has_no_transitions(self) -> None:
        with pytest.raises(InvalidTransitionError):
            validate_transition(EpisodeState.ANALYTICS, EpisodeState.DRAFT)

    def test_cannot_skip_qc(self) -> None:
        with pytest.raises(InvalidTransitionError):
            validate_transition(EpisodeState.RENDERING, EpisodeState.READY_TO_PUBLISH)


class TestGetAllowedTransitions:
    """Verify get_allowed_transitions returns correct sets."""

    def test_draft_allows_three(self) -> None:
        allowed = get_allowed_transitions(EpisodeState.DRAFT)
        assert allowed == {EpisodeState.IDEA_APPROVED, EpisodeState.SCRIPTING, EpisodeState.FAILED}

    def test_blocked_allows_nothing(self) -> None:
        allowed = get_allowed_transitions(EpisodeState.BLOCKED)
        assert allowed == set()

    def test_returns_copy(self) -> None:
        allowed = get_allowed_transitions(EpisodeState.DRAFT)
        allowed.add(EpisodeState.BLOCKED)
        # Original should not be mutated
        assert EpisodeState.BLOCKED not in get_allowed_transitions(EpisodeState.DRAFT)

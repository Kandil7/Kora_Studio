"""Episode state machine — canonical state transitions for production pipeline.

Reference: docs/11-episode-state-machine.md
"""

from __future__ import annotations

from enum import StrEnum


class EpisodeState(StrEnum):
    """All valid episode states."""

    DRAFT = "DRAFT"
    IDEA_APPROVED = "IDEA_APPROVED"
    SCRIPTING = "SCRIPTING"
    SCRIPT_APPROVED = "SCRIPT_APPROVED"
    AUDIO_READY = "AUDIO_READY"
    VISUALS_READY = "VISUALS_READY"
    RENDERING = "RENDERING"
    QC = "QC"
    READY_TO_PUBLISH = "READY_TO_PUBLISH"
    PRIVATE_UPLOADED = "PRIVATE_UPLOADED"
    PUBLISHED = "PUBLISHED"
    ANALYTICS = "ANALYTICS"

    # Failure states
    FAILED = "FAILED"
    RETRY_PENDING = "RETRY_PENDING"
    BLOCKED = "BLOCKED"


# Valid transitions: current state -> set of allowed next states
VALID_TRANSITIONS: dict[EpisodeState, set[EpisodeState]] = {
    EpisodeState.DRAFT: {EpisodeState.IDEA_APPROVED, EpisodeState.SCRIPTING, EpisodeState.FAILED},
    EpisodeState.IDEA_APPROVED: {EpisodeState.SCRIPTING, EpisodeState.FAILED},
    EpisodeState.SCRIPTING: {EpisodeState.SCRIPT_APPROVED, EpisodeState.FAILED},
    EpisodeState.SCRIPT_APPROVED: {EpisodeState.AUDIO_READY, EpisodeState.FAILED},
    EpisodeState.AUDIO_READY: {EpisodeState.VISUALS_READY, EpisodeState.FAILED},
    EpisodeState.VISUALS_READY: {EpisodeState.RENDERING, EpisodeState.FAILED},
    EpisodeState.RENDERING: {EpisodeState.QC, EpisodeState.FAILED},
    EpisodeState.QC: {EpisodeState.READY_TO_PUBLISH, EpisodeState.FAILED},
    EpisodeState.READY_TO_PUBLISH: {EpisodeState.PRIVATE_UPLOADED, EpisodeState.FAILED},
    EpisodeState.PRIVATE_UPLOADED: {EpisodeState.PUBLISHED, EpisodeState.FAILED},
    EpisodeState.PUBLISHED: {EpisodeState.ANALYTICS, EpisodeState.FAILED},
    EpisodeState.ANALYTICS: set(),
    # Failure transitions
    EpisodeState.FAILED: {EpisodeState.RETRY_PENDING, EpisodeState.BLOCKED},
    EpisodeState.RETRY_PENDING: set(),  # dynamically resolved to prior state
    EpisodeState.BLOCKED: set(),
}


class InvalidTransitionError(Exception):
    """Raised when a state transition is not allowed."""

    def __init__(self, current: EpisodeState, target: EpisodeState) -> None:
        self.current = current
        self.target = target
        super().__init__(
            f"Invalid transition: {current.value} -> {target.value}. "
            f"Allowed: {[s.value for s in VALID_TRANSITIONS.get(current, set())]}"
        )


def validate_transition(current: EpisodeState, target: EpisodeState) -> bool:
    """Check if a state transition is valid. Raises InvalidTransitionError if not."""
    allowed = VALID_TRANSITIONS.get(current, set())
    if target not in allowed:
        raise InvalidTransitionError(current, target)
    return True


def get_allowed_transitions(state: EpisodeState) -> set[EpisodeState]:
    """Return the set of states reachable from the given state."""
    return VALID_TRANSITIONS.get(state, set()).copy()


def get_episode_states() -> list[str]:
    """Return all episode state values as strings."""
    return [s.value for s in EpisodeState]

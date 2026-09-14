"""Shared test fixtures for Kora Studio."""

from __future__ import annotations

import pytest

from kora.core.state_machine import EpisodeState


@pytest.fixture
def draft_episode() -> EpisodeState:
    """A fresh episode in DRAFT state."""
    return EpisodeState.DRAFT

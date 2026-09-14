"""Timeline model — JSON render source of truth.

Reference: docs/08-domain-model.md, docs/11-episode-state-machine.md,
           ADR-010-episode-timeline-json-as-source-of-render-truth.md
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class TrackType(StrEnum):
    """Timeline track types."""

    VIDEO = "video"
    AUDIO = "audio"
    SUBTITLE = "subtitle"


class ClipType(StrEnum):
    """Types of clips on the timeline."""

    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    TTS = "tts"
    SILENCE = "silence"
    TRANSITION = "transition"


class TimelineClip(BaseModel):
    """A single clip on the timeline."""

    id: str
    type: ClipType
    source_asset_id: str | None = None
    source_path: str | None = None
    start_frame: int = 0
    duration_frames: int = 0
    in_point: float = 0.0  # seconds
    out_point: float = 0.0  # seconds
    volume: float = 1.0
    opacity: float = 1.0
    position: dict[str, float] = Field(default_factory=lambda: {"x": 0.0, "y": 0.0})
    scale: float = 1.0
    effects: list[str] = Field(default_factory=list)


class TimelineTrack(BaseModel):
    """A track containing ordered clips."""

    id: str
    type: TrackType
    name: str = ""
    clips: list[TimelineClip] = Field(default_factory=list)
    muted: bool = False
    locked: bool = False

    @property
    def duration_frames(self) -> int:
        """Total duration in frames (last clip end)."""
        if not self.clips:
            return 0
        return max(c.start_frame + c.duration_frames for c in self.clips)


class Transition(BaseModel):
    """Transition between clips."""

    id: str
    type: str = "cut"  # cut, crossfade, fade
    duration_frames: int = 0
    clip_a_id: str = ""
    clip_b_id: str = ""


class SubtitleEntry(BaseModel):
    """A single subtitle entry."""

    id: str
    text: str
    start_frame: int = 0
    end_frame: int = 0
    style: str = "default"


class Timeline(BaseModel):
    """Complete timeline — the canonical render source of truth.

    ADR-010: Timeline JSON is the single source of truth for what gets rendered.
    All production steps (script, audio, visuals) feed into this timeline.
    FFmpeg reads this timeline to produce the final video.
    """

    version: str = "0.1"
    fps: int = 30
    resolution: tuple[int, int] = (1920, 1080)
    duration_frames: int = 0

    tracks: list[TimelineTrack] = Field(default_factory=list)
    transitions: list[Transition] = Field(default_factory=list)
    subtitles: list[SubtitleEntry] = Field(default_factory=list)

    # Metadata
    episode_id: str | None = None
    created_at: str | None = None

    def calculate_duration(self) -> int:
        """Recalculate total duration from tracks."""
        if not self.tracks:
            self.duration_frames = 0
            return 0
        self.duration_frames = max(t.duration_frames for t in self.tracks)
        return self.duration_frames

    @property
    def duration_seconds(self) -> float:
        """Duration in seconds."""
        return self.duration_frames / self.fps if self.fps > 0 else 0.0

    def get_video_tracks(self) -> list[TimelineTrack]:
        return [t for t in self.tracks if t.type == TrackType.VIDEO]

    def get_audio_tracks(self) -> list[TimelineTrack]:
        return [t for t in self.tracks if t.type == TrackType.AUDIO]

    def get_subtitle_track(self) -> TimelineTrack | None:
        tracks = [t for t in self.tracks if t.type == TrackType.SUBTITLE]
        return tracks[0] if tracks else None

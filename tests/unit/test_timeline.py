"""Tests for timeline module.

Reference: ADR-010-episode-timeline-json-as-source-of-render-truth.md
"""

from __future__ import annotations

from kora.engines.timeline import (
    ClipType,
    SubtitleEntry,
    Timeline,
    TimelineClip,
    TimelineTrack,
    TrackType,
    Transition,
)


class TestTimelineClip:
    """TimelineClip model."""

    def test_minimal(self) -> None:
        clip = TimelineClip(id="c1", type=ClipType.IMAGE)
        assert clip.id == "c1"
        assert clip.volume == 1.0
        assert clip.scale == 1.0

    def test_full(self) -> None:
        clip = TimelineClip(
            id="c2",
            type=ClipType.VIDEO,
            source_asset_id="asset01",
            start_frame=30,
            duration_frames=60,
            effects=["blur"],
        )
        assert clip.source_asset_id == "asset01"
        assert clip.duration_frames == 60


class TestTimelineTrack:
    """TimelineTrack model."""

    def test_empty(self) -> None:
        track = TimelineTrack(id="t1", type=TrackType.VIDEO)
        assert track.duration_frames == 0

    def test_duration_calculation(self) -> None:
        track = TimelineTrack(
            id="t1",
            type=TrackType.VIDEO,
            clips=[
                TimelineClip(id="c1", type=ClipType.VIDEO, start_frame=0, duration_frames=30),
                TimelineClip(id="c2", type=ClipType.VIDEO, start_frame=30, duration_frames=60),
            ],
        )
        assert track.duration_frames == 90


class TestTimeline:
    """Timeline model — the render source of truth."""

    def test_empty(self) -> None:
        tl = Timeline()
        assert tl.fps == 30
        assert tl.resolution == (1920, 1080)
        assert tl.duration_frames == 0

    def test_calculate_duration(self) -> None:
        tl = Timeline(
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="c1", type=ClipType.IMAGE, start_frame=0, duration_frames=90
                        )
                    ],
                ),
                TimelineTrack(
                    id="a1",
                    type=TrackType.AUDIO,
                    clips=[
                        TimelineClip(id="c2", type=ClipType.TTS, start_frame=0, duration_frames=60)
                    ],
                ),
            ],
        )
        assert tl.calculate_duration() == 90
        assert tl.duration_frames == 90

    def test_duration_seconds(self) -> None:
        tl = Timeline(fps=30, duration_frames=90)
        assert tl.duration_seconds == 3.0

    def test_get_tracks_by_type(self) -> None:
        tl = Timeline(
            tracks=[
                TimelineTrack(id="v1", type=TrackType.VIDEO),
                TimelineTrack(id="a1", type=TrackType.AUDIO),
                TimelineTrack(id="s1", type=TrackType.SUBTITLE),
            ]
        )
        assert len(tl.get_video_tracks()) == 1
        assert len(tl.get_audio_tracks()) == 1
        assert tl.get_subtitle_track() is not None

    def test_no_subtitle_track(self) -> None:
        tl = Timeline(tracks=[TimelineTrack(id="v1", type=TrackType.VIDEO)])
        assert tl.get_subtitle_track() is None

    def test_with_transitions(self) -> None:
        tl = Timeline(transitions=[Transition(id="tr1", type="crossfade", duration_frames=10)])
        assert len(tl.transitions) == 1
        assert tl.transitions[0].type == "crossfade"

    def test_with_subtitles(self) -> None:
        tl = Timeline(
            subtitles=[SubtitleEntry(id="sub1", text="Hello", start_frame=0, end_frame=30)]
        )
        assert len(tl.subtitles) == 1


class TestSubtitleEntry:
    """SubtitleEntry model."""

    def test_defaults(self) -> None:
        sub = SubtitleEntry(id="s1", text="Test")
        assert sub.start_frame == 0
        assert sub.style == "default"

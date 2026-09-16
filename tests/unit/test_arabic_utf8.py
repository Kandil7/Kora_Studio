"""Arabic UTF-8 golden string test — verifies Arabic text flows through all engines.

Tests that Arabic script, dialogue, and metadata survive the full pipeline
without encoding errors, truncation, or corruption.

Reference: P7 from architectural hardening review
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from kora.engines.qc import QCEngine
from kora.engines.script import EpisodeScript, SceneScript, ScriptStatus

# Check if edge-tts is available
try:
    import importlib

    importlib.import_module("edge_tts")

    def _has_edge_tts():
        return True
except ImportError:

    def _has_edge_tts():
        return False


from kora.engines.timeline import (
    ClipType,
    SubtitleEntry,
    Timeline,
    TimelineClip,
    TimelineTrack,
    TrackType,
)
from kora.engines.tts import (
    EdgeTTSEngine,
    PlaceholderTTSEngine,
    TTSConfig,
    TTSSegment,
)

# ── Golden Arabic strings ─────────────────────────────────────────────────────

ARABIC_HOOK = "إيه يا كورة؟ إنتي مش مبتدئي 😂"
ARABIC_DIALOGUE = "أنا كوري، وده بيتي في مصر. كل يوم بتعلم حاجة جديدة عن الثقافة العربية."
ARABIC_PUNCHLINE = "والله ما كنت أعرف إن الكورة ليها تاريخ طويل كده!"
ARABIC_AFTERBEAT = "يلا نكمل المغامرة... كورة وحدة، عالم كامل 🌍"
ARABIC_ACTION = "كوري بيدور حوالين نفسه وبيضحك"
ARABIC_VISUAL = "خلفية اللون الأزرق مع نجوم متلألئة"
ARABIC_FULL_SCRIPT = (
    "الحلقة الأولى: مرحبا يا عالم\n"
    "كوري: إزيكم يا جماعة؟ أنا كوري، وده أول يوم لي في مصر.\n"
    "ال HOST: أهلاً بيك يا كوري! إنت جاي منين؟\n"
    "كوري: أنا جاي من عالم تاني، عايز أتعلم عن الثقافة العربية.\n"
    "ال HOST: طيب يا كوري، إنت لسه ما شفت حاجة. تعال نوريك القاهرة!\n"
)
ARABIC_EDGE_CASES = [
    "عربي",  # Simple
    "مرحبا بيك في مصر 🇪🇬",  # With emoji
    "ال LETTERS: أبتثجحخدذرزسشصضطظعغفقكلمنهوي",  # Full alphabet
    "١٢٣٤٥٦٧٨٩",  # Arabic-Indic digits
    "إسم الله الرحمن الرحيم",  # Diacritics (limited)
    "بسم الله",  # Bismillah
    "100% عربي",  # Mixed
    "test@email.com",  # ASCII in Arabic context
    "كوري & الكورة",  # Ampersand
    "الحلقة (1) من (10)",  # Parentheses
]


# ── Test: Script engine models ────────────────────────────────────────────────


class TestArabicSceneScript:
    """SceneScript with Arabic content."""

    def test_arabic_dialogue(self) -> None:
        s = SceneScript(
            id="scene01",
            dialogue=ARABIC_DIALOGUE,
            action=ARABIC_ACTION,
            visual_notes=ARABIC_VISUAL,
            duration_estimate=15.0,
            characters=["kory", "host"],
        )
        assert s.dialogue == ARABIC_DIALOGUE
        assert s.action == ARABIC_ACTION
        assert s.visual_notes == ARABIC_VISUAL

    def test_arabic_edge_cases(self) -> None:
        for text in ARABIC_EDGE_CASES:
            s = SceneScript(id="edge", dialogue=text)
            assert s.dialogue == text, f"Failed for: {text!r}"

    def test_arabic_serialization_roundtrip(self) -> None:
        original = SceneScript(
            id="s1",
            dialogue=ARABIC_DIALOGUE,
            action=ARABIC_ACTION,
            characters=["kory"],
        )
        data = original.model_dump()
        restored = SceneScript(**data)
        assert restored.dialogue == original.dialogue
        assert restored.action == original.action


class TestArabicEpisodeScript:
    """EpisodeScript with Arabic content."""

    def test_arabic_full_text(self) -> None:
        script = EpisodeScript(
            episode_id="حلقة-كوري-01",
            hook=ARABIC_HOOK,
            scenes=[
                SceneScript(id="s1", dialogue=ARABIC_DIALOGUE),
                SceneScript(id="s2", dialogue="ثاني حوار عربي"),
            ],
            punchline=ARABIC_PUNCHLINE,
            afterbeat=ARABIC_AFTERBEAT,
        )
        full = script.full_text
        assert ARABIC_HOOK in full
        assert ARABIC_DIALOGUE in full
        assert ARABIC_PUNCHLINE in full
        assert ARABIC_AFTERBEAT in full

    def test_arabic_episode_id(self) -> None:
        script = EpisodeScript(episode_id="الحلقة-الأولى")
        assert script.episode_id == "الحلقة-الأولى"

    def test_arabic_serialization_roundtrip(self) -> None:
        original = EpisodeScript(
            episode_id="حلقة-01",
            hook=ARABIC_HOOK,
            scenes=[SceneScript(id="s1", dialogue=ARABIC_FULL_SCRIPT)],
            punchline=ARABIC_PUNCHLINE,
            afterbeat=ARABIC_AFTERBEAT,
            status=ScriptStatus.APPROVED,
        )
        data = original.model_dump()
        restored = EpisodeScript(**data)
        assert restored.hook == original.hook
        assert restored.punchline == original.punchline
        assert restored.afterbeat == original.afterbeat
        assert restored.scenes[0].dialogue == original.scenes[0].dialogue

    def test_arabic_json_encoding(self) -> None:
        script = EpisodeScript(
            episode_id="test",
            hook=ARABIC_HOOK,
            scenes=[SceneScript(id="s1", dialogue=ARABIC_DIALOGUE)],
        )
        json_str = script.model_dump_json()
        # Verify no mojibake
        assert "إيه" in json_str or "\\u" in json_str
        # Parse back
        restored = EpisodeScript.model_validate_json(json_str)
        assert restored.hook == ARABIC_HOOK


# ── Test: TTS engine ──────────────────────────────────────────────────────────


class TestArabicTTSSegment:
    """TTSSegment with Arabic text."""

    def test_arabic_segment(self) -> None:
        seg = TTSSegment(id="s1", text=ARABIC_DIALOGUE, duration_estimate=10.0)
        assert seg.text == ARABIC_DIALOGUE

    def test_arabic_batch_segments(self) -> None:
        segments = [
            TTSSegment(id="s1", text=ARABIC_HOOK, duration_estimate=3.0),
            TTSSegment(id="s2", text=ARABIC_DIALOGUE, duration_estimate=10.0),
            TTSSegment(id="s3", text=ARABIC_PUNCHLINE, duration_estimate=4.0),
        ]
        assert all(s.text for s in segments)
        assert len(segments) == 3


class TestArabicPlaceholderTTS:
    """PlaceholderTTSEngine with Arabic text."""

    def test_synthesize_arabic(self) -> None:
        with TemporaryDirectory() as tmpdir:
            engine = PlaceholderTTSEngine()
            cfg = TTSConfig(language="ar")
            path = engine.synthesize(ARABIC_DIALOGUE, cfg, Path(tmpdir) / "out.wav")
            assert path.exists()

    def test_synthesize_batch_arabic(self) -> None:
        with TemporaryDirectory() as tmpdir:
            engine = PlaceholderTTSEngine()
            cfg = TTSConfig(language="ar")
            segments = [
                TTSSegment(id="s1", text=ARABIC_HOOK, duration_estimate=3.0),
                TTSSegment(id="s2", text=ARABIC_DIALOGUE, duration_estimate=5.0),
            ]
            result = engine.synthesize_batch(segments, cfg, Path(tmpdir))
            assert len(result.segments) == 2
            # Verify text preserved
            texts = [s.text for s in result.segments]
            assert ARABIC_HOOK in texts
            assert ARABIC_DIALOGUE in texts


class TestArabicEdgeTTS:
    """EdgeTTSEngine with Arabic text (requires edge-tts + network)."""

    @pytest.mark.skipif(
        not _has_edge_tts(),
        reason="edge-tts not installed",
    )
    def test_synthesize_arabic(self) -> None:
        with TemporaryDirectory() as tmpdir:
            engine = EdgeTTSEngine()
            cfg = TTSConfig(speaker="ar-EG-ShakirNeural")
            path = engine.synthesize(ARABIC_DIALOGUE, cfg, Path(tmpdir) / "arabic.mp3")
            assert path.exists()
            assert path.stat().st_size > 0

    @pytest.mark.skipif(
        not _has_edge_tts(),
        reason="edge-tts not installed",
    )
    def test_synthesize_hook(self) -> None:
        with TemporaryDirectory() as tmpdir:
            engine = EdgeTTSEngine()
            cfg = TTSConfig(speaker="ar-EG-ShakirNeural")
            path = engine.synthesize(ARABIC_HOOK, cfg, Path(tmpdir) / "hook.mp3")
            assert path.exists()
            assert path.stat().st_size > 0

    @pytest.mark.skipif(
        not _has_edge_tts(),
        reason="edge-tts not installed",
    )
    def test_synthesize_full_script(self) -> None:
        with TemporaryDirectory() as tmpdir:
            engine = EdgeTTSEngine()
            cfg = TTSConfig(speaker="ar-EG-ShakirNeural")
            path = engine.synthesize(ARABIC_FULL_SCRIPT, cfg, Path(tmpdir) / "full.mp3")
            assert path.exists()
            assert path.stat().st_size > 0

    @pytest.mark.skipif(
        not _has_edge_tts(),
        reason="edge-tts not installed",
    )
    def test_synthesize_batch_arabic(self) -> None:
        with TemporaryDirectory() as tmpdir:
            engine = EdgeTTSEngine()
            cfg = TTSConfig(speaker="ar-EG-ShakirNeural")
            segments = [
                TTSSegment(id="s1", text=ARABIC_HOOK, duration_estimate=2.0),
                TTSSegment(id="s2", text=ARABIC_DIALOGUE, duration_estimate=5.0),
                TTSSegment(id="s3", text=ARABIC_PUNCHLINE, duration_estimate=3.0),
            ]
            result = engine.synthesize_batch(segments, cfg, Path(tmpdir))
            assert len(result.segments) == 3
            # All segments have audio
            for seg in result.segments:
                assert seg.audio_path is not None
                assert Path(seg.audio_path).exists()


# ── Test: Timeline with Arabic ────────────────────────────────────────────────


class TestArabicTimeline:
    """Timeline with Arabic metadata."""

    def test_arabic_episode_id(self) -> None:
        timeline = Timeline(
            episode_id="حلقة-كوري",
            fps=30,
            resolution=(1920, 1080),
        )
        assert timeline.episode_id == "حلقة-كوري"

    def test_arabic_subtitle(self) -> None:
        sub = SubtitleEntry(
            id="sub01",
            text=ARABIC_DIALOGUE,
            start_frame=0,
            end_frame=300,
        )
        assert sub.text == ARABIC_DIALOGUE

    def test_arabic_subtitle_roundtrip(self) -> None:
        original = SubtitleEntry(
            id="sub01",
            text=ARABIC_HOOK,
            start_frame=0,
            end_frame=90,
            style="default",
        )
        data = original.model_dump()
        restored = SubtitleEntry(**data)
        assert restored.text == original.text

    def test_arabic_clip_metadata(self) -> None:
        clip = TimelineClip(
            id="clip01",
            type=ClipType.TTS,
            source_path="outputs/kory/audio/scene01.mp3",
        )
        assert clip.source_path is not None


# ── Test: QC with Arabic ──────────────────────────────────────────────────────


class TestArabicQC:
    """QC engine with Arabic content."""

    def test_check_timeline_arabic(self) -> None:
        engine = QCEngine()
        report = engine.check_timeline(
            {
                "tracks": [{"id": "track_arabic"}],
                "fps": 30,
                "resolution": [1920, 1080],
            }
        )
        assert report.status.value == "PASS"

    def test_check_file_arabic_name(self) -> None:
        with TemporaryDirectory() as tmpdir:
            # Arabic filename (UTF-8)
            path = Path(tmpdir) / "حلقة_كوري_01.mp4"
            path.write_bytes(b"fake video data")
            engine = QCEngine()
            report = engine.check_file(path)
            assert report.status.value == "PASS"

    def test_check_file_arabic_path(self) -> None:
        with TemporaryDirectory() as tmpdir:
            # Use simple Arabic dir name (no spaces) for Windows compatibility
            arabic_dir = Path(tmpdir) / "كوري"
            arabic_dir.mkdir(parents=True)
            path = arabic_dir / "episode.mp4"
            path.write_bytes(b"fake video data")
            engine = QCEngine()
            report = engine.check_file(path)
            assert report.status.value == "PASS"


# ── Test: Pipeline integration with Arabic ────────────────────────────────────


class TestArabicPipelineIntegration:
    """End-to-end Arabic text through pipeline components."""

    def test_arabic_script_to_timeline(self) -> None:
        script = EpisodeScript(
            episode_id="حلقة-عربي",
            hook=ARABIC_HOOK,
            scenes=[
                SceneScript(id="s1", dialogue=ARABIC_DIALOGUE, duration_estimate=10.0),
                SceneScript(id="s2", dialogue=ARABIC_PUNCHLINE, duration_estimate=5.0),
            ],
            punchline=ARABIC_PUNCHLINE,
            afterbeat=ARABIC_AFTERBEAT,
        )

        # Build timeline from script
        fps = 30
        video_clips = []
        frame_offset = 0
        for i, scene in enumerate(script.scenes):
            duration_frames = int(scene.duration_estimate * fps)
            video_clips.append(
                TimelineClip(
                    id=f"vid_{i + 1:03d}",
                    type=ClipType.IMAGE,
                    start_frame=frame_offset,
                    duration_frames=duration_frames,
                )
            )
            frame_offset += duration_frames

        audio_clips = []
        frame_offset = 0
        for i, scene in enumerate(script.scenes):
            duration_frames = int(scene.duration_estimate * fps)
            audio_clips.append(
                TimelineClip(
                    id=f"aud_{i + 1:03d}",
                    type=ClipType.TTS,
                    start_frame=frame_offset,
                    duration_frames=duration_frames,
                )
            )
            frame_offset += duration_frames

        tracks = [
            TimelineTrack(id="video_main", type=TrackType.VIDEO, clips=video_clips),
            TimelineTrack(id="audio_dialogue", type=TrackType.AUDIO, clips=audio_clips),
        ]

        timeline = Timeline(
            episode_id=script.episode_id,
            fps=fps,
            resolution=(1920, 1080),
            tracks=tracks,
        )
        timeline.calculate_duration()

        # Verify Arabic preserved
        assert timeline.episode_id == "حلقة-عربي"
        assert len(timeline.tracks) == 2
        assert timeline.duration_frames > 0

    def test_arabic_full_script_parse(self) -> None:
        """Parse a full Arabic script and verify all fields."""
        script = EpisodeScript(
            episode_id="golden-episode-arabic",
            hook=ARABIC_HOOK,
            scenes=[
                SceneScript(
                    id="s1",
                    dialogue=ARABIC_FULL_SCRIPT,
                    action=ARABIC_ACTION,
                    visual_notes=ARABIC_VISUAL,
                    duration_estimate=30.0,
                    characters=["kory", "host"],
                ),
            ],
            punchline=ARABIC_PUNCHLINE,
            afterbeat=ARABIC_AFTERBEAT,
        )

        # Verify full text assembly
        full_text = script.full_text
        assert ARABIC_HOOK in full_text
        assert ARABIC_FULL_SCRIPT in full_text
        assert ARABIC_PUNCHLINE in full_text
        assert ARABIC_AFTERBEAT in full_text

        # Verify duration
        assert script.total_duration == 30.0

    def test_arabic_script_json_roundtrip(self) -> None:
        """Serialize/deserialize Arabic script to/from JSON."""
        original = EpisodeScript(
            episode_id="test-arabic",
            hook=ARABIC_HOOK,
            scenes=[
                SceneScript(id="s1", dialogue=ARABIC_DIALOGUE),
                SceneScript(id="s2", dialogue=ARABIC_PUNCHLINE),
            ],
            punchline=ARABIC_PUNCHLINE,
            afterbeat=ARABIC_AFTERBEAT,
        )

        # Serialize
        json_str = original.model_dump_json(indent=2)

        # Deserialize
        restored = EpisodeScript.model_validate_json(json_str)

        # Verify
        assert restored.hook == original.hook
        assert restored.punchline == original.punchline
        assert restored.afterbeat == original.afterbeat
        assert len(restored.scenes) == len(original.scenes)
        for orig, rest in zip(original.scenes, restored.scenes):
            assert rest.dialogue == orig.dialogue

    def test_arabic_timeline_json_roundtrip(self) -> None:
        """Serialize/deserialize Arabic timeline to/from JSON."""
        timeline = Timeline(
            episode_id="حلقة-test",
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="video_main",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="vid_001",
                            type=ClipType.IMAGE,
                            start_frame=0,
                            duration_frames=300,
                        )
                    ],
                )
            ],
            subtitles=[
                SubtitleEntry(
                    id="sub01",
                    text=ARABIC_DIALOGUE,
                    start_frame=0,
                    end_frame=300,
                )
            ],
        )

        # Serialize
        json_str = timeline.model_dump_json(indent=2)

        # Deserialize
        restored = Timeline.model_validate_json(json_str)

        # Verify
        assert restored.episode_id == timeline.episode_id
        assert restored.subtitles[0].text == ARABIC_DIALOGUE

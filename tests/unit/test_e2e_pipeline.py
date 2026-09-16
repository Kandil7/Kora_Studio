"""End-to-end pipeline smoke tests.

Verifies the full episode pipeline works without external services:
  script stub → TTS stub → timeline → QC → video stub

These tests use placeholder engines (no Ollama/ComfyUI required).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from kora.engines.compiler import CompilerConfig, TimelineCompiler
from kora.engines.qc import QCEngine, QCReport, QCStatus
from kora.engines.script import EpisodeScript, SceneScript, ScriptStatus
from kora.engines.subtitle import SubtitleConfig, SubtitleGenerator
from kora.engines.tts import PlaceholderTTSEngine, TTSConfig, TTSProvider
from kora.engines.video import VideoAssembler, VideoConfig


# ── Test Fixtures ─────────────────────────────────────────────────────────────


def _make_script() -> EpisodeScript:
    """Build a minimal test script."""
    return EpisodeScript(
        episode_id="smoke-test-001",
        version=1,
        hook="أهلاً بكم في كورا ستوديو",
        punchline="القهقهة ستكون ضخمة",
        afterbeat="شكراً للمشاهدة",
        scenes=[
            SceneScript(
                id="scene01",
                dialogue="مرحباً، هذه تجربة",
                action="character enters",
                duration_estimate=5.0,
                characters=["khaled"],
            ),
            SceneScript(
                id="scene02",
                dialogue="النكتة الأولى هنا",
                action="punchline delivery",
                duration_estimate=8.0,
                characters=["khaled"],
            ),
        ],
        status=ScriptStatus.DRAFT,
    )


# ── Script → TTS Pipeline ────────────────────────────────────────────────────


class TestScriptToTTS:
    def test_script_full_text(self):
        script = _make_script()
        text = script.full_text
        assert "كورا ستوديو" in text
        assert "أهلاً بكم" in text
        assert script.total_duration == 13.0

    def test_tts_placeholder(self, tmp_path: Path):
        script = _make_script()
        tts = PlaceholderTTSEngine()
        config = TTSConfig(provider=TTSProvider.EDGE_TTS)

        segments = []
        for i, scene in enumerate(script.scenes):
            if scene.dialogue:
                from kora.engines.tts import TTSSegment

                segments.append(
                    TTSSegment(
                        id=f"scene_{i + 1:03d}",
                        text=scene.dialogue,
                        duration_estimate=scene.duration_estimate,
                    )
                )

        result = tts.synthesize_batch(segments, config, tmp_path / "audio")
        assert len(result.segments) == 2
        assert all(s.audio_path is not None for s in result.segments)
        assert (tmp_path / "audio" / "scene_001.wav").exists()


# ── Timeline → Compiler Pipeline ─────────────────────────────────────────────


class TestTimelineCompiler:
    def test_compiler_generates_command(self):
        from kora.engines.timeline import (
            ClipType,
            Timeline,
            TimelineClip,
            TimelineTrack,
            TrackType,
        )

        clips = [
            TimelineClip(
                id="vid_001",
                type=ClipType.IMAGE,
                start_frame=0,
                duration_frames=150,
            ),
        ]
        audio_clips = [
            TimelineClip(
                id="aud_001",
                type=ClipType.TTS,
                source_path="/tmp/test.wav",
                start_frame=0,
                duration_frames=150,
            ),
        ]

        timeline = Timeline(
            episode_id="compiler-test",
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(id="video", type=TrackType.VIDEO, clips=clips),
                TimelineTrack(id="audio", type=TrackType.AUDIO, clips=audio_clips),
            ],
        )
        timeline.calculate_duration()

        compiler = TimelineCompiler()
        cmd = compiler.build_command(timeline, "output.mp4")

        assert "ffmpeg" in cmd
        assert "-y" in cmd
        assert "output.mp4" in cmd
        assert "-filter_complex" in cmd
        assert any("1920" in arg for arg in cmd)

    def test_compiler_preview(self):
        from kora.engines.timeline import Timeline

        timeline = Timeline(
            episode_id="preview-test",
            fps=30,
            resolution=(1280, 720),
        )
        timeline.calculate_duration()

        compiler = TimelineCompiler()
        preview = compiler.preview_command(timeline, "out.mp4")
        assert "ffmpeg" in preview
        assert "out.mp4" in preview


# ── QC Pipeline ───────────────────────────────────────────────────────────────


class TestQCPipeline:
    def test_qc_pass_timeline(self):
        qc = QCEngine()
        data = {
            "tracks": [{"id": "video"}, {"id": "audio"}],
            "fps": 30,
            "resolution": [1920, 1080],
        }
        report = qc.check_timeline(data)
        assert report.status == QCStatus.PASS

    def test_qc_fail_no_tracks(self):
        qc = QCEngine()
        data = {"tracks": [], "fps": 30, "resolution": [1920, 1080]}
        report = qc.check_timeline(data)
        assert report.status == QCStatus.FAIL
        assert len(report.blockers) > 0

    def test_qc_fail_invalid_fps(self):
        qc = QCEngine()
        data = {
            "tracks": [{"id": "v"}],
            "fps": 0,
            "resolution": [1920, 1080],
        }
        report = qc.check_timeline(data)
        assert report.status == QCStatus.FAIL
        assert any(f.rule_id == "VIDEO-002" for f in report.errors)

    def test_qc_report_finalize(self):
        report = QCReport()
        report.finalize()
        assert report.status == QCStatus.PASS


# ── Video Assembly Pipeline ──────────────────────────────────────────────────


class TestVideoAssembly:
    def test_assembler_config(self):
        config = VideoConfig(fps=30, resolution=(1920, 1080), crf=23)
        assembler = VideoAssembler(config)
        assert assembler._config.fps == 30

    def test_assembler_no_audio(self):
        assembler = VideoAssembler()
        result = assembler.assemble_from_audio("/nonexistent.wav", "out.mp4")
        assert not result.success
        assert "Audio not found" in result.error

    def test_assembler_no_files(self):
        assembler = VideoAssembler()
        result = assembler.assemble_timeline([], "out.mp4")
        assert not result.success
        assert "No audio files" in result.error


# ── Full Pipeline Integration ────────────────────────────────────────────────


class TestFullPipeline:
    def test_script_to_qc(self, tmp_path: Path):
        """Full pipeline: script → TTS → timeline → QC."""
        script = _make_script()
        tts = PlaceholderTTSEngine()
        config = TTSConfig(provider=TTSProvider.EDGE_TTS)

        # TTS
        segments = []
        for i, scene in enumerate(script.scenes):
            if scene.dialogue:
                from kora.engines.tts import TTSSegment

                segments.append(
                    TTSSegment(
                        id=f"scene_{i + 1:03d}",
                        text=scene.dialogue,
                        duration_estimate=scene.duration_estimate,
                    )
                )
        tts_result = tts.synthesize_batch(segments, config, tmp_path / "audio")
        assert len(tts_result.segments) == 2

        # Timeline
        from kora.engines.timeline import (
            ClipType,
            Timeline,
            TimelineClip,
            TimelineTrack,
            TrackType,
        )

        video_clips = []
        frame_offset = 0
        for scene in script.scenes:
            dur_frames = int(scene.duration_estimate * 30)
            video_clips.append(
                TimelineClip(
                    id=f"vid_{scene.id}",
                    type=ClipType.IMAGE,
                    start_frame=frame_offset,
                    duration_frames=dur_frames,
                )
            )
            frame_offset += dur_frames

        audio_clips = []
        frame_offset = 0
        for seg in tts_result.segments:
            dur_frames = int((seg.duration_estimate or 5.0) * 30)
            audio_clips.append(
                TimelineClip(
                    id=f"aud_{seg.id}",
                    type=ClipType.TTS,
                    source_path=seg.audio_path,
                    start_frame=frame_offset,
                    duration_frames=dur_frames,
                )
            )
            frame_offset += dur_frames

        timeline = Timeline(
            episode_id=script.episode_id,
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(id="video", type=TrackType.VIDEO, clips=video_clips),
                TimelineTrack(id="audio", type=TrackType.AUDIO, clips=audio_clips),
            ],
        )
        timeline.calculate_duration()
        assert timeline.duration_seconds > 0

        # QC
        qc = QCEngine()
        qc_data = {
            "tracks": [{"id": t.id} for t in timeline.tracks],
            "fps": timeline.fps,
            "resolution": list(timeline.resolution),
        }
        report = qc.check_timeline(qc_data)
        assert report.status == QCStatus.PASS

"""Tests for episode assembly pipeline.

Reference: docs/09-runtime-flows.md
"""

from __future__ import annotations

from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from kora.engines.script import EpisodeScript, SceneScript
from kora.engines.tts import TTSResult, TTSSegment
from kora.pipeline.assembler import AssemblyConfig, AssemblyResult, EpisodeAssembler


def _make_mock_script_engine():
    """Create a mock OllamaScriptEngine that returns a valid script + review."""
    mock = MagicMock()
    mock.generate_from_brief.return_value = EpisodeScript(
        episode_id="test_ep",
        scenes=[
            SceneScript(id="s1", dialogue="مرحبا بيك", duration_estimate=3.0),
            SceneScript(id="s2", dialogue="إزيك النهارده", duration_estimate=4.0),
        ],
    )
    mock.review_script.return_value = MagicMock(comedy_score=8.5, approved=True)
    return mock


def _make_mock_tts_engine():
    """Create a mock EdgeTTSEngine that returns a valid TTSResult."""
    mock = MagicMock()
    mock.synthesize_batch.return_value = TTSResult(
        episode_id="test_ep",
        segments=[
            TTSSegment(
                id="scene_001", text="مرحبا بيك", audio_path="/tmp/s1.mp3", duration_estimate=3.0
            ),
            TTSSegment(
                id="scene_002",
                text="إزيك النهارده",
                audio_path="/tmp/s2.mp3",
                duration_estimate=4.0,
            ),
        ],
        total_duration=7.0,
    )
    return mock


class TestAssemblyConfig:
    """AssemblyConfig model."""

    def test_defaults(self) -> None:
        cfg = AssemblyConfig(episode_id="ep01")
        assert cfg.episode_id == "ep01"
        assert cfg.fps == 30
        assert cfg.resolution == (1920, 1080)

    def test_custom(self) -> None:
        cfg = AssemblyConfig(episode_id="ep02", fps=24, resolution=(1280, 720))
        assert cfg.fps == 24
        assert cfg.resolution == (1280, 720)


class TestAssemblyResult:
    """AssemblyResult model."""

    def test_empty(self) -> None:
        result = AssemblyResult(episode_id="ep01")
        assert result.success is False
        assert result.steps_completed == []


class TestEpisodeAssembler:
    """EpisodeAssembler pipeline."""

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_assemble_from_brief(self, mock_tts_cls, mock_script_cls) -> None:
        mock_script_cls.return_value = _make_mock_script_engine()
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="test_ep",
                output_dir=tmpdir,
                min_comedy_score=0.0,  # Disable comedy gate for testing
            )
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief("Test brief about Kory")

            assert result.script is not None
            assert "script" in result.steps_completed
            assert "tts" in result.steps_completed
            assert "timeline" in result.steps_completed

    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_assemble_from_script(self, mock_tts_cls) -> None:
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            script = EpisodeScript(
                episode_id="test_ep",
                scenes=[
                    SceneScript(id="s1", dialogue="مرحبا بيك", duration_estimate=3.0),
                    SceneScript(id="s2", dialogue="إزيك النهارده", duration_estimate=4.0),
                ],
            )

            config = AssemblyConfig(episode_id="test_ep", output_dir=tmpdir)
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_script(script)

            assert result.success is True
            assert result.script is not None
            assert result.tts_result is not None
            assert result.timeline is not None
            assert len(result.timeline.tracks) == 2

    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_assemble_empty_script(self, mock_tts_cls) -> None:
        mock_tts_cls.return_value = TTSResult(episode_id="test_ep")

        with TemporaryDirectory() as tmpdir:
            script = EpisodeScript(episode_id="test_ep")
            config = AssemblyConfig(episode_id="test_ep", output_dir=tmpdir)
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_script(script)

            # Should still succeed with empty timeline
            assert result.timeline is not None

    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_timeline_has_video_and_audio(self, mock_tts_cls) -> None:
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            script = EpisodeScript(
                episode_id="test_ep",
                scenes=[SceneScript(id="s1", dialogue="test", duration_estimate=2.0)],
            )
            config = AssemblyConfig(episode_id="test_ep", output_dir=tmpdir)
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_script(script)

            assert result.timeline is not None
            track_types = [t.type.value for t in result.timeline.tracks]
            assert "video" in track_types
            assert "audio" in track_types

    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_timeline_duration(self, mock_tts_cls) -> None:
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            script = EpisodeScript(
                episode_id="test_ep",
                scenes=[
                    SceneScript(id="s1", dialogue="line 1", duration_estimate=3.0),
                    SceneScript(id="s2", dialogue="line 2", duration_estimate=5.0),
                ],
            )
            config = AssemblyConfig(episode_id="test_ep", output_dir=tmpdir, fps=30)
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_script(script)

            assert result.timeline is not None
            # Video track uses scene durations (3+5=8s * 30fps = 240 frames)
            # Audio track uses TTS segment durations (default 5s each)
            # Timeline duration = max of all tracks
            assert result.timeline.duration_frames > 0
            assert result.timeline.duration_seconds > 0

"""Tests for episode assembly pipeline.

Reference: docs/09-runtime-flows.md
"""

from __future__ import annotations

from pathlib import Path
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
        assert cfg.fps == 24  # Match MANIFEST production policy
        assert cfg.resolution == (832, 480)  # Generate at 832x480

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

    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_saves_timeline_json(self, mock_tts_cls) -> None:
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            script = EpisodeScript(
                episode_id="test_ep",
                scenes=[SceneScript(id="s1", dialogue="test", duration_estimate=2.0)],
            )
            config = AssemblyConfig(episode_id="test_ep", output_dir=tmpdir)
            assembler = EpisodeAssembler(config)
            assembler.assemble_from_script(script)

            import json
            from pathlib import Path

            timeline_file = Path(tmpdir) / "test_ep" / "timeline.json"
            assert timeline_file.exists(), "Assembler should save timeline.json"
            data = json.loads(timeline_file.read_text(encoding="utf-8"))
            assert "tracks" in data
            assert "fps" in data
            assert "resolution" in data

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_assemble_from_brief_saves_timeline(self, mock_tts_cls, mock_script_cls) -> None:
        mock_script_cls.return_value = _make_mock_script_engine()
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="test_ep",
                output_dir=tmpdir,
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)
            assembler.assemble_from_brief("Test brief about Kory")

            from pathlib import Path

            timeline_file = Path(tmpdir) / "test_ep" / "timeline.json"
            assert timeline_file.exists(), "assemble_from_brief should save timeline.json"

    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_on_tts_progress_called(self, mock_tts_cls) -> None:
        def _mock_synthesize(segments, config, output_dir, progress_callback=None):
            for i, seg in enumerate(segments):
                if progress_callback:
                    progress_callback(i + 1, len(segments))
            return TTSResult(
                episode_id="test_ep",
                segments=[
                    TTSSegment(id=seg.id, text=seg.text, audio_path=f"/tmp/{seg.id}.mp3")
                    for seg in segments
                ],
                total_duration=sum(s.duration_estimate or 5.0 for s in segments),
            )

        mock_engine = MagicMock()
        mock_engine.synthesize_batch.side_effect = _mock_synthesize
        mock_tts_cls.return_value = mock_engine

        with TemporaryDirectory() as tmpdir:
            script = EpisodeScript(
                episode_id="test_ep",
                scenes=[SceneScript(id="s1", dialogue="test", duration_estimate=2.0)],
            )
            config = AssemblyConfig(episode_id="test_ep", output_dir=tmpdir)
            assembler = EpisodeAssembler(config)

            progress_calls = []
            assembler.on_tts_progress = lambda c, t: progress_calls.append((c, t))
            assembler.assemble_from_script(script)

            assert len(progress_calls) > 0, "TTS progress callback should be called"
            # 1 scene -> 1 TTS segment, so final call should be (1, 1)
            assert progress_calls[-1] == (1, 1), (
                f"Final call should be (1, 1), got {progress_calls[-1]}"
            )


class TestComedyGate:
    """Comedy gate rejection tests."""

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_comedy_gate_rejects_low_score(self, mock_tts_cls, mock_script_cls) -> None:
        mock_script = _make_mock_script_engine()
        mock_script.review_script.return_value = MagicMock(comedy_score=3.0, approved=False)
        mock_script_cls.return_value = mock_script
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="test_ep",
                output_dir=tmpdir,
                min_comedy_score=7.0,
            )
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief("Test brief")

            assert result.success is False
            assert "Comedy gate rejected" in result.error
            assert "review" in result.steps_completed
            assert "tts" not in result.steps_completed

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_comedy_gate_passes_high_score(self, mock_tts_cls, mock_script_cls) -> None:
        mock_script = _make_mock_script_engine()
        mock_script.review_script.return_value = MagicMock(comedy_score=9.0, approved=True)
        mock_script_cls.return_value = mock_script
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="test_ep",
                output_dir=tmpdir,
                min_comedy_score=7.0,
            )
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief("Test brief")

            assert result.success is True
            assert "tts" in result.steps_completed


class TestExceptionHandling:
    """Exception handling in pipeline steps."""

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_assemble_from_brief_script_generation_fails(
        self, mock_tts_cls, mock_script_cls
    ) -> None:
        mock_script = MagicMock()
        mock_script.generate_from_brief.side_effect = RuntimeError("Ollama is down")
        mock_script_cls.return_value = mock_script
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(episode_id="test_ep", output_dir=tmpdir)
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief("Test brief")

            assert result.success is False
            assert "Ollama is down" in result.error

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_assemble_from_brief_tts_fails(self, mock_tts_cls, mock_script_cls) -> None:
        mock_script_cls.return_value = _make_mock_script_engine()
        mock_tts = MagicMock()
        mock_tts.synthesize_batch.side_effect = RuntimeError("TTS service unavailable")
        mock_tts_cls.return_value = mock_tts

        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="test_ep",
                output_dir=tmpdir,
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief("Test brief")

            assert result.success is False
            assert "TTS service unavailable" in result.error

    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_assemble_from_script_tts_fails(self, mock_tts_cls) -> None:
        mock_tts = MagicMock()
        mock_tts.synthesize_batch.side_effect = RuntimeError("TTS crashed")
        mock_tts_cls.return_value = mock_tts

        with TemporaryDirectory() as tmpdir:
            script = EpisodeScript(
                episode_id="test_ep",
                scenes=[SceneScript(id="s1", dialogue="test", duration_estimate=2.0)],
            )
            config = AssemblyConfig(episode_id="test_ep", output_dir=tmpdir)
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_script(script)

            assert result.success is False
            assert "TTS crashed" in result.error


class TestTTSFallback:
    """TTS fallback when scenes have no dialogue."""

    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_fallback_to_full_text(self, mock_tts_cls) -> None:
        """Script with hook but no dialogue scenes uses full_text for TTS."""
        mock_tts = _make_mock_tts_engine()
        mock_tts_cls.return_value = mock_tts

        with TemporaryDirectory() as tmpdir:
            script = EpisodeScript(
                episode_id="test_ep",
                scenes=[SceneScript(id="s1", duration_estimate=2.0)],  # No dialogue
                hook="Opening hook text for the episode",
            )
            config = AssemblyConfig(episode_id="test_ep", output_dir=tmpdir)
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_script(script)

            # Should succeed with TTS using full_text (which includes the hook)
            assert result.tts_result is not None
            # Verify the TTS engine was called with a segment using the full text
            call_args = mock_tts.synthesize_batch.call_args
            segments = call_args[0][0]
            assert len(segments) == 1
            assert "Opening hook text" in segments[0].text


class TestInvalidStateTransition:
    """Invalid state transitions in the assembler."""

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_invalid_transition_raises_runtime_error(self, mock_tts_cls, mock_script_cls) -> None:
        """Calling assemble_from_brief twice triggers an invalid state transition."""
        mock_script_cls.return_value = _make_mock_script_engine()
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="test_ep",
                output_dir=tmpdir,
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)
            # First run succeeds
            result1 = assembler.assemble_from_brief("Test brief 1")
            assert result1.success is True

            # Second run: state is READY_TO_PUBLISH, SCRIPTING is not a valid next step
            result2 = assembler.assemble_from_brief("Test brief 2")
            assert result2.success is False
            assert "Pipeline state error" in result2.error


class TestAssemblerVoiceCloneRouting:
    """Voice-cloning routing: NAMAA for scenes with refs, edge-tts fallback."""

    @patch("kora.pipeline.assembler.NamaaTTSEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_uses_namaa_for_scenes_with_voice_refs(
        self, mock_edge_cls: MagicMock, mock_namaa_cls: MagicMock
    ) -> None:
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir) / "voices"
            voice_dir.mkdir()
            (voice_dir / "kareem.wav").write_bytes(b"\x00\x00")
            (voice_dir / "tarek.wav").write_bytes(b"\x00\x00")

            mock_namaa_engine = MagicMock()
            mock_namaa_engine.synthesize_batch.return_value = TTSResult(
                episode_id="test_ep",
                segments=[
                    TTSSegment(
                        id="scene_001",
                        text="مرحبا",
                        audio_path="/tmp/kareem.wav",
                        voice_reference=str(voice_dir / "kareem.wav"),
                        duration_estimate=3.0,
                    ),
                ],
                total_duration=3.0,
            )
            mock_namaa_cls.return_value = mock_namaa_engine

            mock_edge_engine = MagicMock()
            mock_edge_engine.synthesize_batch.return_value = TTSResult(
                episode_id="test_ep",
                segments=[
                    TTSSegment(
                        id="scene_002",
                        text="إزيك",
                        audio_path="/tmp/edge.wav",
                        duration_estimate=2.0,
                    ),
                ],
                total_duration=2.0,
            )
            mock_edge_cls.return_value = mock_edge_engine

            config = AssemblyConfig(
                episode_id="test_ep",
                output_dir=tmpdir,
                voice_dir=str(voice_dir),
            )

            script = EpisodeScript(
                episode_id="test_ep",
                scenes=[
                    SceneScript(
                        id="s1",
                        dialogue="مرحبا",
                        duration_estimate=3.0,
                        characters=["kareem"],
                    ),
                    SceneScript(
                        id="s2",
                        dialogue="إزيك",
                        duration_estimate=2.0,
                        characters=["unknown_character"],
                    ),
                ],
            )

            assembler = EpisodeAssembler(config)
            tts_result = assembler._generate_tts(script)

            # NAMAA was called for kareem (has voice ref)
            assert mock_namaa_engine.synthesize_batch.called
            namaa_segments = mock_namaa_engine.synthesize_batch.call_args.args[0]
            assert len(namaa_segments) == 1
            assert namaa_segments[0].voice_reference == str(voice_dir / "kareem.wav")

            # edge-tts was called for the unknown character (no ref)
            assert mock_edge_engine.synthesize_batch.called
            edge_segments = mock_edge_engine.synthesize_batch.call_args.args[0]
            assert len(edge_segments) == 1
            assert edge_segments[0].voice_reference is None

            # Final output has both segments in original scene order
            assert len(tts_result.segments) == 2
            assert tts_result.segments[0].id == "scene_001"
            assert tts_result.segments[1].id == "scene_002"

    @patch("kora.pipeline.assembler.NamaaTTSEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_falls_back_to_edge_when_no_voice_refs(
        self, mock_edge_cls: MagicMock, mock_namaa_cls: MagicMock
    ) -> None:
        """When no character has a voice ref, NAMAA is not invoked at all."""
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir) / "voices"  # empty
            voice_dir.mkdir()

            mock_edge_engine = _make_mock_tts_engine()
            mock_edge_cls.return_value = mock_edge_engine

            config = AssemblyConfig(
                episode_id="test_ep",
                output_dir=tmpdir,
                voice_dir=str(voice_dir),
            )
            script = EpisodeScript(
                episode_id="test_ep",
                scenes=[
                    SceneScript(id="s1", dialogue="مرحبا", duration_estimate=2.0, characters=["x"]),
                    SceneScript(id="s2", dialogue="إزيك", duration_estimate=2.0, characters=["y"]),
                ],
            )

            assembler = EpisodeAssembler(config)
            assembler._generate_tts(script)

            assert not mock_namaa_cls.called, "NAMAA should not be instantiated when no refs exist"
            assert mock_edge_engine.synthesize_batch.called

    @patch("kora.pipeline.assembler.NamaaTTSEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_namaa_failure_falls_back_to_edge(
        self, mock_edge_cls: MagicMock, mock_namaa_cls: MagicMock
    ) -> None:
        """If NamaaTTSEngine raises, all segments go through edge-tts."""
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir) / "voices"
            voice_dir.mkdir()
            (voice_dir / "kareem.wav").write_bytes(b"\x00\x00")

            mock_namaa_cls.side_effect = RuntimeError("chatterbox not installed")
            mock_edge_engine = _make_mock_tts_engine()
            mock_edge_cls.return_value = mock_edge_engine

            config = AssemblyConfig(
                episode_id="test_ep",
                output_dir=tmpdir,
                voice_dir=str(voice_dir),
            )
            script = EpisodeScript(
                episode_id="test_ep",
                scenes=[
                    SceneScript(
                        id="s1",
                        dialogue="hi",
                        duration_estimate=2.0,
                        characters=["kareem"],
                    ),
                ],
            )

            assembler = EpisodeAssembler(config)
            tts_result = assembler._generate_tts(script)

            assert tts_result is not None
            assert len(tts_result.segments) == 2  # mock returns both

    @patch("kora.pipeline.assembler.NamaaTTSEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_use_namaa_when_available_disables_routing(
        self, mock_edge_cls: MagicMock, mock_namaa_cls: MagicMock
    ) -> None:
        """Disabling use_namaa_when_available keeps everything on edge-tts."""
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir) / "voices"
            voice_dir.mkdir()
            (voice_dir / "kareem.wav").write_bytes(b"\x00\x00")

            mock_edge_engine = _make_mock_tts_engine()
            mock_edge_cls.return_value = mock_edge_engine

            config = AssemblyConfig(
                episode_id="test_ep",
                output_dir=tmpdir,
                voice_dir=str(voice_dir),
                use_namaa_when_available=False,
            )
            script = EpisodeScript(
                episode_id="test_ep",
                scenes=[
                    SceneScript(
                        id="s1",
                        dialogue="hi",
                        duration_estimate=2.0,
                        characters=["kareem"],
                    ),
                ],
            )

            assembler = EpisodeAssembler(config)
            assembler._generate_tts(script)

            assert not mock_namaa_cls.called
            assert mock_edge_engine.synthesize_batch.called

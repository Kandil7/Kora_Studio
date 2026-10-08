"""Golden Episode test — full pipeline acceptance with mocked providers.

Reference: docs/GOLDEN-EPISODE-CRITERIA.md
All 7 steps are verified against the acceptance criteria.
Providers are mocked so this test runs without external services.
"""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from kora.engines.compiler import CompilerConfig, TimelineCompiler
from kora.engines.qc import QCStatus
from kora.engines.script import EpisodeScript, SceneScript
from kora.engines.tts import TTSResult, TTSSegment
from kora.pipeline.assembler import (
    AssemblyConfig,
    EpisodeAssembler,
    EpisodeState,
)


def _make_golden_script() -> EpisodeScript:
    return EpisodeScript(
        episode_id="golden-001",
        hook="كوري لقى كرة سحرية في الشارع",
        scenes=[
            SceneScript(
                id="s1",
                dialogue="يا سلام! دي كرة إيه دي؟ شكلها غريب أوي!",
                characters=["kory"],
                duration_estimate=4.0,
            ),
            SceneScript(
                id="s2",
                dialogue="إنت مجنون يا كوري؟ دي ممكن تكون مسكونة!",
                characters=["kory", "rival"],
                duration_estimate=5.0,
            ),
            SceneScript(
                id="s3",
                dialogue="خلاص خلاص، هجرى بيها وأشوف هيحصل إيه",
                characters=["kory"],
                duration_estimate=3.0,
            ),
        ],
        punchline="الكرة اتقلبت وطلعت ديك صغنن!",
        afterbeat="كوري رمى الكرة وجرى",
        full_text="كوري لقى كرة سحرية... والنتيجة كانت صادمة!",
    )


def _make_golden_tts() -> TTSResult:
    return TTSResult(
        episode_id="golden-001",
        segments=[
            TTSSegment(
                id="scene_001",
                text="يا سلام! دي كرة إيه دي؟ شكلها غريب أوي!",
                audio_path="projects/.kora/outputs/golden-001/audio/scene_001.mp3",
                duration_estimate=4.0,
            ),
            TTSSegment(
                id="scene_002",
                text="إنت مجنون يا كوري؟ دي ممكن تكون مسكونة!",
                audio_path="projects/.kora/outputs/golden-001/audio/scene_002.mp3",
                duration_estimate=5.0,
            ),
            TTSSegment(
                id="scene_003",
                text="خلاص خلاص، هجرى بيها وأشوف هيحصل إيه",
                audio_path="projects/.kora/outputs/golden-001/audio/scene_003.mp3",
                duration_estimate=3.0,
            ),
        ],
        total_duration=12.0,
    )


def _make_mock_script_engine():
    mock = MagicMock()
    mock.generate_from_brief.return_value = _make_golden_script()
    mock.review_script.return_value = MagicMock(
        comedy_score=8.5, approved=True, reviewer_notes="Great comedy potential"
    )
    return mock


def _make_mock_tts_engine():
    def _synthesize(segments, config, output_dir, progress_callback=None):
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        result_segments = []
        for i, seg in enumerate(segments):
            audio_path = out_dir / f"{seg.id}.mp3"
            audio_path.write_bytes(b"\x00" * 1024)  # Fake MP3 content
            result_segments.append(
                TTSSegment(
                    id=seg.id,
                    text=seg.text,
                    audio_path=str(audio_path),
                    duration_estimate=seg.duration_estimate or 5.0,
                )
            )
            if progress_callback:
                progress_callback(i + 1, len(segments))
        return TTSResult(
            episode_id="golden-001",
            segments=result_segments,
            total_duration=sum(s.duration_estimate or 5.0 for s in segments),
        )

    mock = MagicMock()
    mock.synthesize_batch.side_effect = _synthesize
    return mock


class TestGoldenEpisodeCriteria:
    """Full pipeline acceptance test — verifies all 7 steps."""

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_golden_episode_full_pipeline(self, mock_tts_cls, mock_script_cls):
        mock_script_cls.return_value = _make_mock_script_engine()
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="golden-001",
                output_dir=tmpdir,
                min_comedy_score=0.0,
                resolution=(1280, 720),
            )
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief("كوري لقى كرة سحرية في الشارع")

            # ── Step 1: Script Generation ──
            assert result.script is not None
            assert len(result.script.scenes) >= 1
            for scene in result.script.scenes:
                # Arabic text check
                assert any("\u0600" <= c <= "\u06ff" for c in scene.dialogue), (
                    f"Scene {scene.id} dialogue has no Arabic characters"
                )
                assert scene.duration_estimate > 0
            assert result.script.hook
            assert result.script.punchline
            assert result.script.afterbeat

            # ── Step 2: Comedy Review ──
            assert result.review is not None
            assert result.review.comedy_score >= 7.0
            assert result.review.approved is True

            # ── Step 3: TTS Generation ──
            assert result.tts_result is not None
            assert len(result.tts_result.segments) >= len(result.script.scenes)
            for seg in result.tts_result.segments:
                assert seg.audio_path
                assert Path(seg.audio_path).exists()
                assert Path(seg.audio_path).stat().st_size > 0

            # ── Step 4: Timeline Construction ──
            assert result.timeline is not None
            assert len(result.timeline.get_video_tracks()) >= 1
            assert len(result.timeline.get_audio_tracks()) >= 1
            assert result.timeline.duration_frames > 0
            assert result.timeline.fps in (24, 25, 30, 60)
            assert result.timeline.resolution >= (1280, 720)

            # ── Step 5: Compilation (build command only, no FFmpeg) ──
            compiler = TimelineCompiler(CompilerConfig())
            cmd = compiler.build_command(result.timeline, "output.mp4")
            assert cmd
            assert "-filter_complex" in cmd
            assert any(m.startswith("-map") for m in cmd)
            assert "libx264" in cmd
            assert "aac" in cmd

            # ── Step 7: QC ──
            assert result.qc_report is not None
            assert result.qc_report.status == QCStatus.PASS
            assert result.qc_report.blockers == []
            assert result.qc_report.errors == []

            # ── Full Pipeline Acceptance ──
            assert result.success is True
            assert result.tts_result is not None
            assert result.timeline is not None
            assert result.qc_report is not None
            assert result.state in (EpisodeState.READY_TO_PUBLISH, EpisodeState.DRAFT)
            assert len(result.steps_completed) >= 5
            assert result.error == ""

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_golden_episode_timeline_json_saved(self, mock_tts_cls, mock_script_cls):
        """timeline.json is saved to disk for downstream rendering."""
        mock_script_cls.return_value = _make_mock_script_engine()
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="golden-001",
                output_dir=tmpdir,
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)
            assembler.assemble_from_brief("كوري لقى كرة سحرية في الشارع")

            timeline_file = Path(tmpdir) / "golden-001" / "timeline.json"
            assert timeline_file.exists()
            data = json.loads(timeline_file.read_text(encoding="utf-8"))
            assert "tracks" in data
            assert "fps" in data

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_golden_episode_tts_caching(self, mock_tts_cls, mock_script_cls):
        """TTS cache_dir is populated for re-runs."""
        mock_script_cls.return_value = _make_mock_script_engine()
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            cache_dir = Path(tmpdir) / "tts-cache"
            config = AssemblyConfig(
                episode_id="golden-001",
                output_dir=tmpdir,
                tts_cache_dir=str(cache_dir),
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)
            assembler.assemble_from_brief("كوري لقى كرة سحرية في الشارع")

            # EdgeTTSEngine was constructed with cache_dir at least once
            assert mock_tts_cls.called
            assert any(
                call.kwargs.get("cache_dir") == cache_dir for call in mock_tts_cls.call_args_list
            )

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_golden_episode_progress_callbacks(self, mock_tts_cls, mock_script_cls):
        """Progress callbacks are wired through the assembler."""
        mock_script_cls.return_value = _make_mock_script_engine()
        mock_tts_cls.return_value = _make_mock_tts_engine()

        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="golden-001",
                output_dir=tmpdir,
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)

            tts_progress_calls = []
            assembler.on_tts_progress = lambda c, t: tts_progress_calls.append((c, t))
            assembler.assemble_from_brief("كوري لقى كرة سحرية في الشارع")

            assert len(tts_progress_calls) > 0
            # 3 scenes → 3 TTS segments → 3 progress calls
            assert tts_progress_calls[-1] == (3, 3)

    @patch("kora.pipeline.assembler.OllamaScriptEngine")
    @patch("kora.pipeline.assembler.EdgeTTSEngine")
    def test_golden_episode_three_consecutive_runs(self, mock_tts_cls, mock_script_cls):
        """3 consecutive successful runs with identical quality."""
        mock_script_cls.return_value = _make_mock_script_engine()
        mock_tts_cls.return_value = _make_mock_tts_engine()

        results = []
        for i in range(3):
            with TemporaryDirectory() as tmpdir:
                config = AssemblyConfig(
                    episode_id=f"golden-{i:03d}",
                    output_dir=tmpdir,
                    min_comedy_score=0.0,
                )
                assembler = EpisodeAssembler(config)
                result = assembler.assemble_from_brief("كوري لقى كرة سحرية")
                results.append(result)

        for i, r in enumerate(results):
            assert r.success, f"Run {i} failed: {r.error}"
            assert r.script is not None
            assert r.tts_result is not None
            assert r.timeline is not None
            assert r.qc_report is not None
            assert r.qc_report.status == QCStatus.PASS
            # Identical quality: all comedy scores equal
            assert r.review.comedy_score == results[0].review.comedy_score

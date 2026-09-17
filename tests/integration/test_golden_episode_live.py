"""Golden Episode Live Test — real pipeline with actual services.

This test runs the full pipeline with real Ollama + edge-tts + FFmpeg.
It is marked as 'live' and skipped by default (requires running services).

Run with:
    pytest tests/integration/test_golden_episode_live.py -v --run-live

Reference: docs/GOLDEN-EPISODE-CRITERIA.md
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from kora.core.state_machine import EpisodeState
from kora.engines.compiler import CompilerConfig, TimelineCompiler
from kora.engines.qc import QCStatus
from kora.pipeline.assembler import AssemblyConfig, EpisodeAssembler


def _check_services() -> tuple[bool, bool, bool]:
    """Check if Ollama, edge-tts, and FFmpeg are available."""
    ollama_ok = False
    try:
        import httpx

        r = httpx.get("http://localhost:11434/api/tags", timeout=3.0)
        ollama_ok = r.status_code == 200
    except Exception:
        pass

    edgetts_ok = False
    try:
        import edge_tts  # noqa: F401

        edgetts_ok = True
    except ImportError:
        pass

    ffmpeg_ok = False
    try:
        result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, timeout=5)
        ffmpeg_ok = result.returncode == 0
    except Exception:
        pass

    return ollama_ok, edgetts_ok, ffmpeg_ok


ollama_ok, edgetts_ok, ffmpeg_ok = _check_services()
SERVICES_AVAILABLE = ollama_ok and edgetts_ok and ffmpeg_ok

pytestmark = pytest.mark.skipif(
    not SERVICES_AVAILABLE,
    reason="Live test requires Ollama + edge-tts + FFmpeg running",
)


# ── Brief Content ─────────────────────────────────────────────────────────────

GOLDEN_BRIEF = """\
كوري لقى كرة سحرية في الشارع. الكرة بتتحرك لوحدها وبتخلي الناس تضحك.
كوري قرر يجرب الكرة مع أصحابه في الملعب. كل ما يلمسها بيحصل حاجة مضحكة.
النكتة إن الكرة بتقلب Situation لحاجة تانية خالص!
"""


# ── Helper Functions ──────────────────────────────────────────────────────────


def _run_pipeline(brief_text: str, episode_id: str, output_dir: str) -> dict:
    """Run the full pipeline and return structured results."""
    config = AssemblyConfig(
        episode_id=episode_id,
        output_dir=output_dir,
        min_comedy_score=0.0,  # Bypass gate for pipeline validation
    )
    assembler = EpisodeAssembler(config)
    result = assembler.assemble_from_brief(brief_text)

    return {
        "success": result.success,
        "error": result.error,
        "steps": result.steps_completed,
        "script_scenes": len(result.script.scenes) if result.script else 0,
        "tts_segments": len(result.tts_result.segments) if result.tts_result else 0,
        "timeline_tracks": len(result.timeline.tracks) if result.timeline else 0,
        "timeline_duration": result.timeline.duration_seconds if result.timeline else 0,
        "qc_status": result.qc_report.status.value if result.qc_report else "none",
        "state": result.state.value if result.state else "none",
        "comedy_score": result.review.comedy_score if result.review else 0,
    }


# ── Live Tests ────────────────────────────────────────────────────────────────


class TestGoldenEpisodeLive:
    """Live pipeline tests — requires real services."""

    def test_full_pipeline_assembly(self) -> None:
        """Step 1-7: Full pipeline from brief to QC pass."""
        with TemporaryDirectory() as tmpdir:
            results = _run_pipeline(GOLDEN_BRIEF, "golden-live-001", tmpdir)

            assert results["success"], f"Pipeline failed: {results['error']}"
            assert results["script_scenes"] >= 1
            assert results["tts_segments"] >= 1
            assert results["timeline_tracks"] >= 2
            assert results["timeline_duration"] > 0
            assert results["qc_status"].lower() == "pass"

    def test_script_has_arabic_dialogue(self) -> None:
        """Verify script contains Arabic dialogue."""
        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="golden-live-arabic",
                output_dir=tmpdir,
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief(GOLDEN_BRIEF)

            assert result.script is not None
            for scene in result.script.scenes:
                if scene.dialogue:
                    has_arabic = any("\u0600" <= c <= "\u06ff" for c in scene.dialogue)
                    assert has_arabic, f"Scene {scene.id} has no Arabic characters"

    def test_tts_produces_audio_files(self) -> None:
        """Verify TTS produces real audio files."""
        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="golden-live-tts",
                output_dir=tmpdir,
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief(GOLDEN_BRIEF)

            assert result.tts_result is not None
            for seg in result.tts_result.segments:
                assert seg.audio_path is not None
                audio_file = Path(seg.audio_path)
                assert audio_file.exists(), f"Audio file missing: {seg.audio_path}"
                assert audio_file.stat().st_size > 100, f"Audio file too small: {seg.audio_path}"

    def test_timeline_json_saved(self) -> None:
        """Verify timeline.json is saved to disk."""
        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="golden-live-timeline",
                output_dir=tmpdir,
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief(GOLDEN_BRIEF)

            # Find timeline.json in any subdirectory
            timeline_files = list(Path(tmpdir).rglob("timeline.json"))
            assert len(timeline_files) > 0, "No timeline.json found"
            data = json.loads(timeline_files[0].read_text(encoding="utf-8"))
            assert "tracks" in data
            assert "fps" in data
            assert "resolution" in data

    def test_ffmpeg_command_generation(self) -> None:
        """Verify FFmpeg command is properly generated."""
        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="golden-live-ffmpeg",
                output_dir=tmpdir,
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief(GOLDEN_BRIEF)

            assert result.timeline is not None
            compiler = TimelineCompiler(CompilerConfig())
            cmd = compiler.build_command(result.timeline, str(Path(tmpdir) / "output.mp4"))

            assert "ffmpeg" in cmd
            assert "-filter_complex" in cmd
            assert "libx264" in cmd
            # Audio codec present only if audio tracks exist
            if result.timeline.get_audio_tracks():
                assert "aac" in cmd

    def test_three_consecutive_runs(self) -> None:
        """3 consecutive successful runs with consistent quality."""
        import time

        for i in range(3):
            if i > 0:
                time.sleep(5)  # Avoid edge-tts rate limiting
            with TemporaryDirectory() as tmpdir:
                config = AssemblyConfig(
                    episode_id=f"golden-live-{i:03d}",
                    output_dir=tmpdir,
                    min_comedy_score=0.0,
                )
                assembler = EpisodeAssembler(config)
                result = assembler.assemble_from_brief(GOLDEN_BRIEF)
                assert result.success, f"Run {i} failed: {result.error}"
                assert result.script is not None
                assert result.tts_result is not None
                assert result.timeline is not None
                assert result.qc_report is not None

    def test_qc_passes_all_rules(self) -> None:
        """Verify QC passes all 16 rules."""
        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="golden-live-qc",
                output_dir=tmpdir,
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief(GOLDEN_BRIEF)

            assert result.qc_report is not None
            assert result.qc_report.status == QCStatus.PASS
            assert result.qc_report.blockers == []
            assert result.qc_report.errors == []

    def test_episode_state_machine(self) -> None:
        """Verify episode follows correct state transitions."""
        with TemporaryDirectory() as tmpdir:
            config = AssemblyConfig(
                episode_id="golden-live-state",
                output_dir=tmpdir,
                min_comedy_score=0.0,
            )
            assembler = EpisodeAssembler(config)
            result = assembler.assemble_from_brief(GOLDEN_BRIEF)

            assert result.state == EpisodeState.READY_TO_PUBLISH
            assert "script" in result.steps_completed
            assert "review" in result.steps_completed
            assert "tts" in result.steps_completed
            assert "timeline" in result.steps_completed
            assert "qc" in result.steps_completed

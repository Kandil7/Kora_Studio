"""Episode assembly pipeline — wires script → TTS → timeline.

Reference: docs/09-runtime-flows.md, docs/11-episode-state-machine.md
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from kora.core.logging import get_logger, log_timing
from kora.core.state_machine import EpisodeState, InvalidTransitionError, validate_transition
from kora.engines.qc import QCEngine, QCReport
from kora.engines.script import EpisodeScript, OllamaScriptEngine, ScriptReview
from kora.engines.timeline import (
    ClipType,
    Timeline,
    TimelineClip,
    TimelineTrack,
    TrackType,
)
from kora.engines.tts import (
    EdgeTTSEngine,
    TTSConfig,
    TTSProvider,
    TTSResult,
    TTSSegment,
)

logger = get_logger("assembler")


class AssemblyConfig(BaseModel):
    """Configuration for episode assembly."""

    episode_id: str
    output_dir: str = "projects/.kora/outputs"
    tts_provider: TTSProvider = TTSProvider.EDGE_TTS
    tts_speaker: str = "ar-EG-ShakirNeural"
    tts_speed: float = 1.0
    tts_cache_dir: str = "projects/.kora/tts-cache"
    fps: int = 30
    resolution: tuple[int, int] = (1920, 1080)
    min_comedy_score: float = 7.0


class AssemblyResult(BaseModel):
    """Result of episode assembly."""

    episode_id: str
    script: EpisodeScript | None = None
    tts_result: TTSResult | None = None
    timeline: Timeline | None = None
    review: ScriptReview | None = None
    qc_report: QCReport | None = None
    success: bool = False
    error: str = ""
    steps_completed: list[str] = Field(default_factory=list)
    state: EpisodeState = EpisodeState.DRAFT


class EpisodeAssembler:
    """Orchestrates the episode assembly pipeline.

    Pipeline: brief → script → comedy review → TTS → timeline
    Enforces state machine transitions and comedy gate.

    Set on_tts_progress and on_render_progress to receive real-time progress updates.
    """

    def __init__(self, config: AssemblyConfig | None = None) -> None:
        self._config = config or AssemblyConfig(episode_id="default")
        self._script_engine = OllamaScriptEngine()
        self._tts_engine = EdgeTTSEngine(cache_dir=Path(self._config.tts_cache_dir))
        self._qc_engine = QCEngine()
        self._state = EpisodeState.DRAFT
        self.on_tts_progress: callable | None = None
        self.on_render_progress: callable | None = None

    def _transition(self, target: EpisodeState) -> None:
        """Enforce state machine transition."""
        try:
            validate_transition(self._state, target)
            self._state = target
        except InvalidTransitionError as e:
            raise RuntimeError(f"Pipeline state error: {e}") from e

    def assemble_from_brief(
        self, brief_text: str, character_bibles: dict[str, str] | None = None
    ) -> AssemblyResult:
        """Run the full assembly pipeline from a brief."""
        result = AssemblyResult(episode_id=self._config.episode_id)
        bibles = character_bibles or {}

        logger.info("Starting assembly for episode %s", self._config.episode_id)

        try:
            # Step 1: Generate script
            with log_timing(logger, "script generation"):
                self._transition(EpisodeState.SCRIPTING)
                script = self._script_engine.generate_from_brief(brief_text, bibles)
                result.script = script
                result.steps_completed.append("script")

            # Step 2: Comedy review (GATE)
            with log_timing(logger, "comedy review"):
                review = self._script_engine.review_script(script)
                result.review = review
                result.steps_completed.append("review")

            # Comedy gate: reject if score too low
            if review.comedy_score < self._config.min_comedy_score:
                min_score = self._config.min_comedy_score
                result.error = f"Comedy gate rejected: {review.comedy_score} < {min_score}"
                logger.warning("Comedy gate rejected: %.1f < %.1f", review.comedy_score, min_score)
                self._transition(EpisodeState.FAILED)
                result.state = self._state
                return result

            self._transition(EpisodeState.SCRIPT_APPROVED)

            # Step 3: TTS
            with log_timing(logger, "TTS synthesis"):
                self._transition(EpisodeState.AUDIO_READY)
                tts_result = self._generate_tts(script)
                result.tts_result = tts_result
                result.steps_completed.append("tts")

            # Step 4: Build timeline
            with log_timing(logger, "timeline build"):
                self._transition(EpisodeState.VISUALS_READY)
                timeline = self._build_timeline(script, tts_result)
                result.timeline = timeline
                result.steps_completed.append("timeline")

            # Step 5: QC
            with log_timing(logger, "QC check"):
                self._transition(EpisodeState.RENDERING)
                qc_report = self._run_qc(timeline)
                result.qc_report = qc_report
                result.steps_completed.append("qc")

            self._transition(EpisodeState.QC)
            self._transition(EpisodeState.READY_TO_PUBLISH)
            result.success = True
            result.state = self._state

        except Exception as e:
            result.error = str(e)
            try:
                self._transition(EpisodeState.FAILED)
            except RuntimeError:
                self._state = EpisodeState.FAILED
            result.state = self._state

        return result

    def assemble_from_script(self, script: EpisodeScript) -> AssemblyResult:
        """Run pipeline from an existing script (skip generation)."""
        result = AssemblyResult(episode_id=self._config.episode_id)

        try:
            result.script = script
            result.steps_completed.append("script")

            # TTS
            tts_result = self._generate_tts(script)
            result.tts_result = tts_result
            result.steps_completed.append("tts")

            # Timeline
            timeline = self._build_timeline(script, tts_result)
            result.timeline = timeline
            result.steps_completed.append("timeline")

            # QC
            qc_report = self._run_qc(timeline)
            result.qc_report = qc_report
            result.steps_completed.append("qc")

            result.success = True

        except Exception as e:
            result.error = str(e)

        return result

    def _generate_tts(self, script: EpisodeScript) -> TTSResult:
        """Generate TTS for all script scenes."""
        output_dir = Path(self._config.output_dir) / script.episode_id / "audio"
        output_dir.mkdir(parents=True, exist_ok=True)

        config = TTSConfig(
            provider=self._config.tts_provider,
            speaker=self._config.tts_speaker,
            speed=self._config.tts_speed,
        )

        # Build segments from script
        segments = []
        for i, scene in enumerate(script.scenes):
            if scene.dialogue:
                segments.append(
                    TTSSegment(
                        id=f"scene_{i + 1:03d}",
                        text=scene.dialogue,
                        duration_estimate=scene.duration_estimate or 5.0,
                    )
                )

        if not segments:
            # Use full text if no scenes
            full_text = script.full_text
            if full_text:
                segments.append(TTSSegment(id="full", text=full_text, duration_estimate=10.0))

        if not segments:
            return TTSResult(episode_id=script.episode_id)

        return self._tts_engine.synthesize_batch(
            segments, config, output_dir, progress_callback=self.on_tts_progress
        )

    def _build_timeline(self, script: EpisodeScript, tts: TTSResult) -> Timeline:
        """Build a timeline from script + TTS results."""
        fps = self._config.fps
        w, h = self._config.resolution

        # Video track: one clip per scene
        video_clips = []
        frame_offset = 0
        for i, scene in enumerate(script.scenes):
            duration_sec = scene.duration_estimate or 5.0
            duration_frames = int(duration_sec * fps)
            video_clips.append(
                TimelineClip(
                    id=f"vid_{i + 1:03d}",
                    type=ClipType.IMAGE,
                    start_frame=frame_offset,
                    duration_frames=duration_frames,
                )
            )
            frame_offset += duration_frames

        # Audio track: one clip per TTS segment
        audio_clips = []
        frame_offset = 0
        for seg in tts.segments:
            duration_sec = seg.duration_estimate or 5.0
            duration_frames = int(duration_sec * fps)
            audio_clips.append(
                TimelineClip(
                    id=f"aud_{seg.id}",
                    type=ClipType.TTS,
                    source_asset_id=seg.id,
                    source_path=seg.audio_path,
                    start_frame=frame_offset,
                    duration_frames=duration_frames,
                )
            )
            frame_offset += duration_frames

        tracks = [
            TimelineTrack(
                id="video_main", type=TrackType.VIDEO, name="Main video", clips=video_clips
            ),
            TimelineTrack(
                id="audio_dialogue", type=TrackType.AUDIO, name="Dialogue", clips=audio_clips
            ),
        ]

        timeline = Timeline(
            episode_id=script.episode_id,
            fps=fps,
            resolution=(w, h),
            tracks=tracks,
        )
        timeline.calculate_duration()

        # Save timeline JSON to disk for downstream rendering
        timeline_dir = Path(self._config.output_dir) / script.episode_id
        timeline_dir.mkdir(parents=True, exist_ok=True)
        timeline_file = timeline_dir / "timeline.json"
        timeline_file.write_text(timeline.model_dump_json(indent=2), encoding="utf-8")

        return timeline

    def _run_qc(self, timeline: Timeline) -> QCReport:
        """Run QC checks on the timeline."""
        timeline_data = {
            "tracks": [{"id": t.id} for t in timeline.tracks],
            "fps": timeline.fps,
            "resolution": list(timeline.resolution),
        }
        return self._qc_engine.check_timeline(timeline_data)

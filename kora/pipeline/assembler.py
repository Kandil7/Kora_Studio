"""Episode assembly pipeline — wires script → TTS → video → timeline.

Reference: docs/09-runtime-flows.md, docs/11-episode-state-machine.md
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from kora.core.logging import get_logger, log_timing
from kora.core.state_machine import EpisodeState, InvalidTransitionError, validate_transition
from kora.core.world_bible import VoiceBible
from kora.engines.compiler import CompilerConfig, CompilerResult, TimelineCompiler
from kora.engines.frame_interpolation import FrameInterpolationEngine, InterpolationRequest
from kora.engines.qc import QCEngine, QCReport
from kora.engines.script import EpisodeScript, OllamaScriptEngine, ScriptReview, Shot, VisualMethod
from kora.engines.subtitle import SubtitleGenerator
from kora.engines.timeline import (
    ClipType,
    Timeline,
    TimelineClip,
    TimelineTrack,
    TrackType,
)
from kora.engines.tts import (
    EdgeTTSEngine,
    NamaaTTSEngine,
    TTSConfig,
    TTSProvider,
    TTSResult,
    TTSSegment,
)
from kora.engines.upscaler import UpscaleMode, UpscalerEngine, UpscaleRequest
from kora.engines.wan_video import (
    VideoGenConfig,
    VideoGenMode,
    VideoGenProvider,
    VideoGenRequest,
    VideoGenResult,
    WanVideoEngine,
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
    fps: int = 24  # Match MANIFEST production policy
    resolution: tuple[int, int] = (832, 480)  # Generate at 832x480, upscale later
    render_resolution: tuple[int, int] = (1920, 1080)  # Final output resolution
    min_comedy_score: float = 7.0
    voice_dir: str = "projects/.kora/voices"
    use_namaa_when_available: bool = True
    tts_model_cache_dir: str = "D:/AI/models/namaa-tts"
    enable_video_generation: bool = False
    video_gen_provider: VideoGenProvider = VideoGenProvider.COMFYUI
    video_gen_model: str = "wan2.2-ti2v-5b-q8"
    video_gen_width: int = 832
    video_gen_height: int = 480
    video_gen_frames: int = 81
    video_gen_fps: int = 24  # Match MANIFEST
    video_gen_steps: int = 20
    video_gen_cfg_scale: float = 7.0
    # Post-processing
    enable_frame_interpolation: bool = False
    interpolation_multiplier: int = 2  # 2x = 24fps -> 48fps
    enable_upscaling: bool = False
    enable_transitions: bool = True
    enable_nvenc: bool = True  # Use GPU encoding when available

    @classmethod
    def from_manifest(cls, episode_id: str, **overrides) -> AssemblyConfig:
        """Load config from workflows/MANIFEST.yaml production policies."""
        import yaml

        manifest_path = Path("workflows/MANIFEST.yaml")
        policies = {}
        if manifest_path.exists():
            with open(manifest_path, encoding="utf-8") as f:
                data = yaml.safe_load(f)
            policies = data.get("production_policy", {})

        config = cls(
            episode_id=episode_id,
            fps=policies.get("fps", 24),
            enable_nvenc=True,
            **overrides,
        )
        return config


class AssemblyResult(BaseModel):
    """Result of episode assembly."""

    episode_id: str
    script: EpisodeScript | None = None
    tts_result: TTSResult | None = None
    video_results: list[VideoGenResult] = Field(default_factory=list)
    timeline: Timeline | None = None
    review: ScriptReview | None = None
    qc_report: QCReport | None = None
    success: bool = False
    error: str = ""
    steps_completed: list[str] = Field(default_factory=list)
    state: EpisodeState = EpisodeState.DRAFT


class EpisodeAssembler:
    """Orchestrates the episode assembly pipeline.

    Pipeline: brief → script → comedy review → TTS → video → timeline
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
        self.on_video_progress: callable | None = None

        # Initialize video engine if enabled
        self._video_engine = None
        if self._config.enable_video_generation:
            video_config = VideoGenConfig(
                provider=self._config.video_gen_provider,
                model_path=self._config.video_gen_model,
                output_dir=self._config.output_dir,
                default_width=self._config.video_gen_width,
                default_height=self._config.video_gen_height,
                default_frames=self._config.video_gen_frames,
                default_fps=self._config.video_gen_fps,
                default_steps=self._config.video_gen_steps,
            )
            self._video_engine = WanVideoEngine(config=video_config)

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

            # Step 4: Generate video clips (if enabled)
            if self._video_engine and self._config.enable_video_generation:
                with log_timing(logger, "video generation"):
                    video_results = self._generate_videos(script)
                    result.video_results = video_results
                    result.steps_completed.append("video")

            # Step 5: Build timeline
            with log_timing(logger, "timeline build"):
                self._transition(EpisodeState.VISUALS_READY)
                timeline = self._build_timeline(script, tts_result, result.video_results)
                result.timeline = timeline
                result.steps_completed.append("timeline")

            # Step 6: QC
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

            # Generate video clips (if enabled)
            if self._video_engine and self._config.enable_video_generation:
                video_results = self._generate_videos(script)
                result.video_results = video_results
                result.steps_completed.append("video")

            # Timeline
            timeline = self._build_timeline(script, tts_result, result.video_results)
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
        """Generate TTS for all script scenes.

        Per-scene routing: when a scene's first character has a voice reference
        in voice_dir, that scene is synthesized via NamaaTTSEngine (voice
        cloning). Otherwise it falls back to the configured tts_provider
        (default: edge-tts).
        """
        output_dir = Path(self._config.output_dir) / script.episode_id / "audio"
        output_dir.mkdir(parents=True, exist_ok=True)

        # Voice bible for resolving character_id → voice_reference path
        voice_bible = VoiceBible(Path(self._config.voice_dir))

        # Build segments with per-scene voice_reference resolution
        segments: list[TTSSegment] = []
        for i, scene in enumerate(script.scenes):
            if not scene.dialogue:
                continue
            voice_ref: str | None = None
            if scene.characters and self._config.use_namaa_when_available:
                # Use the first character's voice for the scene's dialogue
                voice_ref = voice_bible.get_reference(scene.characters[0])
            segments.append(
                TTSSegment(
                    id=f"scene_{i + 1:03d}",
                    text=scene.dialogue,
                    duration_estimate=scene.duration_estimate or 5.0,
                    voice_reference=voice_ref,
                )
            )

        if not segments:
            full_text = script.full_text
            if full_text:
                segments.append(TTSSegment(id="full", text=full_text, duration_estimate=10.0))

        if not segments:
            return TTSResult(episode_id=script.episode_id)

        # Split segments by voice-clone vs fallback
        cloned = [s for s in segments if s.voice_reference]
        fallback = [s for s in segments if not s.voice_reference]

        results: list[TTSSegment] = []

        # Cloned segments → NamaaTTSEngine (lazy-loaded)
        if cloned:
            try:
                namaa_engine = NamaaTTSEngine(
                    cache_dir=Path(self._config.tts_cache_dir),
                    device="cuda",
                )
                namaa_cfg = TTSConfig(
                    provider=TTSProvider.NAMAA,
                    model_cache_dir=self._config.tts_model_cache_dir,
                )
                namaa_result = namaa_engine.synthesize_batch(
                    cloned,
                    namaa_cfg,
                    output_dir,
                    progress_callback=self.on_tts_progress,
                )
                results.extend(namaa_result.segments)
            except Exception as e:
                logger.warning("NamaaTTSEngine failed (%s); falling back to edge-tts", e)
                # On failure, cloned segments fall through to fallback
                fallback = segments

        # Fallback segments → configured provider (default edge-tts)
        if fallback:
            cfg = TTSConfig(
                provider=self._config.tts_provider,
                speaker=self._config.tts_speaker,
                speed=self._config.tts_speed,
            )
            engine = EdgeTTSEngine(cache_dir=Path(self._config.tts_cache_dir))
            fb_result = engine.synthesize_batch(
                fallback,
                cfg,
                output_dir,
                progress_callback=self.on_tts_progress,
            )
            results.extend(fb_result.segments)

        # Preserve original scene order in the output
        results.sort(key=lambda s: int(s.id.split("_")[-1]) if s.id.startswith("scene_") else 0)

        return TTSResult(
            episode_id=script.episode_id,
            segments=results,
            total_duration=sum(s.duration_estimate for s in segments),
            output_dir=str(output_dir),
            provider=self._config.tts_provider,
        )

    def _generate_videos(self, script: EpisodeScript) -> list[VideoGenResult]:
        """Generate video clips for all script scenes using Wan 2.2.

        Shot-aware routing:
        - STILL_PLUS_CAMERA: generate still image (via visual engine), no video
        - WAN_I2V: generate 2-3s I2V clip from keyframe
        - LIP_SYNC: generate audio-driven lip-sync clip (needs audio first)
        - OVERLAY: static overlay, no video generation needed

        For scenes without shots, falls back to T2V for backward compatibility.
        """
        if not self._video_engine:
            return []

        output_dir = Path(self._config.output_dir) / script.episode_id / "video"
        output_dir.mkdir(parents=True, exist_ok=True)

        requests = []
        for i, scene in enumerate(script.scenes):
            if scene.shots:
                # Shot-aware: process each shot individually
                for shot in scene.shots:
                    if shot.visual_method == VisualMethod.WAN_I2V:
                        motion_prompt = self._build_motion_prompt(shot)
                        requests.append(
                            VideoGenRequest(
                                id=shot.id,
                                prompt=motion_prompt,
                                mode=VideoGenMode.IMAGE_TO_VIDEO,
                                input_image=shot.asset_refs[0] if shot.asset_refs else None,
                                width=self._config.video_gen_width,
                                height=self._config.video_gen_height,
                                num_frames=self._config.video_gen_frames,
                                fps=self._config.video_gen_fps,
                                num_inference_steps=self._config.video_gen_steps,
                                cfg_scale=self._config.video_gen_cfg_scale,
                                seed=shot.seed or 42,
                            )
                        )
                    # STILL_PLUS_CAMERA, OVERLAY: handled by visual engine, skip here
                    # LIP_SYNC: needs audio-first pipeline, skip in video gen
            else:
                # Fallback: generate T2V for entire scene (legacy mode)
                prompt_parts = []
                if scene.description:
                    prompt_parts.append(scene.description)
                if scene.dialogue:
                    prompt_parts.append(f"Characters speaking: {scene.dialogue[:100]}")
                prompt = ", ".join(prompt_parts) if prompt_parts else f"Scene {i + 1}"
                styled_prompt = f"Egyptian comedy, warm lighting, cartoon style: {prompt}"

                requests.append(
                    VideoGenRequest(
                        id=f"scene_{i + 1:03d}",
                        prompt=styled_prompt,
                        mode=VideoGenMode.TEXT_TO_VIDEO,
                        width=self._config.video_gen_width,
                        height=self._config.video_gen_height,
                        num_frames=self._config.video_gen_frames,
                        fps=self._config.video_gen_fps,
                        num_inference_steps=self._config.video_gen_steps,
                        cfg_scale=self._config.video_gen_cfg_scale,
                    )
                )

        # Generate videos with progress callback
        results = []
        for i, request in enumerate(requests):
            if self.on_video_progress:
                self.on_video_progress(i / len(requests))

            result = self._video_engine.generate_video(request)
            results.append(result)

            if not result.success:
                logger.warning("Video generation failed for %s: %s", request.id, result.error)

        if self.on_video_progress:
            self.on_video_progress(1.0)

        return results

    def _build_motion_prompt(self, shot: Shot) -> str:
        """Build a motion prompt for I2V generation from a shot definition.

        The motion prompt should describe MOVEMENT, not character identity.
        Character identity comes from the input image (keyframe).
        """
        parts = []

        # Camera motion
        if shot.camera and shot.camera != "static":
            parts.append(f"{shot.camera} camera movement")

        # Expression-based motion
        if shot.expression:
            for char, expr in shot.expression.items():
                if expr == "angry":
                    parts.append("subtle frustrated hand gesture")
                elif expr == "shocked":
                    parts.append("slight head pull back, eyes widen")
                elif expr == "happy":
                    parts.append("subtle smile, slight head nod")
                elif expr == "nervous":
                    parts.append("slight fidget, looking sideways")
                elif expr == "confident":
                    parts.append("steady gaze, subtle chin raise")

        # Add stability constraints
        parts.extend(
            [
                "stable character identity",
                "stable outfit and appearance",
                "static background",
                "subtle blinking",
                "no scene changes",
                "no new people",
                "no camera cuts",
                "no text",
            ]
        )

        return ", ".join(parts) if parts else "subtle natural blink, slight head movement"

    def _build_timeline(
        self,
        script: EpisodeScript,
        tts: TTSResult,
        video_results: list[VideoGenResult] | None = None,
    ) -> Timeline:
        """Build a timeline from script + TTS results + optional video clips.

        Shot-aware: when scenes have shots, uses shot-level asset resolution.
        When scenes don't have shots, falls back to scene-level (legacy mode).
        """
        fps = self._config.fps
        w, h = self._config.resolution

        # Build a map of successful video results by ID
        video_map = {}
        if video_results:
            for vr in video_results:
                if vr.success and vr.output_path:
                    video_map[vr.request_id] = vr

        # Video track: one clip per shot (or per scene if no shots)
        video_clips = []
        frame_offset = 0

        for i, scene in enumerate(script.scenes):
            if scene.shots:
                # Shot-aware timeline construction
                for shot in scene.shots:
                    duration_frames = int(shot.duration_seconds * fps)
                    scene_id = f"scene_{i + 1:03d}"

                    # Use video clip if generated, otherwise static placeholder
                    if shot.id in video_map:
                        vr = video_map[shot.id]
                        video_clips.append(
                            TimelineClip(
                                id=f"vid_{shot.id}",
                                type=ClipType.VIDEO,
                                source_path=vr.output_path,
                                start_frame=frame_offset,
                                duration_frames=duration_frames,
                            )
                        )
                    elif shot.asset_refs:
                        # Use first asset reference as static image
                        video_clips.append(
                            TimelineClip(
                                id=f"vid_{shot.id}",
                                type=ClipType.IMAGE,
                                source_path=shot.asset_refs[0],
                                start_frame=frame_offset,
                                duration_frames=duration_frames,
                            )
                        )
                    else:
                        # Placeholder
                        video_clips.append(
                            TimelineClip(
                                id=f"vid_{shot.id}",
                                type=ClipType.IMAGE,
                                start_frame=frame_offset,
                                duration_frames=duration_frames,
                            )
                        )
                    frame_offset += duration_frames
            else:
                # Legacy: scene-level timeline (no shots)
                duration_sec = scene.duration_estimate or 5.0
                duration_frames = int(duration_sec * fps)
                scene_id = f"scene_{i + 1:03d}"

                if scene_id in video_map:
                    vr = video_map[scene_id]
                    video_clips.append(
                        TimelineClip(
                            id=f"vid_{i + 1:03d}",
                            type=ClipType.VIDEO,
                            source_path=vr.output_path,
                            start_frame=frame_offset,
                            duration_frames=duration_frames,
                        )
                    )
                else:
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

    def render(
        self,
        script: EpisodeScript,
        tts: TTSResult,
        video_results: list[VideoGenResult] | None = None,
        output_path: str | None = None,
    ) -> CompilerResult:
        """Build timeline, generate subtitles, compile, and post-process.

        Full pipeline: timeline -> subtitles -> FFmpeg render -> upscale -> output
        """
        timeline = self._build_timeline(script, tts, video_results)

        # Generate subtitles
        subtitle_gen = SubtitleGenerator()
        sub_output_dir = Path(self._config.output_dir) / script.episode_id
        sub_output_dir.mkdir(parents=True, exist_ok=True)
        sub_track = subtitle_gen.generate_from_script(
            script=script,
            tts_result=tts,
        )

        # Export subtitle file
        subtitle_path = None
        if sub_track.subtitles:
            subtitle_path = sub_output_dir / f"{script.episode_id}.ass"
            subtitle_gen.save_ass(sub_track, subtitle_path)

        # Compile at generate resolution
        if not output_path:
            output_path = str(sub_output_dir / f"{script.episode_id}.mp4")

        compiler_config = CompilerConfig(
            fps=self._config.fps,
            resolution=self._config.resolution,
            use_gpu=self._config.enable_nvenc,
        )
        compiler = TimelineCompiler(config=compiler_config)
        result = compiler.compile(timeline, output_path, subtitle_path=subtitle_path)

        if self.on_render_progress:
            self.on_render_progress(0.5 if result.success else 0.0)

        if not result.success:
            return result

        # Post-processing: upscale if enabled
        if self._config.enable_upscaling:
            output_path = self._post_upscale(output_path, sub_output_dir, script.episode_id)

        # Post-processing: frame interpolation if enabled
        if self._config.enable_frame_interpolation:
            output_path = self._post_interpolate(output_path, sub_output_dir, script.episode_id)

        if self.on_render_progress:
            self.on_render_progress(1.0)

        return result

    def _post_upscale(self, input_path: str, output_dir: Path, episode_id: str) -> str:
        """Upscale video from generate resolution to render resolution."""
        tw, th = self._config.render_resolution
        output_path = str(output_dir / f"{episode_id}_upscaled.mp4")

        upscaler = UpscalerEngine()
        result = upscaler.upscale(
            UpscaleRequest(
                input_path=input_path,
                output_path=output_path,
                target_resolution=(tw, th),
                mode=UpscaleMode.LANCZOS,
            )
        )

        if result.success:
            logger.info("Upscaled %s to %dx%d", episode_id, tw, th)
            return output_path
        else:
            logger.warning("Upscale failed: %s, using original", result.error)
            return input_path

    def _post_interpolate(self, input_path: str, output_dir: Path, episode_id: str) -> str:
        """Interpolate frames for smoother playback."""
        output_path = str(output_dir / f"{episode_id}_interp.mp4")

        interpolator = FrameInterpolationEngine()
        result = interpolator.interpolate(
            InterpolationRequest(
                input_path=input_path,
                output_path=output_path,
                multiplier=self._config.interpolation_multiplier,
            )
        )

        if result.success:
            logger.info(
                "Interpolated %s: %dfps -> %dfps", episode_id, result.input_fps, result.output_fps
            )
            return output_path
        else:
            logger.warning("Interpolation failed: %s, using original", result.error)
            return input_path

    def _run_qc(self, timeline: Timeline) -> QCReport:
        """Run QC checks on the timeline."""
        timeline_data = {
            "tracks": [{"id": t.id} for t in timeline.tracks],
            "fps": timeline.fps,
            "resolution": list(timeline.resolution),
        }
        return self._qc_engine.check_timeline(timeline_data)

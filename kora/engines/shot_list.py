"""Shot-list generator — converts scripts to production shot lists.

Plan Sections 4.1, 4.2, 6.1: Script-to-shotlist, shot-to-ComfyUI prompts,
asset-generation decision.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from kora.engines.script import EpisodeScript, Shot, ShotType, VisualMethod


class VisualMethodDecision(StrEnum):
    """Methods for generating visual assets (Plan Section 6.1)."""

    STILL_PLUS_CAMERA = "still_motion"
    IP_ADAPTER_KEYFRAME = "ip_adapter"
    PULID_MASTER = "pulid"
    WAN_I2V = "wan_i2v"
    LIP_SYNC = "lip_sync"
    WAN_ANIMATE = "wan_animate"


class ShotListRequest(BaseModel):
    """Input for shot-list generation."""

    script: EpisodeScript
    max_wan_clips: int = 5
    max_locations: int = 5
    target_resolution: str = "832x480"
    gpu_vram_gb: int = 16


class AssetDecisionRequest(BaseModel):
    """Input for asset-generation method decision (Plan 6.1)."""

    shot_description: str = ""
    has_speech: bool = False
    needs_motion: bool = False
    character_count: int = 1
    available_assets: list[str] = Field(default_factory=list)
    gpu_vram_gb: int = 16


class AssetDecision(BaseModel):
    """Decision for how to generate a visual asset."""

    method: VisualMethodDecision
    reason: str
    required_extensions: list[str] = Field(default_factory=list)
    resolution: str = "832x480"
    target_seconds: float = 0.0
    vram_risk: str = "low"  # low, medium, high
    rollback_plan: str = ""


class ShotListResult(BaseModel):
    """Generated shot list with metadata."""

    episode_id: str
    shots: list[Shot] = Field(default_factory=list)
    required_character_assets: list[str] = Field(default_factory=list)
    required_background_assets: list[str] = Field(default_factory=list)
    required_audio_files: list[str] = Field(default_factory=list)
    required_overlays: list[str] = Field(default_factory=list)
    estimated_hours_by_stage: dict[str, float] = Field(default_factory=dict)
    risks: list[str] = Field(default_factory=list)
    simplifications: list[str] = Field(default_factory=list)

    @property
    def total_duration(self) -> float:
        return sum(s.duration_seconds for s in self.shots)

    @property
    def wan_clip_count(self) -> int:
        return sum(1 for s in self.shots if s.visual_method == VisualMethod.WAN_I2V)

    @property
    def lip_sync_count(self) -> int:
        return sum(1 for s in self.shots if s.visual_method == VisualMethod.LIP_SYNC)


class ShotListGenerator:
    """Generates production shot lists from scripts.

    Converts an EpisodeScript into a list of Shot objects with visual method
    assignments, timing, and ComfyUI workflow references.
    """

    def __init__(self, max_wan_clips: int = 5, max_locations: int = 5) -> None:
        self._max_wan_clips = max_wan_clips
        self._max_locations = max_locations

    def generate(self, request: ShotListRequest) -> ShotListResult:
        """Generate shot list from script."""
        script = request.script
        result = ShotListResult(episode_id=script.episode_id)

        wan_budget = request.max_wan_clips
        shot_counter = 0

        for scene_idx, scene in enumerate(script.scenes):
            scene_shots = self._generate_scene_shots(
                scene, scene_idx, script.episode_id, wan_budget
            )
            shot_counter += len(scene_shots)
            wan_used = sum(1 for s in scene_shots if s.visual_method == VisualMethod.WAN_I2V)
            wan_budget = max(0, wan_budget - wan_used)
            result.shots.extend(scene_shots)

        # Collect required assets
        result.required_character_assets = self._collect_character_assets(result.shots)
        result.required_background_assets = self._collect_background_assets(result.shots)
        result.required_audio_files = self._collect_audio_files(result.shots)
        result.required_overlays = self._collect_overlays(result.shots)

        # Estimate production time
        result.estimated_hours_by_stage = self._estimate_hours(result.shots)

        # Identify risks
        result.risks = self._identify_risks(result.shots, request)
        result.simplifications = self._suggest_simplifications(result.shots, request)

        return result

    def _generate_scene_shots(
        self, scene: Any, scene_idx: int, episode_id: str, wan_budget: int
    ) -> list[Shot]:
        """Generate shots for a single scene."""
        shots: list[Shot] = []
        scene_id = f"{episode_id}_s{scene_idx + 1:02d}"

        # Establishing shot for the scene
        establishing = Shot(
            id=f"{scene_id}_shot01",
            beat="establishing",
            duration_seconds=2.0,
            shot_type=ShotType.ESTABLISHING,
            visual_method=VisualMethod.STILL_PLUS_CAMERA,
            location=scene.visual_notes or "stadium",
            characters=scene.characters,
            camera="slow push in",
            subtitle_safe_area="bottom_22_percent",
        )
        shots.append(establishing)

        # Dialogue shots — one per speaking character
        if scene.dialogue:
            dialogue_lines = self._split_dialogue(scene.dialogue)
            for line_idx, line in enumerate(dialogue_lines):
                shot_id = f"{scene_id}_shot{line_idx + 2:02d}"
                speaker = line.get("speaker", scene.characters[0] if scene.characters else "")
                text = line.get("text", "")

                # Decide visual method
                has_speech = bool(text)
                method = self._decide_visual_method(
                    has_speech=has_speech,
                    wan_budget_remaining=wan_budget > 0,
                    shot_type="dialogue",
                )

                shot = Shot(
                    id=shot_id,
                    beat="dialogue",
                    duration_seconds=line.get("duration", 4.0),
                    shot_type=ShotType.MEDIUM_CLOSE_UP,
                    visual_method=method,
                    location=scene.visual_notes or "stadium",
                    characters=[speaker] if speaker else scene.characters,
                    expression={speaker: "speaking"} if speaker else {},
                    camera="static",
                    dialogue={
                        "speaker": speaker,
                        "text": text,
                        "line_id": f"{scene_id}_line{line_idx + 1:02d}",
                    },
                    subtitle_safe_area="bottom_22_percent",
                )
                shots.append(shot)

        # Reaction shot at end of scene
        if scene.characters:
            reaction = Shot(
                id=f"{scene_id}_shot{len(shots) + 2:02d}",
                beat="reaction",
                duration_seconds=2.0,
                shot_type=ShotType.REACTION,
                visual_method=VisualMethod.STILL_PLUS_CAMERA,
                location=scene.visual_notes or "stadium",
                characters=scene.characters[:1],
                camera="static",
                subtitle_safe_area="bottom_22_percent",
            )
            shots.append(reaction)

        return shots

    def _split_dialogue(self, dialogue: str) -> list[dict[str, Any]]:
        """Split dialogue text into individual lines."""
        lines = []
        for part in dialogue.split("\n"):
            part = part.strip()
            if not part:
                continue
            if ":" in part:
                speaker, text = part.split(":", 1)
                lines.append(
                    {
                        "speaker": speaker.strip().lower(),
                        "text": text.strip(),
                        "duration": max(2.0, min(6.0, len(text) * 0.15)),
                    }
                )
            else:
                lines.append(
                    {
                        "speaker": "",
                        "text": part,
                        "duration": max(2.0, min(6.0, len(part) * 0.15)),
                    }
                )
        return lines

    def _decide_visual_method(
        self,
        has_speech: bool,
        wan_budget_remaining: bool,
        shot_type: str = "dialogue",
    ) -> VisualMethod:
        """Decide visual method for a shot."""
        if has_speech and shot_type == "dialogue":
            return VisualMethod.LIP_SYNC
        if wan_budget_remaining and shot_type == "reaction":
            return VisualMethod.WAN_I2V
        return VisualMethod.STILL_PLUS_CAMERA

    def _collect_character_assets(self, shots: list[Shot]) -> list[str]:
        chars = set()
        for shot in shots:
            chars.update(shot.characters)
        return sorted(chars)

    def _collect_background_assets(self, shots: list[Shot]) -> list[str]:
        locs = set()
        for shot in shots:
            if shot.location:
                locs.add(shot.location)
        return sorted(locs)

    def _collect_audio_files(self, shots: list[Shot]) -> list[str]:
        files = []
        for shot in shots:
            if shot.dialogue and shot.dialogue.get("line_id"):
                files.append(f"{shot.dialogue['line_id']}.wav")
        return files

    def _collect_overlays(self, shots: list[Shot]) -> list[str]:
        overlays = []
        for shot in shots:
            if shot.visual_method == VisualMethod.OVERLAY:
                overlays.append(shot.id)
        return overlays

    def _estimate_hours(self, shots: list[Shot]) -> dict[str, float]:
        still_count = sum(1 for s in shots if s.visual_method == VisualMethod.STILL_PLUS_CAMERA)
        wan_count = sum(1 for s in shots if s.visual_method == VisualMethod.WAN_I2V)
        lip_count = sum(1 for s in shots if s.visual_method == VisualMethod.LIP_SYNC)
        return {
            "keyframe_generation": still_count * 0.5 + wan_count * 1.0,
            "wan_rendering": wan_count * 2.0,
            "lip_sync_rendering": lip_count * 3.0,
            "compositing": len(shots) * 0.25,
            "qc": len(shots) * 0.1,
        }

    def _identify_risks(self, shots: list[Shot], request: ShotListRequest) -> list[str]:
        risks = []
        if self.wan_clip_count(shots) > request.max_wan_clips:
            risks.append(
                f"Wan clip count ({self.wan_clip_count(shots)}) exceeds budget ({request.max_wan_clips})"
            )
        if len(shots) > 30:
            risks.append(f"Shot count ({len(shots)}) is high — consider reducing scenes")
        return risks

    def _suggest_simplifications(self, shots: list[Shot], request: ShotListRequest) -> list[str]:
        simplifications = []
        if self.wan_clip_count(shots) > request.max_wan_clips:
            simplifications.append("Convert some Wan clips to still+camera motion")
        if self.lip_sync_count(shots) > 10:
            simplifications.append("Reduce lip-sync clips — use off-screen audio for some lines")
        return simplifications

    @staticmethod
    def wan_clip_count(shots: list[Shot]) -> int:
        return sum(1 for s in shots if s.visual_method == VisualMethod.WAN_I2V)

    @staticmethod
    def lip_sync_count(shots: list[Shot]) -> int:
        return sum(1 for s in shots if s.visual_method == VisualMethod.LIP_SYNC)


class VisualPromptGenerator:
    """Generates ComfyUI-ready prompts from shot data (Plan Section 4.2)."""

    GLOBAL_STYLE = (
        "premium stylized 2D Arabic football motion comic, "
        "clean bold line art, semi-stylized, cinematic sports-broadcast lighting, "
        "deep navy antique gold ivory grass-green accents, "
        "no real club logos, no readable text, no watermarks, no celebrities"
    )

    def generate_shot_prompt(
        self,
        shot: Shot,
        character_bible: str = "",
        location_bible: str = "",
    ) -> dict[str, Any]:
        """Generate positive/negative prompts for a shot."""
        # Build positive prompt
        parts = [self.GLOBAL_STYLE]

        if shot.characters:
            parts.append(", ".join(shot.characters))

        if shot.expression:
            exprs = [f"{c} {e}" for c, e in shot.expression.items()]
            parts.append(", ".join(exprs))

        if shot.location:
            parts.append(f"in {shot.location}")

        if shot.camera and shot.camera != "static":
            parts.append(f"{shot.camera} camera")

        positive = ", ".join(parts)

        negative = (
            "real club logos, real player likenesses, readable text, "
            "watermarks, photorealistic, 3D render, anime style, "
            "extra limbs, deformed faces, blurry, low quality"
        )

        # Determine reference priority
        ref_priority = "face" if shot.characters else "location"

        # Determine control method
        control_method = "none"
        if shot.visual_method == VisualMethod.LIP_SYNC:
            control_method = "audio-driven talking head"
        elif shot.visual_method == VisualMethod.WAN_I2V:
            control_method = "IP-Adapter"

        # File name
        char_or_loc = "_".join(shot.characters) if shot.characters else shot.location
        filename = f"{shot.id}_{char_or_loc}_v01.png"

        return {
            "positive_prompt": positive,
            "negative_prompt": negative,
            "reference_priority": ref_priority,
            "aspect_ratio": "16:9"
            if shot.shot_type in (ShotType.ESTABLISHING, ShotType.WIDE)
            else "1:1",
            "control_method": control_method,
            "output_type": (
                "still"
                if shot.visual_method == VisualMethod.STILL_PLUS_CAMERA
                else "lip_sync_source"
                if shot.visual_method == VisualMethod.LIP_SYNC
                else "wan_i2v_source"
            ),
            "filename": filename,
        }


class AssetGenerationDecider:
    """Decides how to generate visual assets (Plan Section 6.1)."""

    def decide(self, request: AssetDecisionRequest) -> AssetDecision:
        """Choose the least expensive reliable method."""
        if not request.needs_motion and not request.has_speech:
            return AssetDecision(
                method=VisualMethodDecision.STILL_PLUS_CAMERA,
                reason="Static shot — still + editor camera motion is sufficient",
                required_extensions=[],
                resolution="1024x1024",
                vram_risk="low",
                rollback_plan="None needed — no GPU generation",
            )

        if request.has_speech and request.character_count == 1:
            return AssetDecision(
                method=VisualMethodDecision.LIP_SYNC,
                reason="Single speaker — audio-driven lip-sync",
                required_extensions=["ComfyUI-audio-driven-talking-head"],
                resolution="512x512",
                target_seconds=4.0,
                vram_risk="medium",
                rollback_plan="Fall back to still + subtitle overlay",
            )

        if request.needs_motion and request.character_count <= 2:
            return AssetDecision(
                method=VisualMethodDecision.WAN_I2V,
                reason="Short motion clip — Wan 2.2 I2V",
                required_extensions=["ComfyUI-Wan2.2"],
                resolution="832x480",
                target_seconds=2.0,
                vram_risk="medium",
                rollback_plan="Fall back to still + camera motion",
            )

        # Default: still + camera
        return AssetDecision(
            method=VisualMethodDecision.STILL_PLUS_CAMERA,
            reason="Complex scene — still + camera motion is safest",
            required_extensions=[],
            resolution="1024x1024",
            vram_risk="low",
            rollback_plan="None needed",
        )

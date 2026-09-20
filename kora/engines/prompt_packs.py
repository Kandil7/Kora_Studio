"""Prompt Packs — organized prompt collections, launch checklist.

Plan Sections 13.1, 13.2: Prompt packs by stage, pre-flight checklist.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class PromptStage(StrEnum):
    """Production stages for prompt organization."""

    SCRIPT = "script"
    KEYFRAME = "keyframe"
    EXPRESSION = "expression"
    SCENE = "scene"
    LIP_SYNC = "lip_sync"
    WAN = "wan"
    AUDIO = "audio"
    COMPOSITING = "compositing"
    QC = "qc"
    PUBLISHING = "publishing"


class ChecklistStatus(StrEnum):
    """Checklist item status."""

    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


class PromptEntry(BaseModel):
    """A single prompt in a pack."""

    prompt_id: str
    stage: PromptStage
    name: str
    template: str
    variables: list[str] = Field(default_factory=list)
    negative: str = ""
    description: str = ""
    priority: int = 0  # 0=low, 1=medium, 2=high


class PromptPack(BaseModel):
    """A collection of prompts for a production stage."""

    pack_id: str
    stage: PromptStage
    name: str
    description: str = ""
    prompts: list[PromptEntry] = Field(default_factory=list)
    version: str = "1.0"

    @property
    def prompt_count(self) -> int:
        return len(self.prompts)


class ChecklistItem(BaseModel):
    """A single checklist item."""

    item_id: str
    stage: PromptStage
    name: str
    description: str = ""
    status: ChecklistStatus = ChecklistStatus.PENDING
    required: bool = True
    notes: str = ""


class LaunchChecklist(BaseModel):
    """Pre-flight checklist for episode launch."""

    episode_id: str
    items: list[ChecklistItem] = Field(default_factory=list)
    approved: bool = False
    approved_by: str = ""
    approved_at: str = ""

    @property
    def total_items(self) -> int:
        return len(self.items)

    @property
    def passed_items(self) -> int:
        return sum(1 for i in self.items if i.status == ChecklistStatus.PASSED)

    @property
    def failed_items(self) -> int:
        return sum(1 for i in self.items if i.status == ChecklistStatus.FAILED)

    @property
    def completion_pct(self) -> float:
        if self.total_items == 0:
            return 0.0
        return round(self.passed_items / self.total_items * 100, 1)

    @property
    def all_required_passed(self) -> bool:
        required = [i for i in self.items if i.required]
        return all(i.status == ChecklistStatus.PASSED for i in required)


class PromptPackRegistry:
    """Registry for prompt packs."""

    def __init__(self) -> None:
        self._packs: dict[str, PromptPack] = {}

    def register(self, pack: PromptPack) -> None:
        self._packs[pack.pack_id] = pack

    def get(self, pack_id: str) -> PromptPack | None:
        return self._packs.get(pack_id)

    def list_by_stage(self, stage: PromptStage) -> list[PromptPack]:
        return [p for p in self._packs.values() if p.stage == stage]

    def list_all(self) -> list[PromptPack]:
        return list(self._packs.values())

    def get_prompt(self, pack_id: str, prompt_id: str) -> PromptEntry | None:
        pack = self._packs.get(pack_id)
        if not pack:
            return None
        for p in pack.prompts:
            if p.prompt_id == prompt_id:
                return p
        return None


class LaunchChecklistManager:
    """Manages launch checklists."""

    def __init__(self) -> None:
        self._checklists: dict[str, LaunchChecklist] = {}

    def create_default(self, episode_id: str) -> LaunchChecklist:
        """Create a default checklist for an episode."""
        items = [
            ChecklistItem(
                item_id=f"{episode_id}_script_qc",
                stage=PromptStage.SCRIPT,
                name="Script QC Passed",
                description="Script has passed 9-criteria review",
            ),
            ChecklistItem(
                item_id=f"{episode_id}_canon_check",
                stage=PromptStage.SCRIPT,
                name="Canon Check Passed",
                description="Script passes canon consistency checks",
            ),
            ChecklistItem(
                item_id=f"{episode_id}_keyframes",
                stage=PromptStage.KEYFRAME,
                name="Keyframes Generated",
                description="All keyframe assets generated and approved",
            ),
            ChecklistItem(
                item_id=f"{episode_id}_expressions",
                stage=PromptStage.EXPRESSION,
                name="Expression Sheets Complete",
                description="All character expression sheets generated",
            ),
            ChecklistItem(
                item_id=f"{episode_id}_scene_stills",
                stage=PromptStage.SCENE,
                name="Scene Stills Generated",
                description="All scene still backgrounds generated",
            ),
            ChecklistItem(
                item_id=f"{episode_id}_lip_sync",
                stage=PromptStage.LIP_SYNC,
                name="Lip-Sync Rendered",
                description="All dialogue lines lip-sync rendered",
            ),
            ChecklistItem(
                item_id=f"{episode_id}_wan_clips",
                stage=PromptStage.WAN,
                name="Wan Clips Rendered",
                description="All Wan 2.2 motion clips rendered",
            ),
            ChecklistItem(
                item_id=f"{episode_id}_audio",
                stage=PromptStage.AUDIO,
                name="Audio Mixed",
                description="TTS, music, and SFX mixed and normalized",
            ),
            ChecklistItem(
                item_id=f"{episode_id}_compositing",
                stage=PromptStage.COMPOSITING,
                name="Compositing Complete",
                description="All layers composited in CapCut",
            ),
            ChecklistItem(
                item_id=f"{episode_id}_qc",
                stage=PromptStage.QC,
                name="Final QC Passed",
                description="Episode passes all QC checks",
            ),
            ChecklistItem(
                item_id=f"{episode_id}_brand_compliance",
                stage=PromptStage.PUBLISHING,
                name="Brand Compliance",
                description="No real logos, clubs, or likenesses",
                required=True,
            ),
            ChecklistItem(
                item_id=f"{episode_id}_subtitles",
                stage=PromptStage.COMPOSITING,
                name="Subtitles Verified",
                description="Arabic subtitles correct and timed",
            ),
        ]

        checklist = LaunchChecklist(episode_id=episode_id, items=items)
        self._checklists[episode_id] = checklist
        return checklist

    def get(self, episode_id: str) -> LaunchChecklist | None:
        return self._checklists.get(episode_id)

    def update_status(
        self, episode_id: str, item_id: str, status: ChecklistStatus, notes: str = ""
    ) -> bool:
        checklist = self._checklists.get(episode_id)
        if not checklist:
            return False
        for item in checklist.items:
            if item.item_id == item_id:
                item.status = status
                item.notes = notes
                return True
        return False

    def approve(self, episode_id: str, approved_by: str = "system") -> bool:
        checklist = self._checklists.get(episode_id)
        if not checklist:
            return False
        if checklist.all_required_passed:
            checklist.approved = True
            checklist.approved_by = approved_by
            from datetime import UTC, datetime

            checklist.approved_at = datetime.now(UTC).isoformat()
            return True
        return False

    def get_summary(self, episode_id: str) -> dict[str, Any]:
        checklist = self._checklists.get(episode_id)
        if not checklist:
            return {"error": "checklist not found"}
        return {
            "episode_id": episode_id,
            "total": checklist.total_items,
            "passed": checklist.passed_items,
            "failed": checklist.failed_items,
            "completion_pct": checklist.completion_pct,
            "approved": checklist.approved,
            "all_required_passed": checklist.all_required_passed,
        }


# Default prompt packs for Al Am El Kora
DEFAULT_PROMPT_PACKS = [
    PromptPack(
        pack_id="keyframe_pack",
        stage=PromptStage.KEYFRAME,
        name="Keyframe Generation Pack",
        description="Prompts for generating character keyframes",
        prompts=[
            PromptEntry(
                prompt_id="keyframe_full_body",
                stage=PromptStage.KEYFRAME,
                name="Full Body Keyframe",
                template="premium stylized 2D Arabic football {character}, full body, {outfit}, {expression}, clean bold line art, semi-stylized, cinematic lighting, deep navy antique gold ivory grass-green accents, no real club logos, no readable text",
                variables=["character", "outfit", "expression"],
                negative="real club logos, real player likenesses, readable text, watermarks, photorealistic, 3D render, anime style, extra limbs, deformed faces, blurry, low quality",
            ),
        ],
    ),
    PromptPack(
        pack_id="scene_pack",
        stage=PromptStage.SCENE,
        name="Scene Still Pack",
        description="Prompts for generating scene backgrounds",
        prompts=[
            PromptEntry(
                prompt_id="scene_background",
                stage=PromptStage.SCENE,
                name="Scene Background",
                template="premium stylized 2D {location} background, Arabic football theme, {time_of_day}, {weather}, deep navy antique gold accents, no text, no logos, cinematic lighting, wide shot",
                variables=["location", "time_of_day", "weather"],
                negative="real locations, real logos, readable text, watermarks, people, characters",
            ),
        ],
    ),
]

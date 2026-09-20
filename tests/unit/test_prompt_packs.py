"""Tests for prompt packs and launch checklist (Plan Sections 13.1-13.2)."""

from __future__ import annotations

import pytest

from kora.engines.prompt_packs import (
    ChecklistItem,
    ChecklistStatus,
    LaunchChecklist,
    LaunchChecklistManager,
    PromptEntry,
    PromptPack,
    PromptPackRegistry,
    PromptStage,
)


def make_test_pack() -> PromptPack:
    return PromptPack(
        pack_id="test_pack",
        stage=PromptStage.KEYFRAME,
        name="Test Pack",
        prompts=[
            PromptEntry(
                prompt_id="p1",
                stage=PromptStage.KEYFRAME,
                name="Test Prompt",
                template="test {variable}",
                variables=["variable"],
            ),
        ],
    )


class TestPromptPack:
    def test_pack_model(self):
        pack = make_test_pack()
        assert pack.pack_id == "test_pack"
        assert pack.prompt_count == 1

    def test_empty_pack(self):
        pack = PromptPack(pack_id="empty", stage=PromptStage.SCRIPT, name="Empty")
        assert pack.prompt_count == 0


class TestPromptEntry:
    def test_entry_model(self):
        entry = PromptEntry(
            prompt_id="p1",
            stage=PromptStage.KEYFRAME,
            name="Test",
            template="test {var}",
            variables=["var"],
            negative="bad stuff",
        )
        assert entry.prompt_id == "p1"
        assert "var" in entry.variables


class TestPromptPackRegistry:
    def test_register_and_get(self):
        registry = PromptPackRegistry()
        pack = make_test_pack()
        registry.register(pack)
        retrieved = registry.get("test_pack")
        assert retrieved is not None
        assert retrieved.name == "Test Pack"

    def test_list_by_stage(self):
        registry = PromptPackRegistry()
        registry.register(make_test_pack())
        registry.register(
            PromptPack(
                pack_id="scene_pack",
                stage=PromptStage.SCENE,
                name="Scene Pack",
            )
        )
        keyframe_packs = registry.list_by_stage(PromptStage.KEYFRAME)
        assert len(keyframe_packs) == 1

    def test_get_prompt(self):
        registry = PromptPackRegistry()
        registry.register(make_test_pack())
        prompt = registry.get_prompt("test_pack", "p1")
        assert prompt is not None
        assert prompt.template == "test {variable}"

    def test_get_prompt_not_found(self):
        registry = PromptPackRegistry()
        assert registry.get_prompt("nonexistent", "p1") is None


class TestLaunchChecklist:
    def test_checklist_model(self):
        checklist = LaunchChecklist(
            episode_id="ep001",
            items=[
                ChecklistItem(item_id="i1", stage=PromptStage.SCRIPT, name="Test"),
            ],
        )
        assert checklist.total_items == 1
        assert checklist.completion_pct == 0.0

    def test_completion_pct(self):
        checklist = LaunchChecklist(
            episode_id="ep001",
            items=[
                ChecklistItem(
                    item_id="i1",
                    stage=PromptStage.SCRIPT,
                    name="Test",
                    status=ChecklistStatus.PASSED,
                ),
                ChecklistItem(
                    item_id="i2",
                    stage=PromptStage.SCRIPT,
                    name="Test2",
                    status=ChecklistStatus.PENDING,
                ),
            ],
        )
        assert checklist.completion_pct == 50.0

    def test_all_required_passed(self):
        checklist = LaunchChecklist(
            episode_id="ep001",
            items=[
                ChecklistItem(
                    item_id="i1",
                    stage=PromptStage.SCRIPT,
                    name="Test",
                    required=True,
                    status=ChecklistStatus.PASSED,
                ),
                ChecklistItem(
                    item_id="i2",
                    stage=PromptStage.SCRIPT,
                    name="Test2",
                    required=False,
                    status=ChecklistStatus.PENDING,
                ),
            ],
        )
        assert checklist.all_required_passed is True

    def test_all_required_not_passed(self):
        checklist = LaunchChecklist(
            episode_id="ep001",
            items=[
                ChecklistItem(
                    item_id="i1",
                    stage=PromptStage.SCRIPT,
                    name="Test",
                    required=True,
                    status=ChecklistStatus.PENDING,
                ),
            ],
        )
        assert checklist.all_required_passed is False


class TestLaunchChecklistManager:
    def test_create_default(self):
        manager = LaunchChecklistManager()
        checklist = manager.create_default("ep001")
        assert checklist.episode_id == "ep001"
        assert len(checklist.items) > 0

    def test_update_status(self):
        manager = LaunchChecklistManager()
        manager.create_default("ep001")
        items = manager.get("ep001").items
        result = manager.update_status("ep001", items[0].item_id, ChecklistStatus.PASSED)
        assert result is True
        assert manager.get("ep001").items[0].status == ChecklistStatus.PASSED

    def test_approve_success(self):
        manager = LaunchChecklistManager()
        checklist = manager.create_default("ep001")
        for item in checklist.items:
            if item.required:
                manager.update_status("ep001", item.item_id, ChecklistStatus.PASSED)
        result = manager.approve("ep001", "tester")
        assert result is True
        assert manager.get("ep001").approved is True

    def test_approve_failure(self):
        manager = LaunchChecklistManager()
        manager.create_default("ep001")
        result = manager.approve("ep001")
        assert result is False

    def test_get_summary(self):
        manager = LaunchChecklistManager()
        manager.create_default("ep001")
        summary = manager.get_summary("ep001")
        assert summary["episode_id"] == "ep001"
        assert "total" in summary
        assert "completion_pct" in summary

    def test_get_summary_not_found(self):
        manager = LaunchChecklistManager()
        summary = manager.get_summary("nonexistent")
        assert "error" in summary


class TestDefaultPromptPacks:
    def test_default_packs_exist(self):
        from kora.engines.prompt_packs import DEFAULT_PROMPT_PACKS

        assert len(DEFAULT_PROMPT_PACKS) > 0

    def test_default_packs_have_prompts(self):
        from kora.engines.prompt_packs import DEFAULT_PROMPT_PACKS

        for pack in DEFAULT_PROMPT_PACKS:
            assert pack.prompt_count > 0


class TestEnums:
    def test_prompt_stages(self):
        assert PromptStage.SCRIPT == "script"
        assert len(list(PromptStage)) == 10

    def test_checklist_status(self):
        assert ChecklistStatus.PENDING == "pending"
        assert len(list(ChecklistStatus)) == 4

"""Tests for enhanced asset registry (Plan Section 12)."""

from __future__ import annotations

import pytest

from kora.core.assets import (
    Asset,
    AssetRegistry,
    AssetStatus,
    AssetType,
    ShotRegistry,
)


def make_test_asset(asset_id: str = "img_001") -> Asset:
    return Asset(
        id=asset_id,
        type=AssetType.IMAGE,
        path=f"output/{asset_id}.png",
        episode_id="ep001",
        character_id="hamza",
    )


class TestAssetEnhancedFields:
    def test_default_fields(self):
        asset = make_test_asset()
        assert asset.project == ""
        assert asset.location == ""
        assert asset.outfit == ""
        assert asset.universe == "alam_el_kora"
        assert asset.canon_status == "approved"
        assert asset.controls == {}
        assert asset.dimensions == ""
        assert asset.fps == 24.0

    def test_custom_fields(self):
        asset = Asset(
            id="img_001",
            type=AssetType.IMAGE,
            path="output/img_001.png",
            project="alam_el_kora",
            location="stadium",
            outfit="formal",
            universe="alam_el_kora",
            canon_status="approved",
            controls={"pose": "openpose"},
            dimensions="1024x1024",
            fps=24.0,
        )
        assert asset.project == "alam_el_kora"
        assert asset.location == "stadium"
        assert asset.outfit == "formal"
        assert asset.controls["pose"] == "openpose"
        assert asset.dimensions == "1024x1024"

    def test_backwards_compatible(self):
        asset = Asset(
            id="img_001",
            type=AssetType.IMAGE,
            path="output/img_001.png",
        )
        assert asset.project == ""
        assert asset.universe == "alam_el_kora"


class TestShotRegistry:
    def test_register_shot(self):
        reg = ShotRegistry()
        reg.register_shot("shot01", required_assets=["img_001", "audio_001"])
        assets = reg.get_shot_assets("shot01")
        assert "img_001" in assets["required"]

    def test_add_generated_asset(self):
        reg = ShotRegistry()
        reg.register_shot("shot01", required_assets=["img_001"])
        reg.add_generated_asset("shot01", "img_001")
        assert reg.is_shot_complete("shot01")

    def test_missing_assets(self):
        reg = ShotRegistry()
        reg.register_shot("shot01", required_assets=["img_001", "audio_001"])
        reg.add_generated_asset("shot01", "img_001")
        missing = reg.get_missing_assets("shot01")
        assert "audio_001" in missing
        assert "img_001" not in missing

    def test_is_shot_complete(self):
        reg = ShotRegistry()
        reg.register_shot("shot01", required_assets=["img_001"])
        assert not reg.is_shot_complete("shot01")
        reg.add_generated_asset("shot01", "img_001")
        assert reg.is_shot_complete("shot01")

    def test_list_incomplete_shots(self):
        reg = ShotRegistry()
        reg.register_shot("shot01", required_assets=["img_001"])
        reg.register_shot("shot02", required_assets=["img_002"])
        reg.add_generated_asset("shot01", "img_001")
        incomplete = reg.list_incomplete_shots()
        assert "shot01" not in incomplete
        assert "shot02" in incomplete

    def test_list_complete_shots(self):
        reg = ShotRegistry()
        reg.register_shot("shot01", required_assets=["img_001"])
        reg.register_shot("shot02", required_assets=["img_002"])
        reg.add_generated_asset("shot01", "img_001")
        reg.add_generated_asset("shot002", "img_002")
        complete = reg.list_complete_shots()
        assert "shot01" in complete

    def test_completion_stats(self):
        reg = ShotRegistry()
        reg.register_shot("shot01", required_assets=["img_001"])
        reg.register_shot("shot02", required_assets=["img_002"])
        reg.add_generated_asset("shot01", "img_001")
        stats = reg.get_completion_stats()
        assert stats["total_shots"] == 2
        assert stats["complete"] == 1
        assert stats["incomplete"] == 1
        assert stats["completion_pct"] == 50.0

    def test_empty_registry(self):
        reg = ShotRegistry()
        stats = reg.get_completion_stats()
        assert stats["total_shots"] == 0
        assert stats["completion_pct"] == 0.0

    def test_auto_create_on_add(self):
        reg = ShotRegistry()
        reg.add_generated_asset("new_shot", "img_001")
        assets = reg.get_shot_assets("new_shot")
        assert "img_001" in assets["generated"]

    def test_no_duplicate_generated(self):
        reg = ShotRegistry()
        reg.register_shot("shot01", required_assets=["img_001"])
        reg.add_generated_asset("shot01", "img_001")
        reg.add_generated_asset("shot01", "img_001")
        assets = reg.get_shot_assets("shot01")
        assert assets["generated"].count("img_001") == 1


class TestAssetRegistryIntegration:
    def test_asset_with_enhanced_fields_in_registry(self, tmp_path):
        registry = AssetRegistry(data_dir=str(tmp_path))
        asset = Asset(
            id="img_001",
            type=AssetType.IMAGE,
            path="output/img_001.png",
            project="alam_el_kora",
            location="stadium",
            outfit="formal",
        )
        registry.add(asset)
        retrieved = registry.get("img_001")
        assert retrieved is not None
        assert retrieved.project == "alam_el_kora"
        assert retrieved.location == "stadium"
        assert retrieved.outfit == "formal"

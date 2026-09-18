"""Tests for asset registry module.

Reference: docs/08-domain-model.md, contracts/artifact.schema.json
"""

from __future__ import annotations

import pytest

from kora.core.assets import Asset, AssetRegistry, AssetStatus, AssetType


class TestAsset:
    """Asset Pydantic model."""

    def test_minimal(self) -> None:
        a = Asset(id="a1", type=AssetType.IMAGE, path="/tmp/img.png")
        assert a.id == "a1"
        assert a.type == AssetType.IMAGE
        assert a.status == AssetStatus.ACTIVE
        assert a.version == 1

    def test_full(self) -> None:
        a = Asset(
            id="a2",
            type=AssetType.AUDIO,
            episode_id="ep01",
            character_id="kory",
            tags=["voice", "scene1"],
            path="/tmp/audio.wav",
            source="elevenlabs",
            checksum="abc123",
        )
        assert a.episode_id == "ep01"
        assert a.character_id == "kory"
        assert len(a.tags) == 2


class TestAssetRegistry:
    """AssetRegistry operations."""

    def test_empty(self, tmp_path: object) -> None:
        r = AssetRegistry(data_dir=str(tmp_path))
        assert r.count() == 0
        assert r.list_all() == []

    def test_add_and_get(self, tmp_path: object) -> None:
        r = AssetRegistry(data_dir=str(tmp_path))
        a = Asset(id="a1", type=AssetType.IMAGE, path="/tmp/img.png")
        r.add(a)
        assert r.get("a1") is a
        assert r.count() == 1

    def test_duplicate_id_rejected(self, tmp_path: object) -> None:
        r = AssetRegistry(data_dir=str(tmp_path))
        r.add(Asset(id="a1", type=AssetType.IMAGE, path="/tmp/a.png"))
        with pytest.raises(ValueError, match="Duplicate"):
            r.add(Asset(id="a1", type=AssetType.IMAGE, path="/tmp/b.png"))

    def test_list_by_type(self, tmp_path: object) -> None:
        r = AssetRegistry(data_dir=str(tmp_path))
        r.add(Asset(id="a1", type=AssetType.IMAGE, path="/tmp/a.png"))
        r.add(Asset(id="a2", type=AssetType.AUDIO, path="/tmp/b.wav"))
        r.add(Asset(id="a3", type=AssetType.IMAGE, path="/tmp/c.png"))

        images = r.list_by_type(AssetType.IMAGE)
        assert len(images) == 2
        assert len(r.list_by_type(AssetType.AUDIO)) == 1

    def test_list_by_episode(self, tmp_path: object) -> None:
        r = AssetRegistry(data_dir=str(tmp_path))
        r.add(Asset(id="a1", type=AssetType.IMAGE, path="/tmp/a.png", episode_id="ep01"))
        r.add(Asset(id="a2", type=AssetType.IMAGE, path="/tmp/b.png", episode_id="ep02"))
        r.add(Asset(id="a3", type=AssetType.IMAGE, path="/tmp/c.png", episode_id="ep01"))

        ep1_assets = r.list_by_episode("ep01")
        assert len(ep1_assets) == 2

    def test_list_by_character(self, tmp_path: object) -> None:
        r = AssetRegistry(data_dir=str(tmp_path))
        r.add(Asset(id="a1", type=AssetType.IMAGE, path="/tmp/a.png", character_id="kory"))
        r.add(Asset(id="a2", type=AssetType.IMAGE, path="/tmp/b.png", character_id="abu_dahka"))

        kory_assets = r.list_by_character("kory")
        assert len(kory_assets) == 1

    def test_remove(self, tmp_path: object) -> None:
        r = AssetRegistry(data_dir=str(tmp_path))
        r.add(Asset(id="a1", type=AssetType.IMAGE, path="/tmp/a.png"))
        assert r.remove("a1") is True
        assert r.get("a1") is None
        assert r.remove("nonexistent") is False


class TestAssetType:
    """AssetType enum."""

    def test_all_types(self) -> None:
        types = [t.value for t in AssetType]
        assert "image" in types
        assert "audio" in types
        assert "video" in types
        assert "render" in types

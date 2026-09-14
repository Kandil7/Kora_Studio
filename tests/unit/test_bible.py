"""Tests for character bible module.

Reference: docs/03-brand-architecture.md, docs/08-domain-model.md
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from kora.core.bible import CharacterBible, VisualConstraints, VoiceConfig, load_bible, save_bible


class TestCharacterBible:
    """CharacterBible Pydantic model."""

    def test_minimal(self) -> None:
        b = CharacterBible(id="kory", name="Kory")
        assert b.id == "kory"
        assert b.name == "Kory"
        assert b.bible_version == "0.1"
        assert b.catchphrases == []

    def test_full(self) -> None:
        b = CharacterBible(
            id="kory",
            name="Kory",
            name_arabic="كوري",
            tagline="كورة بس",
            personality="Witty football",
            catchphrases=["إيه يا كورة؟"],
            visual=VisualConstraints(art_style="3D cartoon"),
            voice=VoiceConfig(provider="elevenlabs", speaker="kory"),
        )
        assert b.name_arabic == "كوري"
        assert b.visual.art_style == "3D cartoon"
        assert b.voice.provider == "elevenlabs"


class TestVisualConstraints:
    """VisualConstraints model."""

    def test_defaults(self) -> None:
        v = VisualConstraints()
        assert v.art_style == "cartoon"
        assert v.color_palette == []

    def test_full(self) -> None:
        v = VisualConstraints(
            art_style="2D anime",
            color_palette=["#FF0000"],
            facial_features="big eyes",
        )
        assert v.art_style == "2D anime"


class TestVoiceConfig:
    """VoiceConfig model."""

    def test_defaults(self) -> None:
        v = VoiceConfig()
        assert v.provider == "tbd"
        assert v.model == "tbd"


class TestBibleIO:
    """YAML load/save round-trip."""

    def test_save_and_load(self) -> None:
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "bible.yaml"
            bible = CharacterBible(
                id="kory",
                name="Kory",
                personality="Test personality",
                catchphrases=["test phrase"],
            )

            save_bible(bible, path)
            loaded = load_bible(path)

            assert loaded.id == "kory"
            assert loaded.name == "Kory"
            assert loaded.personality == "Test personality"
            assert loaded.catchphrases == ["test phrase"]

    def test_load_kory_default(self) -> None:
        """Load the actual Kory bible from the repo."""
        path = Path("characters/kory/bible.yaml")
        if path.exists():
            bible = load_bible(path)
            assert bible.id == "kory"
            assert bible.name == "Kory"
            assert len(bible.catchphrases) > 0

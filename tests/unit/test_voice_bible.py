"""Tests for VoiceBible and CharacterData.voice_reference resolution.

Reference: docs/09-runtime-flows.md
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from kora.core.world_bible import VoiceBible


class TestVoiceBible:
    """VoiceBible — character_id → voice reference WAV resolver."""

    def test_no_dir_returns_none(self) -> None:
        with TemporaryDirectory() as tmpdir:
            bible = VoiceBible(Path(tmpdir) / "missing")
            assert bible.get_reference("kareem") is None

    def test_finds_wav(self) -> None:
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir)
            (voice_dir / "kareem.wav").write_bytes(b"\x00\x00")
            bible = VoiceBible(voice_dir)
            ref = bible.get_reference("kareem")
            assert ref is not None
            assert Path(ref).is_file()
            assert ref.endswith("kareem.wav")

    def test_finds_mp3_fallback(self) -> None:
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir)
            (voice_dir / "tarek.mp3").write_bytes(b"\x00\x00")
            bible = VoiceBible(voice_dir)
            ref = bible.get_reference("tarek")
            assert ref is not None
            assert ref.endswith("tarek.mp3")

    def test_returns_absolute_path(self) -> None:
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir)
            (voice_dir / "kora.wav").write_bytes(b"\x00\x00")
            bible = VoiceBible(voice_dir)
            ref = bible.get_reference("kora")
            assert ref is not None
            assert Path(ref).is_absolute()

    def test_missing_character(self) -> None:
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir)
            (voice_dir / "kareem.wav").write_bytes(b"\x00\x00")
            bible = VoiceBible(voice_dir)
            assert bible.get_reference("unknown") is None

    def test_list_characters(self) -> None:
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir)
            (voice_dir / "kareem.wav").write_bytes(b"\x00\x00")
            (voice_dir / "tarek.mp3").write_bytes(b"\x00\x00")
            (voice_dir / "ignore.txt").write_text("not audio")
            bible = VoiceBible(voice_dir)
            chars = bible.list_characters()
            assert sorted(chars) == ["kareem", "tarek"]

    def test_list_empty(self) -> None:
        with TemporaryDirectory() as tmpdir:
            bible = VoiceBible(Path(tmpdir) / "missing")
            assert bible.list_characters() == []

    def test_directory_instead_of_file_ignored(self) -> None:
        """A directory with the same name as a character should not match."""
        with TemporaryDirectory() as tmpdir:
            voice_dir = Path(tmpdir)
            (voice_dir / "kareem").mkdir()
            bible = VoiceBible(voice_dir)
            assert bible.get_reference("kareem") is None

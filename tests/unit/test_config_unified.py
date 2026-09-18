"""Tests for unified config (KoraSettings + KoraConfig)."""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from kora.core.installer import KoraConfig
from kora.core.config import KoraSettings, get_settings


class TestKoraConfig:
    def test_defaults(self) -> None:
        cfg = KoraConfig()
        assert cfg.ollama_url == "http://localhost:11434"
        assert cfg.default_model == "qwen3.5:9b"
        assert cfg.default_fps == 30

    def test_load_from_file(self) -> None:
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "kora.json"
            data = {"ollama_url": "http://custom:1234", "default_model": "llama3"}
            path.write_text(json.dumps(data))
            cfg = KoraConfig.load(str(path))
            assert cfg.ollama_url == "http://custom:1234"
            assert cfg.default_model == "llama3"

    def test_load_missing_file(self) -> None:
        cfg = KoraConfig.load("/tmp/nonexistent_kora_config.json")
        assert cfg.ollama_url == "http://localhost:11434"  # defaults

    def test_save_and_load(self) -> None:
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "kora.json"
            cfg = KoraConfig(default_model="mistral")
            cfg.save(str(path))
            loaded = KoraConfig.load(str(path))
            assert loaded.default_model == "mistral"


class TestKoraSettings:
    def test_defaults(self) -> None:
        s = KoraSettings()
        assert s.api_port == 8420
        assert s.gpu_concurrency == 1

    def test_get_settings(self) -> None:
        s = get_settings()
        assert isinstance(s, KoraSettings)

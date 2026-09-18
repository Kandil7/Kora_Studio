"""Tests for kora/core/provider_selector.py."""

from kora.core.provider_selector import (
    ProviderDimension,
    ProviderScore,
    ProviderSelector,
    SelectionResult,
    create_kora_selector,
)


class TestProviderScore:
    def test_defaults_to_neutral(self):
        score = ProviderScore(provider_id="test", provider_name="Test")
        assert score.scores[ProviderDimension.TASK_FIT] == 0.5
        assert score.weighted_total == 5.0

    def test_perfect_scores(self):
        score = ProviderScore(
            provider_id="test",
            provider_name="Test",
            scores={d: 1.0 for d in ProviderDimension},
        )
        assert score.weighted_total == 10.0

    def test_zero_scores(self):
        score = ProviderScore(
            provider_id="test",
            provider_name="Test",
            scores={d: 0.0 for d in ProviderDimension},
        )
        assert score.weighted_total == 0.0


class TestProviderSelector:
    def test_register_and_list(self):
        sel = ProviderSelector()
        score = ProviderScore(provider_id="p1", provider_name="P1")
        sel.register("p1", score, tasks=["tts"])
        assert "p1" in sel.list_providers()
        assert "tts" in sel.list_tasks()

    def test_select_best_for_task(self):
        sel = ProviderSelector()
        sel.register(
            "fast",
            ProviderScore(
                provider_id="fast",
                provider_name="Fast",
                scores={ProviderDimension.TASK_FIT: 0.9, ProviderDimension.RELIABILITY: 0.9},
            ),
            tasks=["tts"],
        )
        sel.register(
            "slow",
            ProviderScore(
                provider_id="slow",
                provider_name="Slow",
                scores={ProviderDimension.TASK_FIT: 0.4, ProviderDimension.RELIABILITY: 0.4},
            ),
            tasks=["tts"],
        )
        result = sel.select("tts")
        assert result.best_id == "fast"

    def test_select_with_availability_filter(self):
        sel = ProviderSelector()
        sel.register("p1", ProviderScore(provider_id="p1", provider_name="P1"), tasks=["tts"])
        sel.register("p2", ProviderScore(provider_id="p2", provider_name="P2"), tasks=["tts"])
        result = sel.select("tts", available=["p2"])
        assert result.best_id == "p2"
        assert len(result.all_scores) == 1

    def test_select_top_n(self):
        sel = ProviderSelector()
        for i in range(5):
            sel.register(
                f"p{i}",
                ProviderScore(
                    provider_id=f"p{i}",
                    provider_name=f"P{i}",
                    scores={ProviderDimension.TASK_FIT: 1.0 - i * 0.1},
                ),
                tasks=["tts"],
            )
        result = sel.select("tts", top_n=3)
        assert len(result.winners) == 3

    def test_fallback_to_all_providers(self):
        sel = ProviderSelector()
        sel.register("p1", ProviderScore(provider_id="p1", provider_name="P1"), tasks=["tts"])
        result = sel.select("unknown_task")
        assert result.best_id == "p1"

    def test_empty_selector(self):
        sel = ProviderSelector()
        result = sel.select("tts")
        assert result.best is None
        assert result.best_id == ""


class TestKoraSelector:
    def test_has_all_engines(self):
        sel = create_kora_selector()
        assert "edge-tts" in sel.list_providers()
        assert "namaa-tts" in sel.list_providers()
        assert "comfyui-flux" in sel.list_providers()
        assert "comfyui-wan" in sel.list_providers()
        assert "ollama-qwen" in sel.list_providers()
        assert "qwencleo-asr" in sel.list_providers()
        assert "unorouter-deepseek" in sel.list_providers()
        assert "unorouter-whisper" in sel.list_providers()
        assert "unorouter-image" in sel.list_providers()

    def test_selects_best_tts_for_general(self):
        sel = create_kora_selector()
        result = sel.select("tts")
        # NAMAA scores higher on task_fit (0.95 vs 0.9) for Arabic
        assert result.best_id == "namaa-tts"

    def test_selects_unorouter_as_fallback(self):
        sel = create_kora_selector()
        result = sel.select("fallback")
        # Both deepseek and whisper are fallback candidates; whisper scores slightly higher
        assert result.best_id in ("unorouter-deepseek", "unorouter-whisper")

    def test_selects_unorouter_for_llm_when_local_unavailable(self):
        sel = create_kora_selector()
        result = sel.select("llm", available=["unorouter-deepseek"])
        assert result.best_id == "unorouter-deepseek"

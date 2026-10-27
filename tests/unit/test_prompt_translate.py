"""Tests for smart Arabic to English prompt translation."""

from __future__ import annotations

import pytest

from kora.engines.prompt_translate import (
    ArabicPromptTranslator,
    contains_arabic,
    fold_arabic,
    translate_arabic_prompt,
)


@pytest.fixture
def translator() -> ArabicPromptTranslator:
    """Translator with the LLM path disabled: deterministic tests."""
    return ArabicPromptTranslator(use_llm=False)


class TestDetectionAndFolding:
    def test_detects_arabic(self) -> None:
        assert contains_arabic("حمزة في الملعب")
        assert not contains_arabic("Hamza on the pitch")

    def test_fold_removes_diacritics(self) -> None:
        assert fold_arabic("حَمْزَة") == "حمزه"

    def test_fold_unifies_alef_forms(self) -> None:
        assert fold_arabic("أإآا") == "اااا"

    def test_fold_maps_digits(self) -> None:
        assert fold_arabic("١٢٣") == "123"


class TestPassThrough:
    def test_english_passes_through(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("Hamza on the pitch")
        assert result.english == "Hamza on the pitch"
        assert result.method == "passthrough"

    def test_empty_input(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("")
        assert result.english == ""


class TestNameProtection:
    def test_character_name_canonicalized(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("حمزة واقف في الملعب", allow_llm=False)
        assert "Hamza" in result.english
        assert not contains_arabic(result.english)
        assert ("حمزة", "Hamza") in result.names or ("حمزة عبد الحميد", "Hamza") in [
            (n[0], n[1]) for n in result.names
        ]

    def test_name_spelling_variant_matched(self, translator: ArabicPromptTranslator) -> None:
        """Ta marbuta vs heh spelling variants still map to the same name."""
        result = translator.translate("حمزه واقف", allow_llm=False)
        assert "Hamza" in result.english


class TestGlossaryPass:
    def test_football_terms(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("لاعب كرة قدم في الملعب", allow_llm=False)
        assert "football player" in result.english
        assert "pitch" in result.english or "stadium" in result.english

    def test_lighting_and_time(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("الاضواء الكاشفة في الليل", allow_llm=False)
        assert "stadium floodlights" in result.english
        assert "night" in result.english

    def test_emotion(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("وجه غاضب", allow_llm=False)
        assert "angry" in result.english

    def test_dialect_word_folded(self, translator: ArabicPromptTranslator) -> None:
        """كورة and كرة both map to ball."""
        result = translator.translate("بيلعب كورة", allow_llm=False)
        assert "ball" in result.english
        assert "playing" in result.english

    def test_longest_phrase_wins(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("ركلة جزاء", allow_llm=False)
        assert "penalty kick" in result.english

    def test_terms_recorded(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("حارس مرمى", allow_llm=False)
        assert ("حارس مرمى", "goalkeeper") in result.terms


class TestAssembly:
    def test_output_is_comma_separated(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("لاعب واقف، ملعب، ليل", allow_llm=False)
        assert ", " in result.english

    def test_duplicates_removed(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("ملعب ملعب", allow_llm=False)
        assert result.english.count("pitch") + result.english.count("stadium") <= 1

    def test_dialogue_context_keeps_text(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("أنا هزور المرمى", context="dialogue", allow_llm=False)
        assert result.method in ("glossary", "passthrough")

    def test_untranslated_reported(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("خربشة غير معروفة", allow_llm=False)
        assert result.warnings
        assert any("glossary" in w for w in result.warnings)


class TestCliticStripping:
    """Alif-lam, waw, and bi- prefixes are stripped on the second pass."""

    def test_definite_article(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("الجمهور", allow_llm=False)
        assert "crowd" in result.english

    def test_waw_conjunction(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("والكابتن", allow_llm=False)
        assert "captain" in result.english

    def test_bi_prefix(self, translator: ArabicPromptTranslator) -> None:
        result = translator.translate("بالملعب", allow_llm=False)
        assert "pitch" in result.english or "stadium" in result.english

    def test_no_false_positive_on_known_words(self, translator: ArabicPromptTranslator) -> None:
        """بكرة means tomorrow, not ball-with-a-bi-prefix."""
        result = translator.translate("بكرة", allow_llm=False)
        assert "tomorrow" in result.english
        assert "ball" not in result.english


class TestLLMFallback:
    def test_llm_failure_falls_back_to_glossary(self) -> None:
        """With residual Arabic and the LLM unreachable, glossary result still comes back."""
        translator = ArabicPromptTranslator(use_llm=True, ollama_url="http://127.0.0.1:9")
        result = translator.translate("ملعب كبير في الليل مع زقزقة")
        assert "night" in result.english
        assert any("LLM" in w or "glossary" in w for w in result.warnings)

    def test_glossary_full_coverage_skips_llm(self) -> None:
        """When the glossary covers everything, no LLM call and no warning."""
        translator = ArabicPromptTranslator(use_llm=True, ollama_url="http://127.0.0.1:9")
        result = translator.translate("ملعب في الليل")
        assert "night" in result.english
        assert result.warnings == []

    def test_module_wrapper(self) -> None:
        result = translate_arabic_prompt("ملعب", allow_llm=False)
        assert result.english


class TestPromptEngineIntegration:
    def test_engine_translates_arabic_expression(self) -> None:
        from kora.engines.prompt_engine import PromptEngine

        engine = PromptEngine(use_llm_translation=False)
        prompt = engine.generate_keyframe_prompt("hamza", expression="غاضب")
        assert "furrowed brows" in prompt
        assert not contains_arabic(prompt)

    def test_engine_translates_arabic_scene(self) -> None:
        from kora.engines.prompt_engine import PromptEngine

        engine = PromptEngine(use_llm_translation=False)
        prompt = engine.generate_scene_prompt(
            "لاعب واقف في الملعب تحت الاضواء الكاشفة",
            [{"id": "hamza"}],
        )
        assert "Hamza Abdel Karim" in prompt
        assert "floodlights" in prompt
        assert not contains_arabic(prompt)

    def test_engine_translates_arabic_motion(self) -> None:
        from kora.engines.prompt_engine import PromptEngine

        engine = PromptEngine(use_llm_translation=False)
        prompt = engine.generate_i2v_motion_prompt("hamza", motion_type="احتفال")
        assert not contains_arabic(prompt)

"""Tests for lip-sync pipeline (Plan Sections 5.1, 5.2, 5.3)."""

from __future__ import annotations

import pytest

from kora.engines.lipsync import (
    CharacterVoice,
    DialogueLine,
    DialoguePlanner,
    DialoguePlannerResult,
    Emotion,
    LipSyncQCResult,
    LipSyncQualityChecker,
    VoiceDirectionMap,
)


def make_test_voices() -> list[CharacterVoice]:
    return [
        CharacterVoice(
            character_id="hamza",
            voice_id="hamza_pro",
            speed_range=(0.8, 1.2),
            pitch_range=(-2, 2),
            supported_emotions=[Emotion.NEUTRAL, Emotion.ANGRY, Emotion.HAPPY],
            max_syllables_per_sec=12.0,
        ),
        CharacterVoice(
            character_id="ragab",
            voice_id="ragab_pro",
            speed_range=(0.7, 1.1),
            pitch_range=(-1, 1),
            supported_emotions=[Emotion.NEUTRAL, Emotion.SARCASTIC],
            max_syllables_per_sec=10.0,
        ),
    ]


class TestDialoguePlanner:
    def test_plan_basic(self):
        planner = DialoguePlanner()
        lines = [
            {"line_id": "l1", "speaker": "hamza", "text": "I will score", "emotion": "angry"},
            {
                "line_id": "l2",
                "speaker": "ragab",
                "text": "We have no budget",
                "emotion": "sarcastic",
            },
        ]
        result = planner.plan(lines)
        assert len(result.lines) == 2
        assert result.total_duration > 0

    def test_plan_with_voices(self):
        planner = DialoguePlanner(voices=make_test_voices())
        lines = [
            {"line_id": "l1", "speaker": "hamza", "text": "I will score ten goals"},
        ]
        result = planner.plan(lines)
        assert "hamza" in result.voice_assignments
        assert result.voice_assignments["hamza"] == "hamza_pro"

    def test_plan_duration_estimation(self):
        planner = DialoguePlanner()
        lines = [{"line_id": "l1", "speaker": "test", "text": "Hello world", "duration": 3.5}]
        result = planner.plan(lines)
        assert result.lines[0].duration_seconds == 3.5

    def test_plan_warnings_long_line(self):
        planner = DialoguePlanner()
        long_text = " ".join(["word"] * 30)
        lines = [{"line_id": "l1", "speaker": "test", "text": long_text}]
        result = planner.plan(lines)
        assert len(result.warnings) > 0

    def test_plan_warnings_long_duration(self):
        planner = DialoguePlanner()
        lines = [{"line_id": "l1", "speaker": "test", "text": "Hi", "duration": 10.0}]
        result = planner.plan(lines)
        assert len(result.warnings) > 0

    def test_plan_character_durations(self):
        planner = DialoguePlanner()
        lines = [
            {"line_id": "l1", "speaker": "hamza", "text": "First line", "duration": 3.0},
            {"line_id": "l2", "speaker": "hamza", "text": "Second line", "duration": 4.0},
            {"line_id": "l3", "speaker": "ragab", "text": "Third line", "duration": 2.0},
        ]
        result = planner.plan(lines)
        assert result.character_durations["hamza"] == 7.0
        assert result.character_durations["ragab"] == 2.0

    def test_plan_empty_lines(self):
        planner = DialoguePlanner()
        result = planner.plan([])
        assert len(result.lines) == 0
        assert result.total_duration == 0


class TestDialogueLine:
    def test_line_model(self):
        line = DialogueLine(
            line_id="l1",
            character_id="hamza",
            text="Hello",
            emotion=Emotion.ANGRY,
            duration_seconds=3.0,
        )
        assert line.character_id == "hamza"
        assert line.emotion == Emotion.ANGRY


class TestVoiceDirectionMap:
    def test_direction_neutral(self):
        voices = make_test_voices()
        vmap = VoiceDirectionMap(voices)
        direction = vmap.get_direction("hamza", "neutral", 4.0)
        assert direction["voice_id"] == "hamza_pro"
        assert 0.8 <= direction["speed"] <= 1.2

    def test_direction_angry_faster(self):
        voices = make_test_voices()
        vmap = VoiceDirectionMap(voices)
        neutral = vmap.get_direction("hamza", "neutral", 4.0)
        angry = vmap.get_direction("hamza", "angry", 4.0)
        assert angry["speed"] >= neutral["speed"]

    def test_direction_sad_slower(self):
        voices = make_test_voices()
        vmap = VoiceDirectionMap(voices)
        neutral = vmap.get_direction("hamza", "neutral", 4.0)
        sad = vmap.get_direction("hamza", "sad", 4.0)
        assert sad["speed"] <= neutral["speed"]

    def test_direction_unknown_character(self):
        vmap = VoiceDirectionMap()
        direction = vmap.get_direction("unknown", "neutral", 4.0)
        assert direction["voice_id"] == "unknown_default"

    def test_direction_pitch_range_clamped(self):
        voices = make_test_voices()
        vmap = VoiceDirectionMap(voices)
        direction = vmap.get_direction("hamza", "surprised", 4.0)
        assert -2 <= direction["pitch"] <= 2


class TestLipSyncQualityChecker:
    def test_check_pass(self):
        checker = LipSyncQualityChecker()
        result = checker.check(
            audio_duration=4.0,
            visual_duration=4.0,
            lip_sync_frames=38,
            total_frames=40,
        )
        assert result.passed is True
        assert result.drift_seconds == 0.0
        assert result.lip_sync_coverage == 0.95

    def test_check_drift_fail(self):
        checker = LipSyncQualityChecker()
        result = checker.check(
            audio_duration=4.0,
            visual_duration=5.0,
            lip_sync_frames=38,
            total_frames=40,
        )
        assert result.passed is False
        assert any("drift" in issue.lower() for issue in result.issues)

    def test_check_low_coverage_fail(self):
        checker = LipSyncQualityChecker()
        result = checker.check(
            audio_duration=4.0,
            visual_duration=4.0,
            lip_sync_frames=20,
            total_frames=40,
        )
        assert result.passed is False
        assert any("coverage" in issue.lower() for issue in result.issues)

    def test_check_recommendations(self):
        checker = LipSyncQualityChecker()
        result = checker.check(
            audio_duration=4.0,
            visual_duration=4.4,
            lip_sync_frames=35,
            total_frames=40,
        )
        assert len(result.recommendations) > 0

    def test_check_zero_frames(self):
        checker = LipSyncQualityChecker()
        result = checker.check(
            audio_duration=4.0,
            visual_duration=4.0,
            lip_sync_frames=0,
            total_frames=0,
        )
        assert result.lip_sync_coverage == 0.0


class TestEmotion:
    def test_emotion_values(self):
        assert Emotion.NEUTRAL == "neutral"
        assert Emotion.ANGRY == "angry"
        assert Emotion.SARCASTIC == "sarcastic"
        assert len(list(Emotion)) == 8

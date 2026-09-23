"""Lip-sync pipeline — dialogue-to-TTS, voice direction, lip-sync QC.

Plan Sections 5.1, 5.2, 5.3: Dialogue planner, voice direction map,
lip-sync quality checks.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class Emotion(StrEnum):
    """Arabic comedy emotion set."""

    NEUTRAL = "neutral"
    ANGRY = "angry"
    SAD = "sad"
    HAPPY = "happy"
    SARCASTIC = "sarcastic"
    SURPRISED = "surprised"
    SCARED = "scared"
    PROUD = "proud"


class CharacterVoice(BaseModel):
    """Voice profile for a character (Plan Section 5.2)."""

    character_id: str
    voice_id: str
    speed_range: tuple[float, float] = (0.8, 1.2)
    pitch_range: tuple[float, float] = (-2, 2)
    supported_emotions: list[Emotion] = Field(default_factory=lambda: list(Emotion))
    max_syllables_per_sec: float = 12.0
    preferred_duration: float = 4.0


class DialogueLine(BaseModel):
    """A single dialogue line for TTS processing."""

    line_id: str
    character_id: str
    text: str
    emotion: Emotion = Emotion.NEUTRAL
    duration_seconds: float = 0.0
    word_count: int = 0
    syllable_count: int = 0
    intensity: float = 0.5  # 0.0-1.0


class DialoguePlannerResult(BaseModel):
    """Result of dialogue planning."""

    lines: list[DialogueLine] = Field(default_factory=list)
    total_duration: float = 0.0
    voice_assignments: dict[str, str] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    character_durations: dict[str, float] = Field(default_factory=dict)


class LipSyncQCResult(BaseModel):
    """Result of lip-sync quality checks."""

    passed: bool
    issues: list[str] = Field(default_factory=list)
    lip_sync_coverage: float = 0.0
    audio_duration: float = 0.0
    visual_duration: float = 0.0
    drift_seconds: float = 0.0
    recommendations: list[str] = Field(default_factory=list)


class DialoguePlanner:
    """Plans dialogue for TTS generation with voice direction."""

    def __init__(self, voices: list[CharacterVoice] | None = None) -> None:
        self._voices = {v.character_id: v for v in (voices or [])}
        self._default_speed = 1.0
        self._default_pitch = 0.0

    def plan(self, lines: list[dict[str, Any]]) -> DialoguePlannerResult:
        """Plan dialogue lines with voice assignments and timing."""
        result = DialoguePlannerResult()

        for raw in lines:
            line = self._process_line(raw)
            result.lines.append(line)
            result.total_duration += line.duration_seconds

            if line.character_id not in result.voice_assignments:
                voice = self._voices.get(line.character_id)
                result.voice_assignments[line.character_id] = (
                    voice.voice_id if voice else f"{line.character_id}_default"
                )

            if line.character_id not in result.character_durations:
                result.character_durations[line.character_id] = 0.0
            result.character_durations[line.character_id] += line.duration_seconds

            # Check for issues
            if line.syllable_count > 50:
                result.warnings.append(
                    f"Line {line.line_id}: {line.syllable_count} syllables — too long for one breath"
                )
            if line.duration_seconds > 8.0:
                result.warnings.append(
                    f"Line {line.line_id}: {line.duration_seconds:.1f}s — exceeds 8s max"
                )

        return result

    def _process_line(self, raw: dict[str, Any]) -> DialogueLine:
        """Process a raw dialogue line."""
        text = raw.get("text", "")
        emotion = raw.get("emotion", "neutral")
        character = raw.get("speaker", "unknown")
        duration = raw.get("duration", 0.0)

        word_count = len(text.split())
        syllable_count = self._count_arabic_syllables(text)

        if duration <= 0:
            voice = self._voices.get(character)
            if voice:
                speed = voice.speed_range[1]
                duration = max(1.0, syllable_count / (voice.max_syllables_per_sec * speed))
            else:
                duration = max(2.0, word_count * 0.4)

        return DialogueLine(
            line_id=raw.get("line_id", f"line_{character}_{word_count}"),
            character_id=character,
            text=text,
            emotion=emotion,
            duration_seconds=duration,
            word_count=word_count,
            syllable_count=syllable_count,
            intensity=self._emotion_to_intensity(emotion),
        )

    def _count_arabic_syllables(self, text: str) -> int:
        """Estimate syllable count for Arabic text."""
        if not text:
            return 0
        words = text.split()
        return len(words) * 2  # rough estimate

    def _emotion_to_intensity(self, emotion: str) -> float:
        """Map emotion to intensity value."""
        return {
            "neutral": 0.3,
            "angry": 0.9,
            "sad": 0.4,
            "happy": 0.7,
            "sarcastic": 0.6,
            "surprised": 0.8,
            "scared": 0.7,
            "proud": 0.7,
        }.get(emotion, 0.5)


class VoiceDirectionMap:
    """Character-to-voice mapping with emotion-based speed/pitch (Plan 5.2)."""

    def __init__(self, voices: list[CharacterVoice] | None = None) -> None:
        self._voices = {v.character_id: v for v in (voices or [])}

    def get_direction(
        self, character_id: str, emotion: str, line_duration: float
    ) -> dict[str, Any]:
        """Get voice direction for a character + emotion."""
        voice = self._voices.get(character_id)
        if not voice:
            return {
                "voice_id": f"{character_id}_default",
                "speed": 1.0,
                "pitch": 0.0,
                "intensity": 0.5,
            }

        base_speed = (voice.speed_range[0] + voice.speed_range[1]) / 2
        base_pitch = (voice.pitch_range[0] + voice.pitch_range[1]) / 2

        emotion_mods = {
            "neutral": {"speed_mod": 0, "pitch_mod": 0},
            "angry": {"speed_mod": 0.1, "pitch_mod": 1},
            "sad": {"speed_mod": -0.1, "pitch_mod": -1},
            "happy": {"speed_mod": 0.05, "pitch_mod": 0.5},
            "sarcastic": {"speed_mod": -0.05, "pitch_mod": 0.5},
            "surprised": {"speed_mod": 0.1, "pitch_mod": 1.5},
            "scared": {"speed_mod": 0.15, "pitch_mod": 1},
            "proud": {"speed_mod": 0, "pitch_mod": 0.5},
        }

        mods = emotion_mods.get(emotion, {"speed_mod": 0, "pitch_mod": 0})
        speed = max(voice.speed_range[0], min(voice.speed_range[1], base_speed + mods["speed_mod"]))
        pitch = max(voice.pitch_range[0], min(voice.pitch_range[1], base_pitch + mods["pitch_mod"]))

        return {
            "voice_id": voice.voice_id,
            "speed": round(speed, 2),
            "pitch": round(pitch, 2),
            "intensity": DialoguePlanner()._emotion_to_intensity(emotion),
        }


class LipSyncQualityChecker:
    """Checks lip-sync quality (Plan Section 5.3)."""

    def check(
        self,
        audio_duration: float,
        visual_duration: float,
        lip_sync_frames: int,
        total_frames: int,
        audio_sample_rate: int = 44100,
    ) -> LipSyncQCResult:
        """Check lip-sync quality metrics."""
        result = LipSyncQCResult(passed=True)

        result.audio_duration = audio_duration
        result.visual_duration = visual_duration
        result.drift_seconds = abs(audio_duration - visual_duration)
        result.lip_sync_coverage = lip_sync_frames / total_frames if total_frames > 0 else 0.0

        # Check duration mismatch
        if result.drift_seconds > 0.5:
            result.passed = False
            result.issues.append(f"Audio-visual drift: {result.drift_seconds:.2f}s mismatch")

        # Check lip-sync coverage
        if result.lip_sync_coverage < 0.8:
            result.passed = False
            result.issues.append(
                f"Lip-sync coverage: {result.lip_sync_coverage:.0%} < 80% required"
            )

        # Recommendations
        if result.drift_seconds > 0.3:
            result.recommendations.append("Consider adjusting audio speed to match visual")
        if result.lip_sync_coverage < 0.9:
            result.recommendations.append("Review lip-sync model confidence thresholds")

        return result

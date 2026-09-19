"""Subtitle engine — generates timed subtitles from script dialogue.

Handles Arabic-specific concerns:
- RTL text direction
- Line wrapping for long Arabic dialogue
- ASS (Advanced SubStation Alpha) format generation for FFmpeg
- Word-level timestamps from TTS segments

Reference: docs/GOLDEN-EPISODE-CRITERIA.md
"""

from __future__ import annotations

import re
from pathlib import Path

from pydantic import BaseModel, Field

from kora.engines.script import EpisodeScript
from kora.engines.tts import BaseSTTEngine, TTSResult


class SubtitleConfig(BaseModel):
    """Configuration for subtitle generation."""

    font_name: str = "Arial"
    font_size: int = 48
    primary_color: str = "&H00FFFFFF"  # White (ASS format: &HAABBGGRR)
    secondary_color: str = "&H0000FFFF"  # Yellow
    outline_color: str = "&H00000000"  # Black
    back_color: str = "&H80000000"  # Semi-transparent black
    bold: bool = True
    italic: bool = False
    outline: int = 2
    shadow: int = 1
    margin_v: int = 30  # Vertical margin from bottom
    alignment: int = 2  # Bottom center
    max_chars_per_line: int = 40  # For Arabic line wrapping
    rtl: bool = True  # Right-to-left for Arabic


class TimedSubtitle(BaseModel):
    """A subtitle with precise timing."""

    id: str
    text: str
    start_seconds: float = 0.0
    end_seconds: float = 0.0
    style: str = "default"


class SubtitleTrack(BaseModel):
    """Complete subtitle track with metadata."""

    episode_id: str
    language: str = "ar"
    subtitles: list[TimedSubtitle] = Field(default_factory=list)
    config: SubtitleConfig = Field(default_factory=SubtitleConfig)

    @property
    def total_entries(self) -> int:
        return len(self.subtitles)

    @property
    def duration_seconds(self) -> float:
        if not self.subtitles:
            return 0.0
        return max(s.end_seconds for s in self.subtitles)


class SubtitleGenerator:
    """Generates timed subtitles from script dialogue and TTS timing.

    Pipeline: script scenes → timed subtitles → ASS file → FFmpeg burn-in
    """

    def __init__(self, config: SubtitleConfig | None = None) -> None:
        self._config = config or SubtitleConfig()

    def generate_from_audio(
        self,
        audio_path: Path,
        stt_engine: BaseSTTEngine,
        episode_id: str = "unknown",
        language: str = "ar",
    ) -> SubtitleTrack:
        """Generate subtitles from audio using STT engine.

        Transcribes audio and creates timed subtitles from the STT result.
        Uses word-level timestamps when available from the STT engine.

        Args:
            audio_path: Path to audio file to transcribe.
            stt_engine: STT engine instance (e.g., CohereXSTTEngine).
            episode_id: Episode identifier for the subtitle track.
            language: Language code for transcription.

        Returns:
            SubtitleTrack with timed subtitles from transcription.
        """
        # Transcribe with timestamps
        stt_result = stt_engine.transcribe_with_timestamps(audio_path, language)

        # Build subtitles from STT segments
        subtitles: list[TimedSubtitle] = []

        if stt_result.segments:
            # Use segment-level timestamps (grouped by sentence)
            for i, seg in enumerate(stt_result.segments):
                # Skip word-level segments (they have very short durations)
                if seg.get("end", 0) - seg.get("start", 0) < 0.1:
                    continue

                text = seg.get("text", "").strip()
                if not text:
                    continue

                subtitles.append(
                    TimedSubtitle(
                        id=f"stt_{i:04d}",
                        text=text,
                        start_seconds=seg.get("start", 0.0),
                        end_seconds=seg.get("end", 0.0),
                    )
                )
        else:
            # Fallback: single subtitle for entire transcript
            if stt_result.text:
                subtitles.append(
                    TimedSubtitle(
                        id="stt_full",
                        text=stt_result.text,
                        start_seconds=0.0,
                        end_seconds=stt_result.duration,
                    )
                )

        return SubtitleTrack(
            episode_id=episode_id,
            language=stt_result.language,
            subtitles=subtitles,
            config=self._config,
        )

    def generate_from_script(
        self, script: EpisodeScript, tts_result: TTSResult | None = None
    ) -> SubtitleTrack:
        """Generate subtitles from script dialogue.

        If tts_result is provided, uses actual audio durations for timing.
        Otherwise, uses scene duration_estimate values.
        """
        subtitles: list[TimedSubtitle] = []
        current_time = 0.0

        # Build timing map from TTS if available
        tts_timing: dict[str, float] = {}
        if tts_result:
            for seg in tts_result.segments:
                tts_timing[seg.id] = seg.duration_estimate

        # Add hook as subtitle
        if script.hook:
            duration = tts_timing.get("hook", 3.0)
            subtitles.append(
                TimedSubtitle(
                    id="sub_hook",
                    text=script.hook,
                    start_seconds=current_time,
                    end_seconds=current_time + duration,
                )
            )
            current_time += duration

        # Process each scene
        for i, scene in enumerate(script.scenes):
            if not scene.dialogue:
                continue

            # Split dialogue into lines for this scene
            lines = self._split_dialogue(scene.dialogue)

            # Get timing for this scene
            scene_id = f"scene_{i + 1:03d}"
            scene_duration = tts_timing.get(scene_id, scene.duration_estimate or 5.0)

            # Distribute time across lines
            time_per_line = scene_duration / max(len(lines), 1)

            for j, line in enumerate(lines):
                if not line.strip():
                    continue
                subtitles.append(
                    TimedSubtitle(
                        id=f"sub_{i + 1:03d}_{j + 1:02d}",
                        text=line.strip(),
                        start_seconds=current_time,
                        end_seconds=current_time + time_per_line,
                    )
                )
                current_time += time_per_line

        # Add punchline as subtitle
        if script.punchline:
            duration = tts_timing.get("punchline", 3.0)
            subtitles.append(
                TimedSubtitle(
                    id="sub_punchline",
                    text=script.punchline,
                    start_seconds=current_time,
                    end_seconds=current_time + duration,
                )
            )
            current_time += duration

        # Add afterbeat as subtitle
        if script.afterbeat:
            duration = tts_timing.get("afterbeat", 2.0)
            subtitles.append(
                TimedSubtitle(
                    id="sub_afterbeat",
                    text=script.afterbeat,
                    start_seconds=current_time,
                    end_seconds=current_time + duration,
                )
            )

        return SubtitleTrack(
            episode_id=script.episode_id,
            subtitles=subtitles,
            config=self._config,
        )

    def _split_dialogue(self, dialogue: str) -> list[str]:
        """Split dialogue into subtitle-sized lines.

        Handles Arabic text wrapping at natural break points.
        """
        # Split by newlines first
        raw_lines = dialogue.split("\n")
        result: list[str] = []

        for raw_line in raw_lines:
            line = raw_line.strip()
            if not line:
                continue

            # Remove character name prefix (e.g., "كوري: " or "أحمد: ")
            line = re.sub(r"^[\u0600-\u06FF]+:\s*", "", line)

            # If line is short enough, keep as-is
            if len(line) <= self._config.max_chars_per_line:
                result.append(line)
                continue

            # Wrap long lines at natural break points
            wrapped = self._wrap_arabic_text(line, self._config.max_chars_per_line)
            result.extend(wrapped)

        return result

    def _wrap_arabic_text(self, text: str, max_chars: int) -> list[str]:
        """Wrap Arabic text at natural break points.

        Arabic has natural break points at:
        - Spaces (word boundaries)
        - Commas, semicolons
        - Explicit punctuation
        """
        if len(text) <= max_chars:
            return [text]

        words = text.split()
        lines: list[str] = []
        current_line = ""

        for word in words:
            test_line = f"{current_line} {word}".strip() if current_line else word
            if len(test_line) <= max_chars:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word

        if current_line:
            lines.append(current_line)

        return lines

    def to_ass(self, track: SubtitleTrack) -> str:
        """Generate ASS (Advanced SubStation Alpha) subtitle file.

        ASS format is used by FFmpeg's subtitles filter for burn-in.
        Supports Arabic RTL, styling, and precise timing.
        """
        config = track.config

        # ASS header
        header = f"""[Script Info]
Title: عالم الكورة — Subtitles
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour,
BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle,
BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{config.font_name},{config.font_size},{config.primary_color},\
{config.secondary_color},{config.outline_color},{config.back_color},\
{int(config.bold)},{int(config.italic)},0,0,100,100,0,0,1,\
{config.outline},{config.shadow},{config.alignment},20,20,{config.margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

        # Generate dialogue events
        events: list[str] = []
        for sub in track.subtitles:
            start = self._format_ass_time(sub.start_seconds)
            end = self._format_ass_time(sub.end_seconds)

            # Escape special characters for ASS
            text = sub.text.replace("\\", "\\\\")
            text = text.replace("{", "\\{")
            text = text.replace("}", "\\}")

            # Add RTL override for Arabic
            if config.rtl and self._is_arabic(text):
                text = f"{{\\rtl}}{text}"

            events.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}")

        return header + "\n".join(events) + "\n"

    def _format_ass_time(self, seconds: float) -> str:
        """Format seconds to ASS time format (H:MM:SS.CC)."""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        cs = int((seconds % 1) * 100)
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

    def _is_arabic(self, text: str) -> bool:
        """Check if text contains Arabic characters."""
        arabic_range = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
        return bool(arabic_range.search(text))

    def save_ass(self, track: SubtitleTrack, output_path: Path) -> Path:
        """Generate and save ASS subtitle file."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        content = self.to_ass(track)
        output_path.write_text(content, encoding="utf-8-sig")  # BOM for Windows
        return output_path

    def generate_srt(self, track: SubtitleTrack) -> str:
        """Generate SRT (SubRip) subtitle file as alternative format."""
        lines: list[str] = []
        for i, sub in enumerate(track.subtitles, 1):
            start = self._format_srt_time(sub.start_seconds)
            end = self._format_srt_time(sub.end_seconds)
            lines.append(f"{i}")
            lines.append(f"{start} --> {end}")
            lines.append(sub.text)
            lines.append("")
        return "\n".join(lines)

    def _format_srt_time(self, seconds: float) -> str:
        """Format seconds to SRT time format (HH:MM:SS,mmm)."""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds % 1) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    def save_srt(self, track: SubtitleTrack, output_path: Path) -> Path:
        """Generate and save SRT subtitle file."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        content = self.generate_srt(track)
        output_path.write_text(content, encoding="utf-8")
        return output_path

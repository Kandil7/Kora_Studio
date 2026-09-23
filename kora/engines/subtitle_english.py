"""English subtitle engine — translates Arabic subtitles to English.

Handles:
- Arabic to English subtitle translation
- SRT format generation
- ASS format generation
- Line wrapping for English text

Reference: docs/GOLDEN-EPISODE-CRITERIA.md
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field


class EnglishSubtitleConfig(BaseModel):
    """Configuration for English subtitle generation."""

    font_name: str = "Arial"
    font_size: int = 48
    primary_color: str = "&H00FFFFFF"
    secondary_color: str = "&H0000FFFF"
    outline_color: str = "&H00000000"
    back_color: str = "&H80000000"
    bold: bool = True
    italic: bool = False
    outline: int = 2
    shadow: int = 1
    margin_v: int = 30
    alignment: int = 2
    max_chars_per_line: int = 50
    rtl: bool = False  # English is LTR


class TranslatedSubtitle(BaseModel):
    """A single translated subtitle."""

    id: str
    arabic_text: str
    english_text: str
    start_seconds: float = 0.0
    end_seconds: float = 0.0
    confidence: float = 1.0


class EnglishSubtitleTrack(BaseModel):
    """Complete English subtitle track."""

    episode_id: str
    language: str = "en"
    subtitles: list[TranslatedSubtitle] = Field(default_factory=list)
    config: EnglishSubtitleConfig = Field(default_factory=EnglishSubtitleConfig)

    @property
    def total_duration(self) -> float:
        if not self.subtitles:
            return 0.0
        return max(s.end_seconds for s in self.subtitles)

    @property
    def average_confidence(self) -> float:
        if not self.subtitles:
            return 0.0
        return sum(s.confidence for s in self.subtitles) / len(self.subtitles)


class EnglishSubtitleEngine:
    """English subtitle generation engine.

    Data flow: Arabic subtitles → translate → format → export
    """

    # Simple Arabic to English translation dictionary for common football terms
    TRANSLATION_MAP = {
        "مرحبا": "Hello",
        "شكرا": "Thank you",
        "goals": "goals",
        "match": "match",
        "player": "player",
        "team": "team",
        "coach": "coach",
        "referee": "referee",
        "penalty": "penalty",
        "corner": "corner",
        "foul": "foul",
        "yellow card": "yellow card",
        "red card": "red card",
        "half time": "half time",
        "full time": "full time",
        "extra time": "extra time",
        "substitution": "substitution",
        "offside": "offside",
        " VAR ": "VAR",
        "goalkeeper": "goalkeeper",
        "defense": "defense",
        "midfield": "midfield",
        "attack": "attack",
        "stadium": "stadium",
        "crowd": "crowd",
        " fans": " fans",
        "championship": "championship",
        "league": "league",
        "cup": "cup",
        "final": "final",
        "semi-final": "semi-final",
        "quarter-final": "quarter-final",
        "transfer": "transfer",
        "contract": "contract",
        "injury": "injury",
        "training": "training",
        "press conference": "press conference",
        "interview": "interview",
        "goal": "goal",
        "score": "score",
        "win": "win",
        "lose": "lose",
        "draw": "draw",
        "victory": "victory",
        "defeat": "defeat",
    }

    def __init__(self) -> None:
        pass

    def translate_subtitle(
        self,
        arabic_text: str,
        start_seconds: float,
        end_seconds: float,
        subtitle_id: str = "",
    ) -> TranslatedSubtitle:
        """Translate a single Arabic subtitle to English."""
        english_text = self._translate_text(arabic_text)
        return TranslatedSubtitle(
            id=subtitle_id,
            arabic_text=arabic_text,
            english_text=english_text,
            start_seconds=start_seconds,
            end_seconds=end_seconds,
        )

    def _translate_text(self, arabic_text: str) -> str:
        """Translate Arabic text to English using dictionary + rules."""
        text = arabic_text.strip()

        # Apply translation map
        for ar, en in self.TRANSLATION_MAP.items():
            text = text.replace(ar, en)

        # If still mostly Arabic, mark as untranslated
        arabic_chars = sum(1 for c in text if "\u0600" <= c <= "\u06ff")
        if arabic_chars > len(text) * 0.3:
            return f"[AR] {arabic_text}"

        return text

    def translate_track(
        self,
        episode_id: str,
        arabic_subtitles: list[dict],
    ) -> EnglishSubtitleTrack:
        """Translate a complete track of Arabic subtitles."""
        translated = []
        for i, sub in enumerate(arabic_subtitles):
            ts = self.translate_subtitle(
                arabic_text=sub.get("text", ""),
                start_seconds=sub.get("start_seconds", 0.0),
                end_seconds=sub.get("end_seconds", 0.0),
                subtitle_id=sub.get("id", f"en_{i:04d}"),
            )
            translated.append(ts)

        return EnglishSubtitleTrack(
            episode_id=episode_id,
            subtitles=translated,
        )

    def export_srt(self, track: EnglishSubtitleTrack, output_path: str | Path) -> Path:
        """Export subtitles in SRT format."""
        path = Path(output_path)
        lines = []
        for i, sub in enumerate(track.subtitles, 1):
            start = self._format_srt_time(sub.start_seconds)
            end = self._format_srt_time(sub.end_seconds)
            lines.append(f"{i}")
            lines.append(f"{start} --> {end}")
            lines.append(sub.english_text)
            lines.append("")

        path.write_text("\n".join(lines), encoding="utf-8")
        return path

    def export_ass(self, track: EnglishSubtitleTrack, output_path: str | Path) -> Path:
        """Export subtitles in ASS format."""
        path = Path(output_path)
        config = track.config

        lines = [
            "[Script Info]",
            "Title: English Subtitles",
            "ScriptType: v4.00+",
            "WrapStyle: 0",
            "PlayResX: 1920",
            "PlayResY: 1080",
            "",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour,",
            "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut,",
            "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow,",
            "Alignment, MarginL, MarginR, MarginV, Encoding",
            (
                f"Style: Default,{config.font_name},{config.font_size},"
                f"{config.primary_color},{config.secondary_color},"
                f"{config.outline_color},{config.back_color},"
                f"{int(config.bold)},{int(config.italic)},0,0,100,100,0,0,1,"
                f"{config.outline},{config.shadow},{config.alignment},20,20,"
                f"{config.margin_v},1"
            ),
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR,",
            "MarginV, Effect, Text",
        ]
        events = []
        for sub in track.subtitles:
            start = self._format_ass_time(sub.start_seconds)
            end = self._format_ass_time(sub.end_seconds)
            text = sub.english_text.replace("\n", "\\N")
            events.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}")

        path.write_text("\n".join(lines + [""] + events) + "\n", encoding="utf-8")
        return path

    def _format_srt_time(self, seconds: float) -> str:
        """Format seconds to SRT timestamp (HH:MM:SS,mmm)."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def _format_ass_time(self, seconds: float) -> str:
        """Format seconds to ASS timestamp (H:MM:SS.cc)."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centis = int((seconds % 1) * 100)
        return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"

    def wrap_text(self, text: str, max_chars: int = 50) -> str:
        """Wrap English text at word boundaries."""
        if len(text) <= max_chars:
            return text

        words = text.split()
        lines = []
        current_line = []
        current_len = 0

        for word in words:
            if current_len + len(word) + 1 > max_chars and current_line:
                lines.append(" ".join(current_line))
                current_line = [word]
                current_len = len(word)
            else:
                current_line.append(word)
                current_len += len(word) + 1

        if current_line:
            lines.append(" ".join(current_line))

        return "\n".join(lines)

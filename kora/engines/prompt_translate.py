"""Smart Arabic to English prompt translation for Kora Studio.

Generative visual models on this stack understand English far better than
Arabic, while the writers and the story bible work in Arabic. This module
converts Arabic prompts, scene descriptions, and short discussion notes
into concise English image-generation prompts.

Translation strategy, cheapest first:

1. **Name protection** - character and club names from the World Bible are
   replaced with their canonical English forms so identity never drifts.
2. **Glossary pass** - longest-match-first replacement over football,
   cinematic, emotion, weather, clothing, and dialect vocabulary, using
   folded (diacritic-free) matching so spelling variants still hit.
3. **LLM assist** - remaining text is sent to Ollama with a strict
   visual-prompt template when configured and reachable. Failure is
   silent; the glossary result is returned with a warning.
4. **Assembly** - segments become comma-separated visual phrases.

The deterministic path needs no network and no GPU, so prompts can always
be generated offline; the LLM only improves fluency of leftover words.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

WORLD_BIBLE_DIR = Path(__file__).resolve().parents[2] / "ALAM_EL_KORA"

_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")
_SEGMENT_SPLIT_RE = re.compile(r"[،؛.!?\n]+")

# Diacritics, tatweel, and letter variants folded for matching.
_DIACRITICS_RE = re.compile(r"[\u064B-\u0652\u0670\u0640]")
_ALEF_RE = re.compile(r"[آأإٱ]")
_YA_RE = re.compile(r"[ىئ]")
_TA_MARBUTA_RE = re.compile(r"ة")

_ARABIC_INDIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def fold_arabic(text: str) -> str:
    """Normalize Arabic text for stable glossary matching."""
    text = _DIACRITICS_RE.sub("", text)
    text = _ALEF_RE.sub("ا", text)
    text = _YA_RE.sub("ي", text)
    text = _TA_MARBUTA_RE.sub("ه", text)
    text = text.translate(_ARABIC_INDIC_DIGITS)
    return text


def contains_arabic(text: str) -> bool:
    """True when the text carries any Arabic-block character."""
    return bool(_ARABIC_RE.search(text))


# ---------------------------------------------------------------------------
# Glossary
# ---------------------------------------------------------------------------

# Arabic phrase -> English visual phrase. Longest phrases win at match time.
GLOSSARY: dict[str, str] = {
    # Football: people
    "لاعب كرة قدم": "football player",
    "لاعب": "player",
    "حارس مرمى": "goalkeeper",
    "حارس": "goalkeeper",
    "مدافع": "defender",
    "لاعب وسط": "midfielder",
    "مهاجم": "striker",
    "قلب هجوم": "center forward",
    "قائد الفريق": "team captain",
    "كابتن": "captain",
    "مدرب": "coach",
    "المدرب": "the coach",
    "رئيس النادي": "club president",
    "الرئيس": "the president",
    "حكم": "referee",
    "مساعد حكم": "assistant referee",
    "مشجع": "fan",
    "مشجعين": "fans",
    "جمهور": "crowd",
    "الجماهير": "the crowd",
    "معلق": "commentator",
    "محلل": "pundit",
    "صحفي": "journalist",
    "مصور": "cameraman",
    "وكيل لاعبين": "football agent",
    "مذيعة": "female presenter",
    "مذيع": "presenter",
    "طبيب": "team doctor",
    "معالج": "physiotherapist",
    "مباراة": "match",
    "المباراة": "the match",
    "لاعبين": "players",
    "اللاعبين": "the players",
    "الفريق": "the team",
    "فريق": "team",
    "المنافس": "the rival",
    "خصم": "opponent",
    # Football: places and objects
    "ملعب كرة القدم": "football pitch",
    "ملعب": "pitch",
    "الملعب": "the stadium",
    "استاد": "stadium",
    "الاستاد": "the stadium",
    "مدرجات": "stands",
    "الجمهور في المدرجات": "crowd in the stands",
    "غرفة الملابس": "dressing room",
    "غرفة تبديل الملابس": "locker room",
    "قاعة المؤتمرات": "press conference room",
    "الصالة": "the hall",
    "مكتب": "office",
    "استوديو": "studio",
    "استوديو التحليل": "analysis studio",
    "الكابينة": "commentary booth",
    "مرمى": "goal",
    "المرمى": "the goal",
    "شباك المرمى": "goal net",
    "القائم": "goalpost",
    "العارضة": "crossbar",
    "كرة": "ball",
    "الكرة": "the ball",
    "كرة القدم": "football",
    "كورة": "ball",
    "شوط": "half",
    "الشوط الأول": "first half",
    "الشوط الثاني": "second half",
    "الوقت بدل الضائع": "stoppage time",
    "دكة البدلاء": "substitutes bench",
    "البدلاء": "substitutes",
    "خط التماس": "touchline",
    "الدائرة": "center circle",
    "ركلة جزاء": "penalty kick",
    "ركلة حرة": "free kick",
    "ركلة ركنية": "corner kick",
    "تسلل": "offside",
    "بطاقة صفراء": "yellow card",
    "بطاقة حمراء": "red card",
    "صافرة": "whistle",
    "الكأس": "the trophy",
    "كأس": "cup",
    "درع": "shield",
    "بطولة": "tournament",
    "الدوري": "the league",
    "مباراة ودية": "friendly match",
    "نهائي": "final",
    "نصف النهائي": "semi-final",
    "التدريب": "training",
    "تدريبات": "training session",
    "تمارين": "exercises",
    "الإحماء": "warm-up",
    "خطة اللعب": "tactics board",
    "التشكيل": "lineup",
    "تيشيرت": "jersey",
    "قميص": "shirt",
    "شورت": "shorts",
    "اللبس": "kit",
    "الزي": "outfit",
    "الشعار": "crest",
    "شعار النادي": "club crest",
    # Football: actions
    "يسدد": "shoots",
    "يمرر": "passes",
    "يعرقل": "tackles",
    "يحتفل": "celebrates",
    "يهتف": "chants",
    "يركض": "runs",
    "يقفز": "jumps",
    "يحرز هدف": "scores a goal",
    "هدف": "goal",
    "هدف رائع": "great goal",
    "الهدف": "the goal",
    "يفوز": "wins",
    "يخسر": "loses",
    "تعادل": "draws",
    "ينهي المباراة": "ends the match",
    "يلمس الكرة": "touches the ball",
    "يحمي المرمى": "guards the goal",
    # Emotions and expressions
    "سعيد": "happy",
    "يفرح": "joyful",
    "فرحان": "delighted",
    "حزين": "sad",
    "يبكي": "crying",
    "غاضب": "angry",
    "يصرخ": "shouting",
    "زعلان": "upset",
    "خائف": "scared",
    "قلق": "worried",
    "متوتر": "nervous",
    "متفاجئ": "shocked",
    "مندهش": "surprised",
    "مصدوم": "stunned",
    "محتار": "confused",
    "مصمم": "determined",
    "واثق": "confident",
    "فخور": "proud",
    "محرج": "embarrassed",
    "مستمتع": "amused",
    "يضحك": "laughing",
    "يبتسم": "smiling",
    "عابس": "frowning",
    "متعب": "exhausted",
    "نائم": "sleeping",
    "يفكر": "thinking",
    "ينظر": "looking",
    "يتفقد": "inspecting",
    "ملل": "bored",
    "حماس": "excited",
    "مندهش بشدة": "amazed",
    "وجه غاضب": "angry face",
    "وجه حزين": "sad face",
    "وجه سعيد": "happy face",
    "ابتسامة": "smile",
    "دموع": "tears",
    "عصبية": "tension",
    # Camera and composition
    "لقطة قريبة": "close-up shot",
    "لقطة متوسطة": "medium shot",
    "لقطة واسعة": "wide shot",
    "لقطة كاملة": "full body shot",
    "صورة شخصية": "portrait",
    "بورتريه": "portrait",
    "من الاعلى": "bird's eye view",
    "من الاعلي": "bird's eye view",
    "من الاسفل": "low angle view",
    "زاوية مائلة": "dutch angle",
    "من الخلف": "from behind",
    "من الامام": "front view",
    "كاميرا": "camera",
    "الكاميرا": "the camera",
    "بؤرة": "focus",
    "خلفية ضبابية": "blurred background",
    "عمق الميدان": "depth of field",
    "اغلاق": "close-up framing",
    "لقطة تأسيسية": "establishing shot",
    # Lighting, weather, time
    "اضواء كاشفة": "floodlights",
    "الاضواء": "the lights",
    "اضواء": "lights",
    "الاضواء الكاشفة": "stadium floodlights",
    "ليل": "night",
    "الليل": "night",
    "نهار": "daytime",
    "النهار": "daytime",
    "صباح": "morning",
    "الصباح": "morning",
    "مساء": "evening",
    "المساء": "evening",
    "غروب": "sunset",
    "شروق": "sunrise",
    "الضوء": "the light",
    "ضوء القمر": "moonlight",
    "شمس": "sun",
    "قمري": "moonlit",
    "مطر": "rain",
    "تمطر": "raining",
    "ممطر": "rainy",
    "ثلج": "snow",
    "ضباب": "fog",
    "غائم": "overcast",
    "مشمس": "sunny",
    "جو ماطر": "rainy weather",
    "عاصفة": "storm",
    "ريح": "wind",
    "الطقس": "the weather",
    "ليلة": "night scene",
    "الغد": "the next day",
    # Places and scenery
    "شارع": "street",
    "الشارع": "the street",
    "مدينة": "city",
    "المدينة": "the city",
    "حي": "neighborhood",
    "بيت": "house",
    "البيت": "the house",
    "منزل": "home",
    "حديقة": "garden",
    "شاطئ": "beach",
    "جبل": "mountain",
    "سماء": "sky",
    "السماء": "the sky",
    "نجوم": "stars",
    "الارض": "the ground",
    "عشب": "grass",
    "العشب": "the grass",
    "سور": "fence",
    "مدخل": "entrance",
    "ممر": "corridor",
    "باص": "bus",
    "سيارة": "car",
    "طائرة": "airplane",
    # Clothing and appearance
    "بدلة": "suit",
    "معطف": "coat",
    "جاكيت": "jacket",
    "بنطلون": "trousers",
    "حذاء": "shoes",
    "جزمة": "shoes",
    "قبعة": "hat",
    "شال": "scarf",
    "نظارة": "glasses",
    "ساعة": "watch",
    "شعر": "hair",
    "الشعر": "the hair",
    "طويل": "tall",
    "قصير": "short",
    "سمين": "heavy-set",
    "نحيف": "slim",
    "قوي": "muscular",
    "رياضى": "athletic",
    "رياضي": "athletic",
    "شاب": "young man",
    "فتاة": "young woman",
    "رجل": "man",
    "امرأة": "woman",
    "طفل": "child",
    "عجوز": "elderly man",
    "ذو بشرة": "with skin",
    # Descriptors and style
    "جميل": "beautiful",
    "ملحمي": "epic",
    "درامي": "dramatic",
    "كوميدي": "comedic",
    "مضحك": "funny",
    "خطير": "intense",
    "هادئ": "calm",
    "سريع": "fast",
    "بطيء": "slow",
    # Verb participles and Egyptian present-tense forms
    "واقف": "standing",
    "واقفة": "standing",
    "قاعد": "sitting",
    "قاعدة": "sitting",
    "نايم": "sleeping",
    "جري": "running",
    "بجري": "running",
    "بيركض": "running",
    "بيلعب": "playing",
    "يلعب": "playing",
    "بيلعب كورة": "playing football",
    "بيلعب كوره": "playing football",
    "بيشوت": "shooting the ball",
    "يشوت": "shooting the ball",
    "بيمرر": "passing the ball",
    "يمرر": "passing the ball",
    "بيحتفل": "celebrating",
    "يحتفل": "celebrating",
    "بيصرخ": "shouting",
    "يضحك": "laughing",
    "بيضحك": "laughing",
    "بيبكي": "crying",
    "بيتكلم": "speaking",
    "بيشاور": "gesturing",
    "بيبص": "looking",
    "بيمسك": "holding",
    "واقف جنب": "standing beside",
    "احتفال": "celebration",
    "احتفالات": "celebrations",
    "فرحة": "joy",
    "زعيق": "shouting",
    "نقاش": "discussion",
    "كلام": "speech",
    "مبسوط": "happy",
    "مبسوطة": "happy",
    "جدا": "very",
    "بيصوت": "calling out",
    "بيصوت عليه": "calling out to him",
    "جاب": "scoring",
    "جاب جون": "scoring a goal",
    "جون": "goal",
    "خط": "line",
    "ناحية": "toward",
    "نحيه": "toward",
    "ناحيه": "toward",
    "بعد": "after",
    "بعد ما": "after",
    "قبل": "before",
    "هو": "he",
    "هى": "she",
    "هي": "she",
    "هم": "they",
    "عليه": "on him",
    "عليها": "on her",
    "له": "for him",
    "لها": "for her",
    "كبير": "large",
    "صغير": "small",
    "جديد": "new",
    "قديم": "old",
    "ملون": "colorful",
    "واقعي": "realistic",
    "كرتوني": "cartoonish",
    "انمي": "anime",
    "انيميشن": "animation",
    "رسوم": "illustration",
    "رسمة": "drawing",
    "تصميم": "design",
    "خلفية": "background",
    "الخلفية": "the background",
    "اللون": "the color",
    "الوان": "colors",
    "تفاصيل": "details",
    "حركة": "motion",
    "ثابت": "static",
    "متحرك": "moving",
    # Dialect and function words (folded forms)
    "ده": "this",
    "دي": "this",
    "اللي": "which",
    "اللى": "which",
    "ازاي": "how",
    "ليه": "why",
    "امتى": "when",
    "فين": "where",
    "مين": "who",
    "ايه": "what",
    "اوى": "very",
    "اوي": "very",
    "شوية": "slightly",
    "خالص": "at all",
    "دلوقتي": "now",
    "النهارده": "today",
    "بكرة": "tomorrow",
    "امبارح": "yesterday",
    "عايز": "wants",
    "عاوز": "wants",
    "حاجة": "something",
    "مفيش": "no",
    "فيه": "has",
    "بين": "between",
    "فوق": "above",
    "تحت": "below",
    "جنب": "beside",
    "ورا": "behind",
    "قدام": "in front",
    "و": "and",
    "مع": "with",
    "من": "from",
    "الى": "to",
    "في": "in",
    "على": "on",
    "ال": "the",
}

# Dialect spellings folded to a canonical form before lookup.
DIALECT_FOLDS: dict[str, str] = {
    "كورة": "كرة",
    "إسود": "اسود",
    "ازاي": "كيف",
}

# Arabic clitics stripped before a second word lookup: definite article,
# conjunction waw, prepositions. Longest strips first.
_CLITIC_PREFIXES = ("وال", "بال", "كال", "فال", "لل", "ال", "و", "ف", "ب", "ك", "ل")

_ENGLISH_FILLER_STRIP = ("a scene showing ", "the scene shows ", "a picture of ")


@dataclass
class TranslationResult:
    """Outcome of one Arabic to English translation."""

    english: str
    method: str  # "passthrough" | "glossary" | "mixed" | "llm"
    source: str
    terms: list[tuple[str, str]] = field(default_factory=list)
    names: list[tuple[str, str]] = field(default_factory=list)
    untranslated: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class ArabicPromptTranslator:
    """Translate Arabic prompts and discussion notes to English prompts."""

    def __init__(
        self,
        world_bible_dir: Path | None = None,
        ollama_url: str | None = None,
        model: str | None = None,
        use_llm: bool = True,
        llm_timeout: float = 300.0,
    ) -> None:
        self._world_dir = world_bible_dir or WORLD_BIBLE_DIR
        self._use_llm = use_llm
        self._llm_timeout = llm_timeout
        self._ollama_url = (
            ollama_url or self._config_value("ollama_url") or "http://localhost:11434"
        ).rstrip("/")
        self._model = model or self._config_value("default_model") or "qwen3.5:9b"
        self._names: list[tuple[str, str]] = []
        self._load_names()
        self._folded_words: dict[str, str] = {
            fold_arabic(key): value for key, value in GLOSSARY.items()
        }

    # -- configuration ----------------------------------------------------

    def _config_value(self, key: str) -> str | None:
        try:
            from kora.core.config import KoraConfig

            config = KoraConfig.load()
            value = getattr(config, key, None)
            return str(value) if value else None
        except Exception:  # noqa: BLE001 - config is optional
            return None

    # -- name protection --------------------------------------------------

    def _load_names(self) -> None:
        """Load canonical Arabic to English name pairs from the World Bible."""
        try:
            import yaml
        except Exception:  # pragma: no cover - yaml is a hard dep in practice
            return

        for folder, keys in (("CHARACTERS", ("character",)), ("CLUBS", ("club",))):
            directory = self._world_dir / folder
            if not directory.exists():
                continue
            for path in directory.glob("*.yaml"):
                try:
                    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
                except Exception:  # noqa: BLE001
                    continue
                for key in keys:
                    entry = data.get(key) or {}
                    name_ar = str(entry.get("name_ar", "")).strip()
                    name_en = str(entry.get("name_en", "")).strip()
                    if name_ar and name_en:
                        self._names.append((name_ar, name_en))

        # Canonical spellings for the four launch characters, kept even if
        # a YAML is missing or incomplete.
        defaults = [
            ("حمزه عبد الحميد", "Hamza"),
            ("حمزة", "Hamza"),
            ("كوري", "Kory"),
            ("ابو دحقة", "Abu Dahka"),
            ("أبو دحقة", "Abu Dahka"),
            ("فريده", "Farida"),
            ("فريدة", "Farida"),
            ("راغب طيب", "Ragheb Tayeb"),
            ("حسام", "Hossam"),
            ("ابو صلاح", "Abu Salah"),
            ("أبو صلاح", "Abu Salah"),
        ]
        self._names.extend(defaults)
        # Longest Arabic name first so full names win over single tokens.
        self._names.sort(key=lambda pair: len(pair[0]), reverse=True)

    # -- public API -------------------------------------------------------

    def translate(
        self,
        text: str,
        context: str = "visual",
        allow_llm: bool | None = None,
    ) -> TranslationResult:
        """Translate Arabic text into an English prompt.

        ``context`` is one of ``visual``, ``scene``, or ``dialogue``.
        """
        source = (text or "").strip()
        if not source:
            return TranslationResult(english="", method="passthrough", source=source)

        if not contains_arabic(source):
            return TranslationResult(english=source, method="passthrough", source=source)

        protected, names = self._protect_names(source)
        glossary_text, terms, untranslated = self._glossary_pass(protected)

        residual_arabic = contains_arabic(glossary_text)
        use_llm = self._use_llm if allow_llm is None else allow_llm

        warnings: list[str] = []
        if residual_arabic and use_llm:
            llm_text = self._llm_translate(source, context)
            if llm_text:
                llm_protected, _ = self._protect_names(llm_text)
                method = "mixed" if terms else "llm"
                english = self._assemble(llm_protected, context)
                return TranslationResult(
                    english=english,
                    method=method,
                    source=source,
                    terms=terms,
                    names=names,
                    untranslated=self._leftover_arabic(glossary_text),
                    warnings=warnings,
                )
            warnings.append("LLM translation unavailable; glossary result used")

        if residual_arabic:
            warnings.append("some Arabic words have no glossary entry")

        method = "glossary" if terms else "passthrough"
        english = self._assemble(glossary_text, context)
        return TranslationResult(
            english=english,
            method=method,
            source=source,
            terms=terms,
            names=names,
            untranslated=self._leftover_arabic(glossary_text),
            warnings=warnings,
        )

    # -- passes -----------------------------------------------------------

    def _protect_names(self, text: str) -> tuple[str, list[tuple[str, str]]]:
        """Replace Arabic character and club names with canonical English.

        Matching runs on folded text, so spelling variants (ta marbuta vs
        heh, alef forms, ya forms) still protect the name.
        """
        found: list[tuple[str, str]] = []
        folded_text = fold_arabic(text)
        for name_ar, name_en in self._names:
            for variant in (name_ar, fold_arabic(name_ar)):
                if variant and variant in folded_text:
                    found.append((name_ar, name_en))
                    folded_text = folded_text.replace(variant, f" {name_en} ")
                    break
        return folded_text, found

    def _glossary_pass(self, text: str) -> tuple[str, list[tuple[str, str]], list[str]]:
        """Replace glossary phrases, longest first, on folded text."""
        terms: list[tuple[str, str]] = []
        segments = _SEGMENT_SPLIT_RE.split(text)
        rebuilt: list[str] = []

        for segment in segments:
            if not segment.strip():
                continue
            segment = self._fold_segment(segment)
            replaced = self._replace_longest(segment)
            rebuilt.append(replaced.text)
            terms.extend(replaced.terms)

        leftover = [w for w in " ".join(rebuilt).split() if contains_arabic(w)]
        return " ، ".join(r for r in rebuilt if r.strip()), terms, leftover

    def _fold_segment(self, segment: str) -> str:
        folded = fold_arabic(segment)
        for dialect, canonical in DIALECT_FOLDS.items():
            folded = folded.replace(fold_arabic(dialect), fold_arabic(canonical))
        return folded

    def _replace_longest(self, segment: str) -> "_Replaced":
        result = _Replaced()
        folded_glossary = sorted(
            ((fold_arabic(k), v, k) for k, v in GLOSSARY.items()),
            key=lambda item: len(item[0].split()),
            reverse=True,
        )
        remaining = segment
        for folded_key, english, original_key in folded_glossary:
            if not folded_key.strip():
                continue
            pattern = re.compile(rf"(?<!\S){re.escape(folded_key)}(?!\S)")
            if pattern.search(remaining):
                remaining = pattern.sub(f" {english} ", remaining)
                result.terms.append((original_key, english))

        # Second pass: bare words carrying clitics (al-, waw, bi-, ka-...)
        # never match the phrase table. Strip the clitic and retry.
        words = remaining.split()
        resolved: list[str] = []
        for word in words:
            if contains_arabic(word):
                english = self._word_lookup(word)
                if english:
                    result.terms.append((word, english))
                    resolved.append(english)
                    continue
            resolved.append(word)

        result.text = re.sub(r"\s+", " ", " ".join(resolved)).strip()
        return result

    def _word_lookup(self, word: str) -> str | None:
        """Look up one Arabic word, retrying with clitics stripped."""
        key = fold_arabic(word)
        if key in self._folded_words:
            return self._folded_words[key]
        for prefix in _CLITIC_PREFIXES:
            if key.startswith(prefix) and len(key) > len(prefix) + 1:
                stem = key[len(prefix) :]
                if stem in self._folded_words:
                    return self._folded_words[stem]
        return None

    def _leftover_arabic(self, text: str) -> list[str]:
        return sorted({w.strip("،.!?") for w in text.split() if contains_arabic(w)})

    # -- LLM assist -------------------------------------------------------

    def _llm_translate(self, text: str, context: str) -> str | None:
        """Ask Ollama for a fluent English prompt. Returns None on any failure."""
        templates = {
            "visual": (
                "You convert Arabic scene descriptions into English image-generation "
                "prompts for a stylized 2D football motion-comic. Output one concise "
                "English prompt: visual content only, comma-separated phrases, no "
                "explanations, no Arabic text, no quotation marks."
            ),
            "scene": (
                "You convert Arabic scene descriptions into English image-generation "
                "prompts. Describe only what is visible: subjects, action, place, "
                "lighting, camera framing. Comma-separated phrases, no explanations, "
                "no Arabic, no quotation marks."
            ),
            "dialogue": (
                "You translate Arabic dialogue into natural English suitable for "
                "subtitles and dubbing. Keep the speaker's tone and meaning. Output "
                "only the English translation, no explanations, no quotation marks."
            ),
        }
        system = templates.get(context, templates["visual"])
        try:
            import httpx

            payload = {
                "model": self._model,
                "prompt": f"{system}\n\nArabic input:\n{text}\n\nEnglish output:",
                "stream": False,
                "keep_alive": 0,
                "options": {"temperature": 0.2, "num_ctx": 4096},
            }
            response = httpx.post(
                f"{self._ollama_url}/api/generate",
                json=payload,
                timeout=self._llm_timeout,
            )
            response.raise_for_status()
            out = (response.json().get("response") or "").strip()
            out = out.strip("`\"' \n")
            for filler in _ENGLISH_FILLER_STRIP:
                if out.lower().startswith(filler):
                    out = out[len(filler) :]
            return out or None
        except Exception:  # noqa: BLE001 - any failure falls back to glossary
            return None

    # -- assembly ---------------------------------------------------------

    def _assemble(self, text: str, context: str) -> str:
        if context == "dialogue":
            return text.strip()

        phrases: list[str] = []
        for part in re.split(r"[،,]+", text):
            cleaned = re.sub(r"\s+", " ", part).strip(" .!؟?؛;")
            if cleaned:
                phrases.append(cleaned)

        seen: set[str] = set()
        unique: list[str] = []
        for phrase in phrases:
            key = phrase.lower()
            if key not in seen:
                seen.add(key)
                unique.append(self._collapse_repeats(phrase))
        return ", ".join(unique)

    @staticmethod
    def _collapse_repeats(phrase: str) -> str:
        """Drop consecutive duplicate words introduced by replacement."""
        words = phrase.split()
        collapsed: list[str] = []
        for word in words:
            if not collapsed or collapsed[-1].lower() != word.lower():
                collapsed.append(word)
        return " ".join(collapsed)


@dataclass
class _Replaced:
    text: str = ""
    terms: list[tuple[str, str]] = field(default_factory=list)


def translate_arabic_prompt(
    text: str,
    context: str = "visual",
    allow_llm: bool | None = None,
    **kwargs: Any,
) -> TranslationResult:
    """Module-level convenience wrapper around ArabicPromptTranslator."""
    return ArabicPromptTranslator(**kwargs).translate(text, context=context, allow_llm=allow_llm)

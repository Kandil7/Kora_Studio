"""Brand API routes for عالم الكورة (ALAM EL KORA)."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/brand", tags=["brand"])

BRAND = {
    "name_en": "ALAM EL KORA",
    "name_ar": "عالم الكورة",
    "tagline": "كل كورة ليها حكاية",
    "tagline_en": "Every ball has a story",
    "description": "عالم قصصي كروي عربي — أندية وبطولات وشخصيات أصلية، يعكس المشاعر والمواقف المعروفة في الكرة المصرية والعربية والعالمية",
    "type": "Storyworld IP",
    "mascot": "Kory",
    "colors": {
        "primary": "#0B1F3A",
        "accent": "#C99A2E",
        "neutral": "#F4F1EA",
        "secondary": "#1F6B4F",
        "urgent": "#E56B2F",
    },
    "color_names": {
        "primary": "كحلي ليلي (Navy)",
        "accent": "ذهبي معتّق (Antique Gold)",
        "neutral": "عاجي فاتح (Ivory)",
        "secondary": "أخضر ملعب (Pitch Green)",
        "urgent": "برتقالي حماسي (Urgent Orange)",
    },
    "color_ratio": "60% navy, 20% ivory, 10% gold, 7% green, 3% orange",
    "fonts": {
        "display": "Cairo Black",
        "body": "Tajawal",
        "data": "IBM Plex Sans Arabic",
        "english": "Space Grotesk",
    },
    "logo_concept": "بوابة المدرج — شكل هندسي يمثل مدخل مدرج أو قوس ملعب",
    "tagline_variants": [
        "كل كورة ليها حكاية",
        "في عالم الكورة، كل ماتش له قصة",
        "عالم واحد… كل الأندية",
    ],
}


@router.get("/summary")
def brand_summary() -> dict:
    """Get brand summary."""
    return {
        "name": BRAND["name_en"],
        "name_ar": BRAND["name_ar"],
        "tagline": BRAND["tagline"],
        "tagline_en": BRAND["tagline_en"],
        "description": BRAND["description"],
        "type": BRAND["type"],
        "mascot": BRAND["mascot"],
        "colors": BRAND["colors"],
        "fonts": BRAND["fonts"],
        "logo_concept": BRAND["logo_concept"],
    }


@router.get("/colors")
def brand_colors() -> dict:
    """Get brand color palette."""
    return {
        "palette": BRAND["colors"],
        "names": BRAND["color_names"],
        "ratio": BRAND["color_ratio"],
    }


@router.get("/fonts")
def brand_fonts() -> dict:
    """Get brand typography specs."""
    return BRAND["fonts"]


@router.get("/red-lines")
def brand_red_lines() -> dict:
    """Get brand red lines and policies."""
    return {
        "absolute": [
            "No real-world politics — no presidents, no wars, no elections",
            "No personal attacks — comedy targets roles, not people",
            "No religious humor — off-limits entirely",
            "No explicit content — family-friendly",
            "No football misinformation — rules of the game are respected",
            "No real brand names — all brands are fictional",
            "No hate speech — comedy, not cruelty",
        ],
        "comedy_policy": {
            "mock": [
                "القرار الإداري الغبي",
                "التناقض بين الكلام والواقع",
                "المبالغة الإعلامية",
                "الحظ السيئ",
                "البيروقراطية",
                "غرور الشخصيات الأصلية",
                "التكتيك المعقد في موقف بسيط",
            ],
            "never_mock": [
                "الجمهور كفئة",
                "شكل أو دين أو لهجة أو أصل الأشخاص",
                "الإصابات أو المآسي الشخصية",
                "اتهامات حقيقية أو شائعات واقعية",
                "خسارة نادي حقيقي باعتبارها إهانة لجمهوره",
                "لاعب حقيقي في موقف مختلق ومهين",
            ],
        },
        "naming_policy": {
            "original": "أندية وأسماء وشخصيات عالم الكورة خيالية أصلية بالكامل",
            "real_names": "يمكن ذكر أسماء لاعبين حقيقيين في سياق خبر موثوق فقط، بلا اختلاق أو تشويه",
            "logos": "لا تجعل شعارات أو صور حقيقية أصولًا ثابتة للبراند",
        },
    }


@router.get("/platforms")
def brand_platforms() -> dict:
    """Get platform specifications."""
    return {
        "youtube": {"type": "long-form", "duration": "3-6min", "universe": "PRIME"},
        "tiktok": {"type": "short-form", "duration": "20-45s", "universe": "TRENDVERSE"},
        "instagram": {"type": "short-form", "duration": "20-45s", "universe": "TRENDVERSE"},
        "twitter": {"type": "micro", "duration": "text + media", "universe": "TRENDVERSE"},
    }


@router.get("/taglines")
def brand_taglines() -> list[dict]:
    """Get tagline variants."""
    return [{"text": v, "primary": i == 0} for i, v in enumerate(BRAND["tagline_variants"])]


@router.post("/review")
def brand_review(content: dict) -> dict:
    """Review content against brand guidelines."""
    text = content.get("text", "")
    red_lines = brand_red_lines()
    issues = []

    for line in red_lines["absolute"]:
        keywords = line.lower().split()[:3]
        if any(word in text.lower() for word in keywords):
            issues.append(f"Potential red line: {line}")

    return {
        "passed": len(issues) == 0,
        "issues": issues,
        "text_length": len(text),
    }

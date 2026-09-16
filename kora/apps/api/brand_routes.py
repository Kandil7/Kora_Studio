"""Brand API routes for Kora Comedy."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/brand", tags=["brand"])


@router.get("/summary")
def brand_summary() -> dict:
    """Get brand summary."""
    return {
        "name": "Kora Comedy",
        "name_ar": "كورة كوميدي",
        "tagline": "من النيل للعالم... كرة واحدة",
        "parent": "Kora Studio",
        "mascot": "Kory",
        "colors": {
            "primary": "#0A0A0A",
            "secondary": "#00FF87",
            "accent": "#FFD700",
        },
    }


@router.get("/colors")
def brand_colors() -> dict:
    """Get brand color palette."""
    return {
        "primary": "#0A0A0A",
        "secondary": "#00FF87",
        "accent": "#FFD700",
        "ratio": "70% black, 20% green, 10% gold",
    }


@router.get("/red-lines")
def brand_red_lines() -> list[str]:
    """Get brand red lines."""
    return [
        "No real-world politics",
        "No personal attacks",
        "No religious humor",
        "No explicit content",
        "No football misinformation",
        "No real brand names",
        "No hate speech",
    ]


@router.get("/platforms")
def brand_platforms() -> dict:
    """Get platform specifications."""
    return {
        "youtube": {"type": "long-form", "duration": "10-20min"},
        "tiktok": {"type": "short-form", "duration": "30-60s"},
        "instagram": {"type": "short-form", "duration": "30-60s"},
        "twitter": {"type": "micro", "duration": "text + media"},
    }


@router.post("/review")
def brand_review(content: dict) -> dict:
    """Review content against brand guidelines."""
    text = content.get("text", "")
    red_lines = brand_red_lines()
    issues = []
    for line in red_lines:
        if any(word in text.lower() for word in line.lower().split()[:3]):
            issues.append(f"Potential red line: {line}")
    return {
        "passed": len(issues) == 0,
        "issues": issues,
        "text_length": len(text),
    }

"""World Bible API routes for Alam El Kora."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from kora.core.world_bible import WorldBible, load_world_bible

router = APIRouter(prefix="/api/world", tags=["world-bible"])

_bible: WorldBible | None = None


def _get_bible() -> WorldBible:
    global _bible
    if _bible is None:
        _bible = load_world_bible()
    return _bible


@router.get("/summary")
def world_summary() -> dict:
    """Get world bible summary."""
    bible = _get_bible()
    return bible.summary()


@router.get("/clubs")
def list_clubs(region: str | None = None, country: str | None = None) -> list[dict]:
    """List clubs, optionally filtered by region or country."""
    bible = _get_bible()
    if region:
        clubs = bible.get_clubs_by_region(region)
    elif country:
        clubs = bible.get_clubs_by_country(country)
    else:
        clubs = list(bible.clubs.values())
    return [
        {
            "id": c.id,
            "name_ar": c.name_ar,
            "name_en": c.name_en,
            "city": c.city,
            "country": c.country,
            "region": c.region,
            "founded": c.founded,
            "colors": c.colors,
            "rival": c.rival,
        }
        for c in clubs
    ]


@router.get("/clubs/{club_id}")
def get_club(club_id: str) -> dict:
    """Get a specific club."""
    bible = _get_bible()
    if club_id not in bible.clubs:
        raise HTTPException(status_code=404, detail=f"Club '{club_id}' not found")
    c = bible.clubs[club_id]
    return {
        "id": c.id,
        "name_ar": c.name_ar,
        "name_en": c.name_en,
        "city": c.city,
        "country": c.country,
        "region": c.region,
        "founded": c.founded,
        "identity": c.identity,
        "motto": c.motto,
        "colors": c.colors,
        "stadium": c.stadium,
        "rival": c.rival,
        "comedy_traits": c.comedy_traits,
        "universe": c.universe,
    }


@router.get("/clubs/{club_id}/rival")
def get_club_rival(club_id: str) -> dict:
    """Get a club and its rival."""
    bible = _get_bible()
    club, rival = bible.get_rivalry(club_id)
    if not club:
        raise HTTPException(status_code=404, detail=f"Club '{club_id}' not found")
    return {
        "club": {"id": club.id, "name_ar": club.name_ar, "name_en": club.name_en},
        "rival": {"id": rival.id, "name_ar": rival.name_ar, "name_en": rival.name_en}
        if rival
        else None,
    }


@router.get("/characters")
def list_characters(role: str | None = None, char_type: str | None = None) -> list[dict]:
    """List characters, optionally filtered by role or type."""
    bible = _get_bible()
    if role:
        chars = bible.get_characters_by_role(role)
    elif char_type:
        chars = bible.get_characters_by_type(char_type)
    else:
        chars = list(bible.characters.values())
    return [
        {
            "id": c.id,
            "name_ar": c.name_ar,
            "name_en": c.name_en,
            "type": c.type,
            "role": c.role,
            "universe": c.universe,
        }
        for c in chars
    ]


@router.get("/characters/{char_id}")
def get_character(char_id: str) -> dict:
    """Get a specific character."""
    bible = _get_bible()
    if char_id not in bible.characters:
        raise HTTPException(status_code=404, detail=f"Character '{char_id}' not found")
    c = bible.characters[char_id]
    return {
        "id": c.id,
        "name_ar": c.name_ar,
        "name_en": c.name_en,
        "type": c.type,
        "role": c.role,
        "universe": c.universe,
        "personality": c.personality,
        "catchphrases": c.catchphrases,
        "relationships": c.relationships,
        "quotes": c.quotes,
        "comedy_scenes": c.comedy_scenes,
    }


@router.get("/tournaments")
def list_tournaments(t_type: str | None = None) -> list[dict]:
    """List tournaments, optionally filtered by type."""
    bible = _get_bible()
    if t_type:
        tours = bible.get_tournaments_by_type(t_type)
    else:
        tours = list(bible.tournaments.values())
    return [
        {
            "id": t.id,
            "name_ar": t.name_ar,
            "name_en": t.name_en,
            "type": t.type,
            "level": t.level,
            "teams": t.teams,
            "season": t.season,
        }
        for t in tours
    ]


@router.get("/tournaments/{tour_id}")
def get_tournament(tour_id: str) -> dict:
    """Get a specific tournament."""
    bible = _get_bible()
    if tour_id not in bible.tournaments:
        raise HTTPException(status_code=404, detail=f"Tournament '{tour_id}' not found")
    t = bible.tournaments[tour_id]
    return {
        "id": t.id,
        "name_ar": t.name_ar,
        "name_en": t.name_en,
        "type": t.type,
        "level": t.level,
        "format": t.format,
        "teams": t.teams,
        "season": t.season,
        "comedy_elements": t.comedy_elements,
        "universe": t.universe,
    }


@router.get("/coaches")
def list_coaches(club: str | None = None) -> list[dict]:
    """List coaches, optionally filtered by club."""
    bible = _get_bible()
    if club:
        coaches = bible.get_coaches_by_club(club)
    else:
        coaches = list(bible.coaches.values())
    return [
        {
            "id": c.id,
            "name_ar": c.name_ar,
            "name_en": c.name_en,
            "nationality": c.nationality,
            "current_club": c.current_club,
            "tactics": c.tactics,
        }
        for c in coaches
    ]


@router.get("/coaches/{coach_id}")
def get_coach(coach_id: str) -> dict:
    """Get a specific coach."""
    bible = _get_bible()
    if coach_id not in bible.coaches:
        raise HTTPException(status_code=404, detail=f"Coach '{coach_id}' not found")
    c = bible.coaches[coach_id]
    return {
        "id": c.id,
        "name_ar": c.name_ar,
        "name_en": c.name_en,
        "nationality": c.nationality,
        "current_club": c.current_club,
        "tactics": c.tactics,
        "personality": c.personality,
        "quotes": c.quotes,
    }


@router.get("/media")
def list_media(media_type: str | None = None) -> list[dict]:
    """List media personalities, optionally filtered by type."""
    bible = _get_bible()
    if media_type:
        media = bible.get_media_by_type(media_type)
    else:
        media = list(bible.media.values())
    return [
        {
            "id": m.id,
            "name_ar": m.name_ar,
            "name_en": m.name_en,
            "type": m.type,
            "channel": m.channel,
            "show": m.show,
            "specialty": m.specialty,
        }
        for m in media
    ]


@router.get("/media/{media_id}")
def get_media_person(media_id: str) -> dict:
    """Get a specific media personality."""
    bible = _get_bible()
    if media_id not in bible.media:
        raise HTTPException(status_code=404, detail=f"Media '{media_id}' not found")
    m = bible.media[media_id]
    return {
        "id": m.id,
        "name_ar": m.name_ar,
        "name_en": m.name_en,
        "type": m.type,
        "channel": m.channel,
        "show": m.show,
        "specialty": m.specialty,
        "personality": m.personality,
        "catchphrases": m.catchphrases,
        "comedy_style": m.comedy_style,
    }


@router.get("/stadiums")
def list_stadiums(country: str | None = None) -> list[dict]:
    """List stadiums, optionally filtered by country."""
    bible = _get_bible()
    if country:
        stadiums = bible.get_stadiums_by_country(country)
    else:
        stadiums = list(bible.stadiums.values())
    return [
        {
            "id": s.id,
            "name_ar": s.name_ar,
            "name_en": s.name_en,
            "city": s.city,
            "country": s.country,
            "capacity": s.capacity,
            "home_clubs": s.home_clubs,
        }
        for s in stadiums
    ]


@router.get("/stadiums/{stadium_id}")
def get_stadium(stadium_id: str) -> dict:
    """Get a specific stadium."""
    bible = _get_bible()
    if stadium_id not in bible.stadiums:
        raise HTTPException(status_code=404, detail=f"Stadium '{stadium_id}' not found")
    s = bible.stadiums[stadium_id]
    return {
        "id": s.id,
        "name_ar": s.name_ar,
        "name_en": s.name_en,
        "city": s.city,
        "country": s.country,
        "capacity": s.capacity,
        "home_clubs": s.home_clubs,
        "surface": s.surface,
        "atmosphere": s.atmosphere,
    }


@router.get("/universes")
def list_universes() -> list[dict]:
    """List all universes."""
    bible = _get_bible()
    return [
        {
            "code": u.code,
            "name_ar": u.name_ar,
            "name_en": u.name_en,
            "purpose": u.purpose,
        }
        for u in bible.universes.values()
    ]


@router.get("/map")
def world_map() -> dict:
    """Get world map of clubs grouped by country."""
    bible = _get_bible()
    return bible.get_world_map()


@router.get("/pipeline")
def content_pipeline() -> dict:
    """Get the content engine pipeline."""
    bible = _get_bible()
    return bible.get_content_pipeline()

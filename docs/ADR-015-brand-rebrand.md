# ADR-015: Brand Rebrand to عالم الكورة (ALAM EL KORA)

**Date:** 2026-09-18  
**Status:** Accepted  
**Deciders:** Project Owner

## Context

The project was originally branded as "Kora Studio" (production tool) and "Kora Comedy" (content brand). The original branding had several issues:

1. **Name confusion:** "Kora Studio" sounded like a production tool, not an entertainment brand
2. **Nile-centric positioning:** "من النيل للعالم" gave an Egyptian/Ahly-biased impression
3. **Mascot dependency:** "Kory" (sentient football) was the only IP, creating a single point of failure
4. **No storyworld structure:** The brand lacked a clear universe/canon system
5. **Color conflicts:** Brand colors (#0A0A0A, #00FF87, #FFD700) overlapped with club colors

## Decision

Rebrand the entire project to "عالم الكورة (ALAM EL KORA)" with:

- **Type:** Storyworld IP (not comedy channel)
- **Tagline:** "كل كورة ليها حكاية" (neutral, Arabic-wide)
- **Colors:** Navy #0B1F3A + Gold #C99A2E + Ivory #F4F1EA + Green #1F6B4F + Orange #E56B2F
- **Characters:** 4 launch characters with Want/Flaw/Conflict/Comedy/Arc
- **Clubs:** 4 launch clubs with identity/style/rival/dramatic_flaw
- **Universes:** 2 launch (PRIME + TRENDVERSE), 4 post-launch
- **Production:** AI-assisted motion comics
- **Real person policy:** Mention in news context only, never as brand foundation

## Consequences

### Positive
- Clear brand identity as storyworld IP
- Neutral positioning (not Egyptian-only, not club-biased)
- Ownable characters and clubs (no legal risk from real names)
- Scalable universe system for future content
- Phase launch strategy (small → prove → expand)

### Negative
- Large codebase change (~4000 lines across ~55 files)
- Existing audience may be confused by name change
- Need to rebuild brand recognition from scratch

### Risks Mitigated
- Legal risk from real player/club references
- Brand color conflicts with club colors
- Single-point-of-failure mascot dependency
- Expansion limitations of Nile-centric positioning

## References

- `ALAM_EL_KORA/WORLD_BIBLE.md` — World constitution
- `ALAM_EL_KORA/BRAND_KIT.md` — Visual identity guide
- `docs/03-brand-architecture.md` — Architecture overview
- `kora/apps/api/brand_routes.py` — Brand API

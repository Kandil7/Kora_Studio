# عالم الكورة — Asset Library

> مكتبة الأصول البصرية — Visual Asset Library

---

## Directory Structure

```
ASSETS/
├── brand/
│   ├── tokens.yaml              # Brand color/font/logo tokens
│   ├── logo/
│   │   ├── LOGO_SPEC.md         # Logo concept & SVG specs
│   │   ├── aek_logo_primary.svg
│   │   ├── aek_logo_mark.svg
│   │   └── ...
│   ├── icons/
│   │   └── (brand icons)
│   └── typography/
│       └── (font files)
│
├── universes/
│   ├── UNIVERSE_ICONS_SPEC.md   # All 6 universe icon specs & prompts
│   ├── prime/
│   ├── trendverse/
│   ├── what_if/
│   ├── chaos/
│   ├── legends/
│   └── mockumentary/
│
├── clubs/
│   ├── CLUB_ASSETS_SPEC.md      # All 4 club asset specs & prompts
│   ├── nile_fc/
│   ├── fortress_fc/
│   ├── sky_hilal_fc/
│   └── madrid_royal_fc/
│
├── broadcast/
│   ├── BROADCAST_SPEC.md        # Scoreboard, breaking news, lower thirds
│   ├── scoreboards/
│   ├── lower_thirds/
│   ├── breaking_news/
│   ├── match_cards/
│   └── subtitles/
│
├── social/
│   ├── SOCIAL_TEMPLATES_SPEC.md # YouTube, TikTok, Instagram templates
│   ├── youtube_thumbnails/
│   ├── tiktok_covers/
│   ├── instagram_posts/
│   └── story_templates/
│
├── characters/
│   ├── CHARACTER_ASSETS_SPEC.md # All 4 character specs & prompts
│   ├── hamza/
│   ├── ragheb_tayeb/
│   ├── hossam/
│   └── abu_salah/
│
└── comfyui/
    ├── ALL_PROMPTS.md           # All ComfyUI prompts consolidated
    ├── reference_images/
    ├── backgrounds/
    ├── overlays/
    └── image_prompts/
```

---

## Quick Reference

### Brand Colors

| Role | Color | Hex |
|---|---|---|
| Primary | Navy | `#0B1F3A` |
| Accent | Gold | `#C99A2E` |
| Neutral | Ivory | `#F4F1EA` |
| Secondary | Green | `#1F6B4F` |
| Urgent | Orange | `#E56B2F` |

### Club Colors

| Club | Primary | Secondary | Tertiary |
|---|---|---|---|
| Nile FC | `#D32F2F` | `#FFD700` | `#FFFFFF` |
| Fortress FC | `#FFFFFF` | `#000000` | `#FFD700` |
| Sky Hilal FC | `#1E40AF` | `#FFFFFF` | `#C99A2E` |
| Madrid Royal FC | `#FFFFFF` | `#1E3A5F` | `#C99A2E` |

### Universe Icons

| Universe | Icon | Color |
|---|---|---|
| PRIME | Stadium arch + football | Navy + Gold |
| TRENDVERSE | Lightning bolt in circle | Orange |
| WHAT IF | Branching path + ? | Purple |
| CHAOS | Broken whistle | Red |
| LEGENDS | Crowned flame | Gold |
| MOCKUMENTARY | Camera + film strip | Gray |

---

## Generation Workflow

1. **Read spec** — Check the relevant SPEC.md file
2. **Copy prompt** — Use prompt from ALL_PROMPTS.md
3. **Generate** — Run via ComfyUI or `kora visual generate`
4. **Select** — Choose best result
5. **Clean** — Edit in Figma/Illustrator if needed
6. **Export** — Save to correct directory with proper naming
7. **Document** — Update spec file with final paths

---

## File Naming

```
{category}_{name}_{variant}_{size}.{ext}

Examples:
brand_logo_primary_1024.png
universe_prime_icon_48.png
club_nile_fc_crest_64.png
character_hamza_portrait_1024.png
broadcast_scoreboard_landscape_1920x1080.png
social_youtube_thumbnail_1280x720.png
```

---

## Priority Order

Generate assets in this order:

1. **Brand Mark** — Logo (بوابة المدرج)
2. **PRIME + TRENDVERSE icons** — Only 2 launch universes
3. **YouTube Thumbnail template** — 16:9
4. **TikTok Cover template** — 9:16
5. **Scoreboard + Breaking News + Lower Thirds** — Broadcast overlay
6. **Crests for 4 launch clubs** — Nile, Fortress, Sky Hilal, Madrid
7. **Character Reference Sheets** — Hamza, Ragab, Hossam, Abu Salah
8. **Production backgrounds** — Office, studio, locker room, stadium
9. **Remaining universe icons** — Post-launch
10. **Social templates** — Instagram, Twitter

---

## Spec Files

| File | Content |
|---|---|
| `brand/tokens.yaml` | All brand tokens (colors, fonts, logo specs) |
| `brand/logo/LOGO_SPEC.md` | Logo concept, variants, SVG specs |
| `universes/UNIVERSE_ICONS_SPEC.md` | 6 universe icon specs & prompts |
| `clubs/CLUB_ASSETS_SPEC.md` | 4 club crest/kit/stadium specs & prompts |
| `broadcast/BROADCAST_SPEC.md` | Scoreboard, breaking news, lower thirds |
| `social/SOCIAL_TEMPLATES_SPEC.md` | YouTube, TikTok, Instagram templates |
| `characters/CHARACTER_ASSETS_SPEC.md` | 4 character reference sheet specs & prompts |
| `comfyui/ALL_PROMPTS.md` | All ComfyUI prompts consolidated |

# عالم الكورة — Social Media Templates

> قوالب المنصات — Platform Templates

---

## Overview

Social media templates ensure consistent branding across all platforms.
Each template has specific dimensions, safe zones, and element placement.

---

## 1. YouTube Thumbnail (1280×720)

### Layout

```
┌─────────────────────────────────────────────────────────┐
│ [Logo Mark]                                             │
│                                                         │
│   ┌─────────┐      ┌────────────────┐                  │
│   │Character│      │   HEADLINE     │                  │
│   │  Face   │      │   Cairo Bold   │                  │
│   │  Large  │      │   2-4 words    │                  │
│   └─────────┘      └────────────────┘                  │
│                                                         │
│              [Conflict Element: cup/transfer card/etc]  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Rules

- **Safe area:** Center of image
- **Max text:** 4 words only
- **Character face:** Large, high contrast
- **Logo mark:** Top-left corner
- **Colors:** Navy #0B1F3A + club color + gold accent

### Text Examples

| Good | Bad |
|---|---|
| رجب اتجنن! | اجتماع رجب طيب وحسام البدري بعد خسارة النيل |
| صفقة القرن؟ | هل يمكن لحمزة أن ينتقل إلى أوروبا؟ |
| حمزة رايح؟ | تحليل مباراة النيل والقلعة في الدوري المصري |
| الحكم اعتزل! | رد فعل أبو صلاح على قرار الحكم في المباراة |

### Prompt

```
Arabic football YouTube thumbnail, 1280x720 pixels.
Navy blue (#0B1F3A) background with dramatic lighting.
Large character face on left side, expressive reaction.
Space for 2-4 word Arabic headline on right.
Sports broadcast style, high contrast, cinematic,
no real club logos, no real player faces.
```

### Files

```
social/youtube_thumbnails/
├── thumbnail_template_blank.png
├── thumbnail_template_character_left.png
├── thumbnail_template_character_right.png
├── thumbnail_template_split.png
└── thumbnail_template_dramatic.png
```

---

## 2. TikTok / Reels Cover (1080×1920)

### Layout

```
┌─────────────────────────────────────────────────────────┐
│                                                         │
│                  (Safe zone - UI overlays)               │
│                                                         │
│   ┌─────────────────────────────────────────────────┐  │
│   │                                                 │  │
│   │              [Character Face]                   │  │
│   │              Large, center                      │  │
│   │                                                 │  │
│   │              [HEADLINE]                         │  │
│   │              3-5 words                          │  │
│   │                                                 │  │
│   │              [Universe Icon]                    │  │
│   │                                                 │  │
│   └─────────────────────────────────────────────────┘  │
│                                                         │
│                  (Bottom 20% - UI overlays)              │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Rules

- **Safe area:** Center vertical
- **Bottom 20%:** No important text (UI overlays)
- **Max text:** 5 words
- **Character face:** Large, center
- **Universe icon:** Below headline

### Prompt

```
Arabic football TikTok cover, 1080x1920 pixels.
Navy blue (#0B1F3A) background with dramatic lighting.
Large character face in center, expressive reaction.
Space for 3-5 word Arabic headline below.
Sports broadcast style, vertical format,
no real club logos, no real player faces.
Safe zone for UI overlays at top and bottom 20%.
```

### Files

```
social/tiktok_covers/
├── tiktok_template_blank.png
├── tiktok_template_character_center.png
├── tiktok_template_dramatic.png
└── tiktok_template_reaction.png
```

---

## 3. Instagram Post (1080×1080)

### Layout

```
┌─────────────────────────────────────────────────────────┐
│                                                         │
│   [Logo Mark]                                           │
│                                                         │
│   ┌─────────────────────────────────────────────────┐  │
│   │                                                 │  │
│   │              [Content Image]                    │  │
│   │              Character/Scene                    │  │
│   │                                                 │  │
│   └─────────────────────────────────────────────────┘  │
│                                                         │
│   ┌─────────────────────────────────────────────────┐  │
│   │   [Caption Overlay]                             │  │
│   │   Short text, Cairo Bold                        │  │
│   └─────────────────────────────────────────────────┘  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Prompt

```
Arabic football Instagram post, 1080x1080 pixels.
Navy blue (#0B1F3A) background with gold (#C99A2E) accents.
Content image area with caption overlay below.
Sports broadcast style, clean modern design,
no real club logos, Arabic typography.
```

### Files

```
social/instagram_posts/
├── instagram_template_blank.png
├── instagram_template_character.png
├── instagram_template_match_result.png
├── instagram_template_transfer.png
└── instagram_template_quote.png
```

---

## 4. Instagram Story (1080×1920)

### Layout

```
┌─────────────────────────────────────────────────────────┐
│                                                         │
│   [Logo Mark]                                           │
│                                                         │
│   ┌─────────────────────────────────────────────────┐  │
│   │                                                 │  │
│   │              [Content Image]                    │  │
│   │              Character/Scene                    │  │
│   │                                                 │  │
│   └─────────────────────────────────────────────────┘  │
│                                                         │
│   ┌─────────────────────────────────────────────────┐  │
│   │   [Swipe Up / Link Sticker Area]                │  │
│   └─────────────────────────────────────────────────┘  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Files

```
social/story_templates/
├── story_template_blank.png
├── story_template_character.png
├── story_template_poll.png
├── story_template_question.png
└── story_template_countdown.png
```

---

## 5. Twitter/X Post (1200×675)

### Layout

```
┌─────────────────────────────────────────────────────────┐
│                                                         │
│   [Logo Mark]     [Content Image]                       │
│                                                         │
│   ┌─────────────────────────────────────────────────┐  │
│   │   [Caption Overlay]                             │  │
│   │   Short text, Cairo Bold                        │  │
│   └─────────────────────────────────────────────────┘  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Files

```
social/instagram_posts/
├── twitter_template_blank.png
├── twitter_template_character.png
└── twitter_template_match_result.png
```

---

## Text Guidelines

### Font Usage

| Platform | Title Font | Body Font |
|---|---|---|
| YouTube | Cairo ExtraBold 48px | Tajawal Regular 24px |
| TikTok | Cairo ExtraBold 36px | Tajawal Regular 20px |
| Instagram | Cairo ExtraBold 32px | Tajawal Regular 18px |
| Twitter | Cairo ExtraBold 28px | Tajawal Regular 16px |

### Color Usage

| Element | Color |
|---|---|
| Title text | White #FFFFFF or Ivory #F4F1EA |
| Accent text | Gold #C99A2E |
| Urgent text | Orange #E56B2F |
| Background | Navy #0B1F3A |
| Club accent | Club primary color |

---

## Generation Workflow

1. **Generate character portrait** — Use character prompts
2. **Generate background** — Navy with dramatic lighting
3. **Compose in Figma** — Place character, add text
4. **Add brand elements** — Logo mark, universe icon
5. **Export** — PNG for each platform
6. **Test** — Check on mobile devices
7. **Document** — Update this file with final paths

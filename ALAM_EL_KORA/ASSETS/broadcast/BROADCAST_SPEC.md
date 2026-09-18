# عالم الكورة — Broadcast Templates Spec

> أصول البث والمحتوى — Broadcast & Content Assets

---

## Overview

Broadcast assets give every video a professional sports broadcast feel.
These are the most-viewed brand elements after the logo.

---

## 1. Scoreboard

### Layout

```
┌─────────────────────────────────────────────────────────┐
│                                                         │
│  [نادي النيل]     2 — 1     [نادي القلعة]              │
│      [crest]                    [crest]                 │
│                                                         │
│                    الدقيقة 89                           │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Specs

| Variant | Dimensions | Usage |
|---|---|---|
| Landscape | 1920×1080 | Full video overlay |
| Vertical | 1080×1920 | TikTok/Reels |
| Match Card | 1080×1080 | Instagram post |
| Result Card | 1280×720 | YouTube thumbnail element |

### Colors

- Background: Navy #0B1F3A at 90% opacity
- Score: White #FFFFFF
- Club names: White #FFFFFF
- Minute: Gold #C99A2E
- Crest area: Club primary color

### Prompt

```
Professional sports broadcast scoreboard overlay for Arabic football.
Navy blue (#0B1F3A) background with gold (#C99A2E) accents.
Two club names in Arabic with score in center.
Clean modern sports broadcast design, flat style,
no real club logos, transparent edges,
16:9 landscape format, ready for video overlay.
```

### Files

```
broadcast/scoreboards/
├── scoreboard_landscape_16x9.png
├── scoreboard_vertical_9x16.png
├── match_result_card.png
├── league_table_card.png
└── player_transfer_card.png
```

---

## 2. Breaking News

### Layout

```
┌─────────────────────────────────────────────────────────┐
│ [TRENDVERSE icon]  خبر من عالم الكورة                   │
│ ════════════════════════════════════════════════════════ │
└─────────────────────────────────────────────────────────┘
```

### Specs

| Variant | Dimensions | Usage |
|---|---|---|
| Lower Third | 1920×200 | Video overlay |
| Fullscreen | 1920×1080 | Standalone post |
| Vertical | 1080×1920 | TikTok/Reels |

### Colors

- Background: Orange #E56B2F gradient to Navy #0B1F3A
- Text: White #FFFFFF
- Icon: Trendverse icon
- Accent line: Gold #C99A2E

### Rules

Never write "عاجل" on fictional news close to reality. Use:
- "من أرشيف عالم الكورة"
- "خبر خيالي"
- "تسريب مستحيل"
- "داخل الكون الأساسي"
- "الصحفي تسريبات يقول…"

### Prompt

```
Arabic sports breaking news lower third overlay.
Urgent orange (#E56B2F) to navy blue (#0B1F3A) gradient background.
Clean modern broadcast design with gold accent line.
Arabic text area for headline, space for icon on left.
Flat style, no real logos, transparent edges,
16:9 landscape format, ready for video overlay.
```

### Files

```
broadcast/breaking_news/
├── breaking_news_lower_third.png
├── breaking_news_fullscreen.png
├── trendverse_card_vertical.png
└── transfer_rumor_card.png
```

---

## 3. Lower Thirds (Character Introductions)

### Layout

```
┌─────────────────────────────────────────────────────────┐
│                                                         │
│  رجب طيب                                                │
│  رئيس نادي النيل                                        │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Usage

When a character appears for the first time in an episode:

| Character | Name | Role Line |
|---|---|---|
| حمزة | حمزة عبد الكريم | لاعب صاعد — نادي النيل |
| رجب | رجب طيب | رئيس نادي النيل |
| حسام | حسام البدري | مدرب نادي النيل |
| أبو صلاح | أبو صلاح | معلّق لا يتوقع أي شيء صح |

### Colors

- Background: Navy #0B1F3A at 85% opacity
- Name: White #FFFFFF, Cairo ExtraBold
- Role: Gold #C99A2E, Tajawal Regular
- Left accent bar: Gold #C99A2E

### Prompt

```
Arabic sports broadcast lower third for character introduction.
Navy blue (#0B1F3A) background with gold (#C99A2E) left accent bar.
Two lines: character name (white, bold) and role (gold, regular).
Clean modern broadcast design, flat style,
Arabic typography, transparent edges,
16:9 landscape format, ready for video overlay.
```

### Files

```
broadcast/lower_thirds/
├── lower_third_character.png
├── lower_third_club.png
└── lower_third_coach.png
```

---

## 4. Match Cards

### Layout

```
┌─────────────────────────────────────────────────────────┐
│                                                         │
│           الدوري المصري — الجولة 5                     │
│                                                         │
│    [نادي النيل]              [نادي القلعة]              │
│        [crest]                  [crest]                 │
│                                                         │
│         الجمعة 8:00 مساءً                               │
│         ستاد القاهرة الدولي                              │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Prompt

```
Arabic football match card for fictional league.
Navy blue (#0B1F3A) background with gold (#C99A2E) accents.
Two club areas with space for crests, tournament name at top,
date and stadium at bottom.
Clean modern sports design, flat style,
no real club logos, Arabic typography.
```

### Files

```
broadcast/match_cards/
├── match_card_pre_match.png
├── match_card_result.png
├── match_card_halftime.png
└── match_card_lineup.png
```

---

## 5. Transfer Cards

### Layout

```
┌─────────────────────────────────────────────────────────┐
│                                                         │
│              صفقة انتقال                                │
│                                                         │
│    [نادي النيل]  ──→  [مدريد الملكي]                   │
│        [crest]              [crest]                     │
│                                                         │
│              حمزة عبد الكريم                            │
│              جناح أيمن — 22 سنة                         │
│                                                         │
│              قيمة الصفقة: 50 مليون                      │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Prompt

```
Arabic football transfer announcement card.
Navy blue (#0B1F3A) background with gold (#C99A2E) accents.
Two club areas with arrow between them, player name and details below.
Clean modern sports design, flat style,
no real club logos, Arabic typography.
```

### Files

```
broadcast/match_cards/
├── player_transfer_card.png
├── player_transfer_card_vertical.png
└── loan_announcement_card.png
```

---

## 6. Subtitle Styles

### Specs

| Element | Value |
|---|---|
| Font | Cairo ExtraBold |
| Primary Color | Ivory #F4F1EA |
| Highlight Color | Gold #C99A2E |
| Urgent Color | Orange #E56B2F |
| Outline Color | Navy #0B1F3A |
| Outline Width | 3px |
| Position | Bottom center |
| Safe Zone | 15% from bottom |

### ASS Style String

```
Style: Default,Cairo ExtraBold,26,&H00F4F1EA,&H000000FF,&H000B1F3A,&H00000000,-1,0,0,0,100,100,0,0,3,2,0,2,10,10,40,1
```

### Files

```
broadcast/subtitles/
├── subtitle_style_default.ass
├── subtitle_style_highlight.ass
└── subtitle_style_urgent.ass
```

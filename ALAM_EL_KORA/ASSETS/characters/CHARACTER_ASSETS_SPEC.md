# عالم الكورة — Character Asset Specs & Prompts

> أصول الشخصيات — Character Assets

---

## Overview

Each character needs a complete visual reference sheet for consistent
generation across all content. These are the minimum assets per character.

---

## Minimum Asset Package

```
characters/{id}/
├── master_portrait.png          # Head/shoulders, neutral expression
├── full_body_front.png          # Full body, front view
├── full_body_3_4_left.png       # 3/4 view, facing left
├── full_body_3_4_right.png      # 3/4 view, facing right
├── expression_sheet.png         # All 6 expressions in one image
├── outfit_match.png             # In club match kit
├── outfit_casual.png            # Casual clothes
└── character_reference_sheet.png # All views combined
```

---

## 1. حمزة عبد الكريم (Hamza Abdel Karim)

### Visual Direction

| Field | Value |
|---|---|
| Age | 22 |
| Build | Lean athletic |
| Face | Oval, medium olive/bronze skin |
| Hair | Short black, textured fade |
| Beard | Short, trimmed |
| Eyes | Dark brown, determined |
| Mark | Small scar above right eyebrow |
| Kit | Deep red with antique gold Nile-wave pattern |
| Accessory | Thin black wristband on left wrist |
| Style | Modern, dynamic |

### Master Prompt

```
Production character portrait of a young Egyptian football player.
22 years old, lean athletic body, medium olive skin, oval face,
short textured black fade haircut, short trimmed beard,
dark brown eyes, small scar above the right eyebrow,
thin black wristband on left wrist.
Confident determined expression.
Wearing deep red fictional football kit with subtle antique-gold
Nile-wave pattern, no logos, no readable text.
Premium stylized 2D Arabic sports motion-comic illustration,
clean bold line art, neutral studio background,
high quality, consistent character design.
```

### Expression Prompts

| Expression | Prompt Addition |
|---|---|
| Neutral | "Neutral expression, relaxed face, looking forward" |
| Confident | "Confident expression, slight smile, determined eyes" |
| Shocked | "Shocked expression, eyes wide, mouth open" |
| Angry | "Angry expression, furrowed brows, gritted teeth" |
| Laughing | "Laughing expression, wide grin, eyes closed" |
| Nervous | "Nervous expression, looking down, sweating" |

### Full Body Prompt

```
Full body front view of young Egyptian football player.
22 years old, lean athletic build, medium olive skin,
short textured black fade haircut, short trimmed beard,
dark brown eyes, small scar above right eyebrow,
thin black wristband on left wrist.
Wearing deep red fictional football kit with antique-gold
Nile-wave pattern, red shorts, red socks.
Premium stylized 2D motion-comic illustration,
clean line art, neutral studio background.
```

### Files

```
characters/hamza/
├── master_portrait.png
├── full_body_front.png
├── full_body_3_4_left.png
├── full_body_3_4_right.png
├── expression_sheet.png
├── outfit_match.png
├── outfit_casual.png
└── character_reference_sheet.png
```

---

## 2. رجب طيب (Ragab Tayeb)

### Visual Direction

| Field | Value |
|---|---|
| Age | 55 |
| Build | Medium, slightly heavy |
| Hair | Black with visible gray |
| Eyes | Dark, calculating |
| Skin | Brown, Egyptian |
| Outfit | Navy suit, gold pocket watch, large watch |
| Style | Dramatic, authoritative |

### Master Prompt

```
Production character portrait of an Egyptian football club president.
55 years old, medium build slightly heavy, brown skin,
black hair with visible gray, dark calculating eyes.
Authoritative confident expression.
Wearing navy suit with gold pocket watch and large watch.
Premium stylized 2D Arabic sports motion-comic illustration,
clean bold line art, neutral studio background,
high quality, consistent character design.
```

### Expression Prompts

| Expression | Prompt Addition |
|---|---|
| Confident | "Confident expression, arms crossed, slight smirk" |
| Angry | "Angry expression, red face, pointing finger" |
| Shocked | "Shocked expression, eyes wide, glasses sliding" |
| Sarcastic | "Sarcastic expression, half-smile, raised eyebrow" |
| Nervous | "Nervous expression, adjusting tie, sweating" |
| Triumphant | "Triumphant expression, wide grin, arms raised" |

### Visual Behavior

- Pointing finger
- Confident smile
- Hand on desk
- Arms crossed

### Files

```
characters/ragheb_tayeb/
├── master_portrait.png
├── full_body_front.png
├── full_body_3_4_left.png
├── full_body_3_4_right.png
├── expression_sheet.png
├── outfit_suit.png
├── outfit_casual.png
└── character_reference_sheet.png
```

---

## 3. حسام البدري (Hossam El Badry)

### Visual Direction

| Field | Value |
|---|---|
| Age | 50 |
| Build | Medium athletic |
| Hair | Short, salt and pepper |
| Eyes | Tired, determined |
| Skin | Brown, Egyptian |
| Outfit | Dark navy tracksuit, tactical board or tablet |
| Style | Caricature, exaggerated |

### Master Prompt

```
Production character portrait of an Egyptian football coach.
50 years old, medium athletic build, brown skin,
short salt and pepper hair, tired determined eyes.
Serious focused expression.
Wearing dark navy tracksuit, holding tactical board or tablet.
Premium stylized 2D Arabic sports motion-comic illustration,
clean bold line art, neutral studio background,
high quality, consistent character design.
```

### Expression Prompts

| Expression | Prompt Addition |
|---|---|
| Serious | "Serious expression, focused, hand on chin" |
| Confused | "Confused expression, scratching head, tilted head" |
| Angry | "Angry expression, red face, pointing, shouting" |
| Resigned | "Resigned expression, sighing, shoulders slumped" |
| Thinking | "Thinking expression, hand on chin, looking up" |
| Cautious Happy | "Cautious happy expression, slight smile, nodding" |

### Visual Behavior

- Explaining a plan
- Hand on head
- Pointing at tactical board
- Arms crossed, thinking

### Files

```
characters/hossam/
├── master_portrait.png
├── full_body_front.png
├── full_body_3_4_left.png
├── full_body_3_4_right.png
├── expression_sheet.png
├── outfit_tracksuit.png
├── outfit_formal.png
└── character_reference_sheet.png
```

---

## 4. أبو صلاح (Abu Salah)

### Visual Direction

| Field | Value |
|---|---|
| Age | 45 |
| Build | Medium, slightly heavy |
| Hair | Black, messy |
| Eyes | Wide, animated |
| Skin | Brown, Egyptian |
| Outfit | Navy blazer, headset, small microphone |
| Style | Caricature, expressive |

### Master Prompt

```
Production character portrait of an Egyptian football commentator.
45 years old, medium build slightly heavy, brown skin,
black messy hair, wide animated eyes.
Excited animated expression.
Wearing navy blazer with headset and small microphone,
holding statistics paper.
Premium stylized 2D Arabic sports motion-comic illustration,
clean bold line art, neutral studio background,
high quality, consistent character design.
```

### Expression Prompts

| Expression | Prompt Addition |
|---|---|
| Excited | "Excited expression, mouth wide, arms raised" |
| Shocked | "Shocked expression, eyes bulging, hands up" |
| Sarcastic | "Sarcastic expression, half-lidded eyes, smirk" |
| Overconfident | "Overconfident expression, arms crossed, nodding" |
| Laughing | "Laughing expression, doubling over, tears in eyes" |
| Scared | "Scared expression, sweating, looking around" |

### Visual Behavior

- Shouting at screen
- Following match on screen
- Raising eyebrow
- Holding statistics paper

### Files

```
characters/abu_salah/
├── master_portrait.png
├── full_body_front.png
├── full_body_3_4_left.png
├── full_body_3_4_right.png
├── expression_sheet.png
├── outfit_commentator.png
├── outfit_casual.png
└── character_reference_sheet.png
```

---

## Character Reference Sheet Layout

```
┌─────────────────────────────────────────────────────────┐
│ Character Reference Sheet — حمزة عبد الكريم              │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  [Master Portrait]    [Full Body Front]                 │
│                                                         │
│  [3/4 Left]           [3/4 Right]                       │
│                                                         │
├─────────────────────────────────────────────────────────┤
│ Expressions:                                            │
│ [Neutral] [Confident] [Shocked] [Angry] [Laughing]     │
│ [Nervous]                                               │
├─────────────────────────────────────────────────────────┤
│ Outfits:                                                │
│ [Match Kit]           [Casual]                          │
└─────────────────────────────────────────────────────────┘
```

---

## Consistency Rules

1. **Same face structure** across all expressions
2. **Same body proportions** across all poses
3. **Same hair style** across all views
4. **Same skin tone** across all images
5. **Same outfit details** across all poses
6. **Reference sheet** must show all views together

---

## Generation Workflow

1. **Generate master portrait** — Best quality, neutral expression
2. **Generate expressions** — Use same seed/model for consistency
3. **Generate full body** — Use portrait as IP-adapter reference
4. **Generate poses** — Use full body as reference
5. **Generate outfits** — Use body as reference
6. **Create reference sheet** — Combine all in one image
7. **Test** — Check consistency across all images
8. **Document** — Update character YAML with file paths

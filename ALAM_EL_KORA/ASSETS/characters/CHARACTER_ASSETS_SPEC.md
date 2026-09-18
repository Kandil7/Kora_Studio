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
├── expression_neutral.png       # Neutral face
├── expression_angry.png         # Angry face
├── expression_shocked.png       # Shocked face
├── expression_laughing.png      # Laughing face
├── expression_nervous.png       # Nervous face
├── expression_smug.png          # Smug/confident face
├── outfit_match.png             # In club match kit
├── outfit_casual.png            # Casual clothes
├── pose_pointing.png            # Pointing gesture
├── pose_sitting.png             # Sitting pose
├── pose_celebrating.png         # Celebrating pose
└── character_reference_sheet.png # All views combined
```

---

## 1. حمزة عبد الكريم (Hamza Abdel Karim)

### Visual Direction

| Field | Value |
|---|---|
| Age | 22 |
| Build | Lean athletic |
| Hair | Short black, slightly messy |
| Eyes | Dark brown, determined |
| Skin | Light brown, Egyptian |
| Kit | Red with gold trim, #10 |
| Style | Modern, casual |

### Master Prompt

```
Character portrait of a 22-year-old Egyptian football player.
Short black messy hair, dark brown determined eyes,
lean athletic build, light brown skin.
Confident expression, slight smile.
Wearing red football jersey with gold trim, number 10.
Anime-influenced style, dynamic, detailed,
consistent character design for motion comics,
clean background, high quality.
```

### Expression Prompts

| Expression | Prompt Addition |
|---|---|
| Neutral | "Neutral confident expression, slight determined look" |
| Angry | "Angry expression, furrowed brows, gritted teeth" |
| Shocked | "Shocked expression, eyes wide, hands on head" |
| Laughing | "Laughing expression, wide grin, eyes closed" |
| Nervous | "Nervous expression, looking down, sweating" |
| Smug | "Smug confident expression, arms crossed, slight smirk" |

### Files

```
characters/hamza/
├── master_portrait.png
├── full_body_front.png
├── full_body_3_4_left.png
├── full_body_3_4_right.png
├── expression_neutral.png
├── expression_angry.png
├── expression_shocked.png
├── expression_laughing.png
├── expression_nervous.png
├── expression_smug.png
├── outfit_match.png
├── outfit_casual.png
├── pose_pointing.png
├── pose_sitting.png
├── pose_celebrating.png
└── character_reference_sheet.png
```

---

## 2. رجب طيب (Ragab Tayeb)

### Visual Direction

| Field | Value |
|---|---|
| Age | 60 |
| Build | Heavy, imposing |
| Hair | Black, combed over, slightly shiny |
| Eyes | Dark, calculating |
| Skin | Brown, Egyptian |
| Outfit | Expensive suit, gold watch, sunglasses |
| Style | Dramatic, authoritative |

### Master Prompt

```
Character portrait of a 60-year-old Egyptian football club president.
Black hair combed over, slightly shiny, dark calculating eyes,
heavy imposing build, brown skin.
Authoritative expression, confident smirk.
Wearing expensive dark suit with gold watch and sunglasses.
Anime-influenced style, dramatic, detailed,
consistent character design for motion comics,
clean background, high quality.
```

### Expression Prompts

| Expression | Prompt Addition |
|---|---|
| Neutral | "Commanding expression, arms crossed, stern look" |
| Angry | "Red face, pointing, shouting, veins visible" |
| Shocked | "Eyes wide, mouth open, glasses sliding down" |
| Laughing | "Wide grin, cigar in mouth, slapping knee" |
| Nervous | "Adjusting tie, looking around, sweating" |
| Smug | "Hands together, sly smile, leaning back" |

### Files

```
characters/ragheb_tayeb/
├── master_portrait.png
├── full_body_front.png
├── full_body_3_4_left.png
├── full_body_3_4_right.png
├── expression_neutral.png
├── expression_angry.png
├── expression_shocked.png
├── expression_laughing.png
├── expression_nervous.png
├── expression_smug.png
├── outfit_suit.png
├── outfit_casual.png
├── pose_pointing.png
├── pose_sitting.png
├── pose_celebrating.png
└── character_reference_sheet.png
```

---

## 3. حسام البدري (Hossam El Badry)

### Visual Direction

| Field | Value |
|---|---|
| Age | 55 |
| Build | Average, slightly overweight |
| Hair | Graying, receding hairline |
| Eyes | Tired, bags under eyes |
| Skin | Brown, Egyptian |
| Outfit | Tracksuit, always sweating |
| Style | Caricature, exaggerated |

### Master Prompt

```
Character portrait of a 55-year-old Egyptian football coach.
Gray hair with receding hairline, tired eyes with bags,
average build slightly overweight, brown skin.
Tired but determined expression.
Wearing dark tracksuit, always sweating.
Anime-influenced caricature style, exaggerated features,
consistent character design for motion comics,
clean background, high quality.
```

### Expression Prompts

| Expression | Prompt Addition |
|---|---|
| Neutral | "Tired determined expression, hand on chin" |
| Angry | "Mouth wide, veins visible, red face, pointing" |
| Shocked | "Eyes wide, clipboard dropping" |
| Laughing | "Awkward smile, rubbing back of neck" |
| Nervous | "Droopy eyes, yawning, slumped shoulders" |
| Smug | "Arms crossed, slight nod, satisfied look" |

### Files

```
characters/hossam/
├── master_portrait.png
├── full_body_front.png
├── full_body_3_4_left.png
├── full_body_3_4_right.png
├── expression_neutral.png
├── expression_angry.png
├── expression_shocked.png
├── expression_laughing.png
├── expression_nervous.png
├── expression_smug.png
├── outfit_tracksuit.png
├── outfit_formal.png
├── pose_pointing.png
├── pose_sitting.png
├── pose_celebrating.png
└── character_reference_sheet.png
```

---

## 4. أبو صلاح (Abu Salah)

### Visual Direction

| Field | Value |
|---|---|
| Age | 40 |
| Build | Average |
| Hair | Black, messy |
| Eyes | Wide, always surprised |
| Skin | Brown, Egyptian |
| Outfit | Headset, polo shirt, notes |
| Style | Caricature, expressive |

### Master Prompt

```
Character portrait of a 40-year-old Egyptian football commentator.
Black messy hair, wide surprised eyes, average build, brown skin.
Animated expressive face, always looks excited.
Wearing polo shirt with headset and holding notes.
Anime-influenced caricature style, exaggerated expressions,
consistent character design for motion comics,
clean background, high quality.
```

### Expression Prompts

| Expression | Prompt Addition |
|---|---|
| Neutral | "Focused expression, adjusting headset" |
| Angry | "Veins popping, red face, pointing finger" |
| Shocked | "Mouth wide open, eyes bulging, hands up" |
| Laughing | "Doubling over, slapping knee, tears in eyes" |
| Nervous | "Scratching head, looking confused" |
| Smug | "Half-lidded eyes, smirk, arms crossed" |

### Files

```
characters/abu_salah/
├── master_portrait.png
├── full_body_front.png
├── full_body_3_4_left.png
├── full_body_3_4_right.png
├── expression_neutral.png
├── expression_angry.png
├── expression_shocked.png
├── expression_laughing.png
├── expression_nervous.png
├── expression_smug.png
├── outfit_commentator.png
├── outfit_casual.png
├── pose_pointing.png
├── pose_sitting.png
├── pose_excited.png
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
│ [Neutral] [Angry] [Shocked] [Laughing] [Nervous] [Smug]│
├─────────────────────────────────────────────────────────┤
│ Outfits:                                                │
│ [Match Kit]           [Casual]                          │
├─────────────────────────────────────────────────────────┤
│ Poses:                                                  │
│ [Pointing] [Sitting] [Celebrating]                      │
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

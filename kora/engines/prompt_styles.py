"""Style constants for ALAM EL KORA prompt engine.

Single source of truth for art direction, universe modifiers,
expression library, composition presets, and lighting rules.
"""

from __future__ import annotations

from enum import StrEnum


# ── Global Style Lock ────────────────────────────────────────────────────────
# Appended to EVERY image generation prompt. Never varies.
GLOBAL_STYLE_LOCK = (
    "premium stylized 2D Arabic football motion-comic illustration, "
    "clean bold line art, cinematic sports lighting, high detail, "
    "vibrant colors, professional illustration quality"
)

# FLUX-specific style (shorter, natural language)
FLUX_STYLE_LOCK = (
    "digital illustration in a stylized 2D anime-influenced Arabic football "
    "motion-comic art style, clean bold line art, cinematic sports lighting, "
    "vibrant saturated colors, professional quality"
)

# Wan-specific style (action-oriented for video)
WAN_STYLE_LOCK = (
    "stylized 2D Arabic football motion-comic, smooth animation, "
    "consistent character design, cinematic lighting"
)


# ── Negative Prompts ─────────────────────────────────────────────────────────
# Only used for Wan workflows. FLUX does NOT use negative prompts.
NEGATIVE_PROMPT_WAN = (
    "real person, celebrity, real football logo, watermark, "
    "distorted face, extra fingers, blurry, photorealistic, "
    "3D render, anime, text overlay, scene changes"
)

NEGATIVE_PROMPT_I2V = (
    "low quality, blurry, distorted, scene changes, new people, "
    "camera cuts, text, exaggerated movement, morphing, flickering"
)

NEGATIVE_PROMPT_LIPSYNC = (
    "low quality, blurry, distorted, exaggerated movement, "
    "scene changes, multiple people, text, morphing"
)


# ── Universe Modifiers ───────────────────────────────────────────────────────
# Per-universe style overrides that replace or augment GLOBAL_STYLE_LOCK.
UNIVERSE_MODIFIERS: dict[str, str] = {
    "prime": (
        "dramatic cinematic lighting, detailed background, realistic proportions, rich color depth"
    ),
    "trendverse": (
        "social media aesthetic, bright neon accents, "
        "energetic modern feel, dynamic angles, trendy visual language"
    ),
    "what_if": (
        "alternate reality atmosphere, slightly desaturated palette, "
        "speculative mood, what-if watermark overlay"
    ),
    "chaos": (
        "exaggerated expressions, comedic proportions, "
        "bright saturated colors, slapstick energy, over-the-top reactions"
    ),
    "legends": (
        "epic mythic atmosphere, golden hour lighting, "
        "larger than life heroic framing, dramatic shadows"
    ),
    "mockumentary": (
        "documentary style, handheld camera feel, "
        "natural lighting, behind-the-scenes aesthetic, interview framing"
    ),
}


# ── Composition Presets ──────────────────────────────────────────────────────
COMPOSITION_PRESETS: dict[str, str] = {
    "close_up": "close-up portrait shot, head and shoulders, detailed facial features, shallow depth of field",
    "close": "close-up portrait shot, head and shoulders, detailed facial features, shallow depth of field",
    "medium_shot": "medium shot, waist up, character positioned in environment, balanced composition",
    "medium": "medium shot, waist up, character positioned in environment, balanced composition",
    "full_body": "full body shot, character standing, complete outfit visible, strong silhouette",
    "action_shot": "dynamic action pose, motion blur on limbs, dramatic low angle, energy and movement",
    "wide_shot": "wide establishing shot, character small in frame, environment dominant, cinematic scope",
    "wide": "wide establishing shot, character small in frame, environment dominant, cinematic scope",
    "over_shoulder": "over-the-shoulder shot, character facing away, depth of field, dramatic framing",
    "dutch_angle": "dutch angle shot, tilted camera, dramatic tension, disorienting perspective",
    "bird_eye": "bird's eye view, looking down, character small, environment sprawling",
}


# ── Lighting Presets ─────────────────────────────────────────────────────────
LIGHTING_PRESETS: dict[str, str] = {
    "stadium": "stadium floodlights from above, dramatic hard shadows, green pitch glow, lens flare",
    "office": "warm indoor desk lighting, soft shadows, intimate atmosphere",
    "street": "golden hour sunset, urban backdrop, warm amber tones, long shadows",
    "studio": "professional studio three-point lighting, clean backdrop, even illumination",
    "night": "nighttime atmosphere, moonlight, cool blue tones, dramatic shadows",
    "locker_room": "fluorescent overhead lighting, harsh shadows, gritty atmosphere",
    "press_conference": "bright camera flashes, harsh frontal lighting, media microphones",
    "training_ground": "overcast daylight, diffused lighting, green pitch, natural tones",
    "dressing_room": "dim warm lighting, dramatic, tension in shadows",
    "living_room": "cozy home lighting, warm tones, television glow",
    "broadcast": "professional broadcast studio lighting, warm desk lamp glow, monitor light reflecting on face, intimate booth atmosphere",
    "dim_tunnel": "dim tunnel lighting, harsh overhead fluorescents, deep shadows, dramatic contrast, eerie atmosphere",
    "warm_interior": "warm interior lighting, soft golden tones, luxurious atmosphere, ambient indirect light",
    "floodlight": "bright stadium floodlights, dramatic hard shadows, green pitch glow, night match atmosphere",
    "natural": "natural daylight, soft diffused lighting, overcast sky, even illumination",
}


# ── Time of Day Modifiers ────────────────────────────────────────────────────
TIME_MODIFIERS: dict[str, str] = {
    "morning": "bright morning light, fresh atmosphere, cool tones",
    "afternoon": "warm afternoon sun, golden light, comfortable atmosphere",
    "evening": "golden hour sunset, warm amber tones, dramatic long shadows",
    "night": "nighttime atmosphere, stadium floodlights or moonlight, cool blue tones",
}


# ── Expression Library ───────────────────────────────────────────────────────
# Maps expression names to FLUX-optimized natural language descriptions.
# These are appended AFTER the identity prefix.
EXPRESSION_MODIFIERS: dict[str, str] = {
    "neutral": "calm neutral expression, relaxed posture, looking directly at viewer",
    "determined": "eyes narrowed with focus, jaw set, confident determined stance, slight frown of concentration",
    "angry": "furrowed brows, gritted teeth, clenched fists, visible tension in shoulders and neck",
    "happy": "wide genuine smile, eyes bright with joy, relaxed open posture, warmth radiating from expression",
    "sad": "downcast eyes, shoulders dropped, melancholy expression, weight of disappointment visible",
    "shocked": "eyes wide open, mouth agape, hands raised in surprise, body recoiling slightly",
    "nervous": "forced smile, eyes darting sideways, slight sweat on forehead, fidgeting hands",
    "commanding": "arms crossed over chest, stern authoritative gaze, upright powerful posture",
    "scheming": "hands steepled under chin, sly smile, calculating narrowed eyes, leaning forward",
    "laughing": "head tilted back, mouth wide open in laughter, eyes squeezed shut with mirth",
    "crying": "tears streaming down cheeks, red-rimmed eyes, trembling lip, anguish",
    "confused": "head tilted, one eyebrow raised, hand scratching head, perplexed expression",
    "excited": "eyes wide with excitement, mouth open in cheer, arms raised, body bouncing with energy",
    "disappointed": "slumped shoulders, eyes looking down, sighing expression, defeated posture",
    "proud": "chest puffed out, chin raised, satisfied smile, arms akimbo or hands on hips",
    "scared": "eyes wide with fear, mouth slightly open, body pulling back, defensive posture",
    "bored": "half-lidded eyes, chin resting on hand, yawning, disinterested expression",
    "focused": "intense staring, narrowed eyes, slight forward lean, concentration lines on forehead",
    "sarcastic": "one eyebrow raised, corner of mouth turned up, knowing look, deadpan delivery",
    "worried": "brows furrowed with concern, biting lip, hands clasped, anxious posture",
    "smug": "self-satisfied smirk, chin raised slightly, confident relaxed posture, knowing glint in eyes",
    "skeptical": "one eyebrow raised, lips pressed together, arms crossed, doubtful expression",
    "shouting": "mouth wide open, veins visible on neck, intense expression, animated gesture",
    "ecstatic": "eyes wide with pure joy, mouth open in triumphant cheer, arms raised high, radiant energy",
    "tired": "heavy eyelids, slight slouch, rubbing eyes, exhausted posture",
    "thinking": "hand on chin, eyes looking up thoughtfully, slight frown of concentration, contemplative",
}


# ── Outfit Descriptions ──────────────────────────────────────────────────────
# Per-character outfit descriptions keyed by character_id + outfit name.
# These are loaded from character YAMLs at runtime; this is the fallback.
DEFAULT_OUTFITS: dict[str, dict[str, str]] = {
    "nile_fc": {
        "home": "red Nile FC jersey with gold trim, white shorts, red socks, gold number on chest",
        "away": "white Nile FC jersey with red trim, white shorts, white socks",
        "training": "red Nile FC training top, black shorts, red training shoes",
        "formal": "tailored navy suit, white shirt, gold tie, polished shoes",
    },
    "fortress_fc": {
        "home": "white Fortress FC jersey with black trim, black shorts, white socks, gold number on chest",
        "away": "black Fortress FC jersey with white trim, black shorts, black socks",
        "training": "white Fortress FC training top, black shorts, white training shoes",
        "formal": "tailored black suit, white shirt, silver tie, polished shoes",
    },
    "sky_hilal_fc": {
        "home": "blue Sky Hilal jersey with gold trim, blue shorts, blue socks",
        "away": "white Sky Hilal jersey with blue trim, white shorts, white socks",
    },
    "media": {
        "commentator": "polo shirt with عالم الكورة logo, headset around neck, press badge",
        "journalist": "professional blazer, notebook in hand, press credentials visible",
        "presenter": "smart casual outfit, microphone in hand, studio backdrop",
    },
    "casual": {
        "streetwear": "modern streetwear outfit, sneakers, casual confident look",
        "suit": "tailored suit, dress shirt, polished shoes, professional look",
        "tracksuit": "athletic tracksuit, running shoes, sporty casual look",
    },
}


# ── Motion Descriptions (for Wan I2V) ────────────────────────────────────────
MOTION_PRESETS: dict[str, str] = {
    "idle": "character standing still, subtle breathing motion, occasional blink, very slight weight shift",
    "blink": "character blinking naturally, subtle head movement, calm idle",
    "head_turn": "character slowly turning head to look at camera, smooth motion, natural movement",
    "nod": "character nodding in agreement, subtle点头 motion, affirmative gesture",
    "shake_head": "character shaking head in disagreement, slow side to side motion",
    "arm_cross": "character crossing arms slowly, shifting weight, confident posture",
    "point": "character pointing forward with one hand, assertive gesture, focused expression",
    "celebrate": "character pumping fist in celebration, slight jump, energy and excitement",
    "walk": "character walking forward, natural stride, arms swinging slightly",
    "lean_forward": "character leaning forward with interest, engaged posture, focused",
    "shrug": "character shrugging shoulders, hands raised palms up, uncertain gesture",
    "clap": "character clapping hands, applause gesture, appreciative expression",
    "wave": "character waving hand, friendly greeting gesture, slight smile",
    "deep_breath": "character taking a deep breath, chest rising and falling, preparing for action",
    "jaw_drop": "character's jaw dropping in surprise, eyes widening, subtle head tilt back",
}


# ── Background / Environment Descriptions ────────────────────────────────────
ENVIRONMENT_PRESETS: dict[str, str] = {
    "stadium_exterior": "outside a grand football stadium, crowd entering, banners and flags, electric atmosphere",
    "stadium_interior": "inside a packed football stadium, green pitch visible, floodlights blazing, crowd in stands",
    "stadium": "inside a packed football stadium, green pitch visible, floodlights blazing, crowd in stands",
    "pitch_center": "standing on the center circle of a green football pitch, stadium seats rising in background",
    "pitch": "on the green football pitch, stadium crowd visible in stands, floodlights above, match atmosphere",
    "locker_room": "inside a football locker room, jerseys hanging, tactical board on wall, tension in the air",
    "training_ground": "outdoor football training ground, green pitch, cones and goals, morning light",
    "press_conference": "press conference room, microphones on table, عالم الكورة backdrop, camera flashes",
    "commentary_box": "commentary booth high above the pitch, monitors showing match, headsets and notes",
    "commentary_booth": "commentary booth high above the pitch, multiple monitors showing match footage, headsets, notes on desk, broadcast equipment, glass window overlooking the stadium",
    "office": "president's office, mahogany desk, trophies in cabinet, Nile FC crest on wall",
    "presidents_box": "luxurious VIP president's box overlooking the pitch, leather seats, glass window, premium view of the match, exclusive atmosphere",
    "coaches_bench": "team bench area beside the pitch, coaching zone, tactical board, substitute players, stadium in background",
    "stadium_tunnel": "dark stadium tunnel leading to the pitch, concrete walls, dramatic light at the end, players' tunnel atmosphere",
    "cafe": "cozy Cairo cafe, coffee cups on table, warm ambient lighting, casual meeting spot",
    "street_cairo": "busy Cairo street, vibrant market atmosphere, warm sunset light, urban energy",
    "studio": "television studio, professional lighting, عالم الكورة branding, modern set design",
    "bedroom": "simple bedroom, football posters on wall, personal space, intimate setting",
    "airport": "modern airport terminal, departure board, suitcase in hand, journey beginning",
    "locker_room_celebration": "locker room after victory, champagne spray, players jumping, pure joy",
}


# ── Club Color Mapping ───────────────────────────────────────────────────────
CLUB_COLORS: dict[str, dict[str, str]] = {
    "nile_fc": {"primary": "#D32F2F", "secondary": "#FFD700", "tertiary": "#FFFFFF"},
    "fortress_fc": {"primary": "#000000", "secondary": "#FFFFFF", "tertiary": "#FFD700"},
    "sky_hilal_fc": {"primary": "#1A237E", "secondary": "#FFD700", "tertiary": "#FFFFFF"},
    "madrid_royal_fc": {"primary": "#FFFFFF", "secondary": "#FFD700", "tertiary": "#000000"},
    "golden_ittihad_fc": {"primary": "#FFD700", "secondary": "#000000", "tertiary": "#FFFFFF"},
    "gulf_hawks_fc": {"primary": "#00695C", "secondary": "#FFFFFF", "tertiary": "#FFD700"},
}


# ── Role-Based Visual Presets ────────────────────────────────────────────────
ROLE_VISUAL_DEFAULTS: dict[str, dict[str, str]] = {
    "hero": {
        "framing": "heroic angle, slightly low camera, character larger than life",
        "lighting": "dramatic rim lighting, heroic glow, strong contrast",
    },
    "rival": {
        "framing": "confrontational angle, eye level, intense",
        "lighting": "harsh lighting, dramatic shadows, tension",
    },
    "president": {
        "framing": "authoritative angle, slightly low camera, commanding presence",
        "lighting": "office lighting, power dynamics, shadows on face",
    },
    "coach": {
        "framing": "sideline angle, animated, energetic",
        "lighting": "stadium or training ground, natural or floodlight",
    },
    "commentator": {
        "framing": "commentary box angle, headset visible, monitors in background",
        "lighting": "studio lighting, professional broadcast feel",
    },
    "media": {
        "framing": "interview angle, microphone visible, professional",
        "lighting": "studio or field reporting, broadcast quality",
    },
    "influencer": {
        "framing": "social media angle, phone or camera facing viewer",
        "lighting": "ring light or colorful LED, trendy aesthetic",
    },
    "mascot": {
        "framing": "center frame, character fills frame, expressive",
        "lighting": "bright, colorful, energetic, cartoon-appropriate",
    },
    "agent": {
        "framing": "scheming angle, close-up on face, mysterious",
        "lighting": "shadowy, dramatic, noir-influenced",
    },
    "trickster": {
        "framing": "dynamic angle, caught in action, comedic",
        "lighting": "bright, exaggerated, comedic",
    },
    "supporting": {
        "framing": "medium shot, approachable, warm",
        "lighting": "natural, warm, inviting",
    },
}

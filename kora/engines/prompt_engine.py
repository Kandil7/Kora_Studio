"""Prompt engine for ALAM EL KORA - model-aware prompt generation.

Supported visual generation models:
- Qwen-Image 2.1 int8 (default) - stylized 2D motion comic, Arabic-aware
- Animagine XL 4.0 - stylized 2D (checkpoint not installed on this machine)
- FLUX.1 dev FP8 - retired on this stack (ComfyUI 0.39 + torch 2.11 crash)

Prompt strategy varies by model:
- Qwen-Image 2.1: English visual prompts, cfg 1.0, res_multistep/simple
- Animagine XL 4.0: SDXL-style, negative prompts, cfg 5
- FLUX: natural language, no negatives, cfg 1.0

Arabic input is accepted everywhere. Scene descriptions, expressions, and
short Arabic discussion notes are converted to English visual prompts by
:mod:`kora.engines.prompt_translate` before they reach the sampler, since
the generators on this stack follow English far better than Arabic.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

import yaml

from kora.engines.model_profiles import ModelProfile, get_model
from kora.engines.prompt_translate import (
    ArabicPromptTranslator,
    TranslationResult,
    contains_arabic,
    fold_arabic,
)
from kora.engines.prompt_styles import (
    CLUB_COLORS,
    COMPOSITION_PRESETS,
    ENVIRONMENT_PRESETS,
    EXPRESSION_MODIFIERS,
    LIGHTING_PRESETS,
    MOTION_PRESETS,
    NEGATIVE_PROMPT_I2V,
    NEGATIVE_PROMPT_LIPSYNC,
    NEGATIVE_PROMPT_WAN,
    ROLE_VISUAL_DEFAULTS,
    TIME_MODIFIERS,
    UNIVERSE_MODIFIERS,
    WAN_STYLE_LOCK,
)

WORLD_BIBLE_DIR = Path(__file__).parent.parent.parent / "ALAM_EL_KORA"

# Arabic build adjectives mapped to one-word English descriptors. Matched
# on folded text so spelling variants (alef forms, ta marbuta) still hit.
BUILD_GLOSSARY: dict[str, str] = {
    "نحيف": "lean",
    "نحيفة": "lean",
    "رياضى": "athletic",
    "رياضي": "athletic",
    "قوى": "muscular",
    "قوي": "muscular",
    "متوسط": "average",
    "سمين": "heavy-set",
    "بدين": "heavy-set",
    "ضخم": "large",
    "طويل": "tall",
    "قصير": "short",
    "بنا": "muscular",
    "بدينة": "heavy-set",
}


class CharacterVisual:
    """Parsed visual data from a character YAML file."""

    def __init__(self, data: dict[str, Any]) -> None:
        self.id: str = data.get("id", "")
        self.name_en: str = data.get("name_en", "")
        self.name_ar: str = data.get("name_ar", "")
        self.role: str = data.get("role", "")
        self.universe: list[str] = data.get("universe", [])
        self.appearance: dict[str, Any] = data.get("appearance", {})
        self.visual_direction: dict[str, Any] = data.get("visual_direction", {})
        self.club: dict[str, Any] = data.get("club", {})

    @property
    def art_style(self) -> str:
        return self.visual_direction.get("art_style", "anime-influenced, dynamic poses")

    @property
    def color_palette(self) -> list[str]:
        return self.visual_direction.get("color_palette", ["#D32F2F", "#FFD700", "#FFFFFF"])

    @property
    def character_model(self) -> dict[str, str]:
        return self.visual_direction.get("character_model", {})

    @property
    def expression_sheet(self) -> dict[str, str]:
        return self.visual_direction.get("expression_sheet", {})

    @property
    def animation_rules(self) -> dict[str, str]:
        return self.visual_direction.get("animation_rules", {})

    @property
    def club_id(self) -> str:
        if isinstance(self.club, dict):
            return self.club.get("current", "")
        return ""


class PromptEngine:
    """Central prompt generation engine for ALAM EL KORA.

    Loads character YAMLs from ALAM_EL_KORA/CHARACTERS/ and generates
    prompts for the configured model (Qwen-Image 2.1 int8 by default).
    Arabic descriptions and discussion notes are translated to English
    visual prompts automatically.
    """

    def __init__(
        self,
        base_dir: Path | None = None,
        model_id: str | None = None,
        use_llm_translation: bool = True,
    ) -> None:
        self._base_dir = base_dir or WORLD_BIBLE_DIR
        self._model = get_model(model_id)
        self._characters: dict[str, CharacterVisual] = {}
        self._use_llm_translation = use_llm_translation
        self._translator: ArabicPromptTranslator | None = None
        self._load_characters()

    @property
    def model(self) -> ModelProfile:
        return self._model

    @property
    def style_lock(self) -> str:
        return self._model.style_lock

    @property
    def negative_prompt(self) -> str:
        return self._model.negative_prompt

    @property
    def translator(self) -> ArabicPromptTranslator:
        """Lazy translator so offline use never touches the network."""
        if self._translator is None:
            self._translator = ArabicPromptTranslator(
                world_bible_dir=self._base_dir,
                use_llm=self._use_llm_translation,
            )
        return self._translator

    def translate_prompt(self, text: str, context: str = "visual") -> TranslationResult:
        """Translate an Arabic prompt or discussion note to English."""
        return self.translator.translate(text, context=context)

    def _load_characters(self) -> None:
        """Load all character YAML files."""
        chars_dir = self._base_dir / "CHARACTERS"
        if not chars_dir.exists():
            return
        for f in chars_dir.glob("*.yaml"):
            try:
                data = yaml.safe_load(f.read_text(encoding="utf-8"))
                if data and "character" in data:
                    char = CharacterVisual(data["character"])
                    self._characters[char.id] = char
            except Exception:
                continue

    def get_character(self, character_id: str) -> CharacterVisual | None:
        """Get a character by ID."""
        return self._characters.get(character_id)

    def list_characters(self) -> list[str]:
        """List all loaded character IDs."""
        return sorted(self._characters.keys())

    # ------------------------------------------------------------------
    # Character description builder
    # ------------------------------------------------------------------

    def _build_character_desc(self, character_id: str) -> str:
        """Build a SHORT character description for image prompts.

        Focus on visual distinctiveness, not generic adjectives.
        """
        char = self._characters.get(character_id)
        if char is None:
            return character_id

        model = char.character_model
        app = char.appearance

        parts = []

        parts.append(char.name_en)

        build = model.get("build") or app.get("build", "")
        if build:
            parts.append(self._translate_build(build))

        hair = model.get("hair", "")
        if hair:
            parts.append(f"{hair} hair")

        eyes = model.get("eyes", "")
        if eyes:
            eyes_clean = eyes.replace("eyes", "").strip()
            if eyes_clean:
                parts.append(f"{eyes_clean} eyes")
            else:
                parts.append(eyes)

        return ", ".join(parts)

    def _translate_build(self, arabic_build: str) -> str:
        """Translate Arabic build descriptions to English.

        English input passes through unchanged. Arabic input is matched
        word by word against BUILD_GLOSSARY on folded text, then handed to
        the translator as a fallback.
        """
        if not contains_arabic(arabic_build):
            return arabic_build

        folded = fold_arabic(arabic_build)
        for key, english in BUILD_GLOSSARY.items():
            if fold_arabic(key) in folded.split():
                return english

        return self.translator.translate(arabic_build, allow_llm=False).english or arabic_build

    def _to_english(self, text: str, context: str = "visual") -> str:
        """Return English visual text for any input, Arabic or English."""
        if not text or not contains_arabic(text):
            return text
        return self.translator.translate(text, context=context).english

    def _resolve_expression(self, expression: str) -> str:
        """Map an expression key (Arabic or English) to its modifier phrase."""
        if expression in EXPRESSION_MODIFIERS:
            desc = EXPRESSION_MODIFIERS[expression]
            return desc.split(",")[0] if desc else ""

        english_key = self._to_english(expression)
        if english_key in EXPRESSION_MODIFIERS:
            desc = EXPRESSION_MODIFIERS[english_key]
            return desc.split(",")[0] if desc else ""

        return english_key.split(",")[0] if english_key else ""

    def _resolve_motion(self, motion_type: str) -> str:
        """Map a motion key (Arabic or English) to its motion phrase."""
        if motion_type in MOTION_PRESETS:
            desc = MOTION_PRESETS[motion_type]
            return desc.split(",")[0] if desc else motion_type

        english_key = self._to_english(motion_type)
        if english_key in MOTION_PRESETS:
            desc = MOTION_PRESETS[english_key]
            return desc.split(",")[0] if desc else english_key

        return english_key or motion_type

    # ------------------------------------------------------------------
    # Workflow 01: Character keyframe
    # ------------------------------------------------------------------

    def generate_keyframe_prompt(
        self,
        character_id: str,
        expression: str = "neutral",
        outfit: str = "default",
        background: str | None = None,
        composition: str = "full_body",
        lighting: str | None = None,
    ) -> str:
        """Generate prompt for character keyframe.

        Structure: style_lock + character_desc + expression + outfit + background.
        Expression and background accept Arabic or English.
        """
        char = self._characters.get(character_id)
        if char is None:
            return f"{self.style_lock}, {character_id} character portrait"

        char_desc = self._build_character_desc(character_id)
        expr_short = self._resolve_expression(expression)
        outfit_desc = self._resolve_outfit(char, outfit)

        if background is None:
            background = self._get_default_background(char)
        background_en = self._to_english(background)
        env_desc = ENVIRONMENT_PRESETS.get(background_en, background_en)
        env_short = env_desc.split(",")[0] if env_desc else ""

        parts = [
            f"{self.style_lock},",
            char_desc + ",",
        ]

        if expr_short:
            parts.append(expr_short + ",")

        parts.append(f"wearing {outfit_desc},")

        if env_short:
            if env_short.startswith("on ") or env_short.startswith("in "):
                parts.append(f"{env_short},")
            else:
                parts.append(f"in {env_short},")

        parts.append("detailed, clean lines, vibrant colors")

        return " ".join(parts)

    def _get_default_background(self, char: CharacterVisual) -> str:
        """Get default background based on character role."""
        role_backgrounds = {
            "hero": "pitch",
            "rival": "stadium",
            "president": "presidents_box",
            "coach": "coaches_bench",
            "commentator": "commentary_booth",
            "media": "studio",
            "influencer": "studio",
            "mascot": "stadium",
            "agent": "office",
            "trickster": "stadium",
            "supporting": "stadium",
        }
        return role_backgrounds.get(char.role, "stadium")

    def _get_default_lighting(self, char: CharacterVisual) -> str:
        """Get default lighting based on character role."""
        role_lighting = {
            "hero": "floodlight",
            "rival": "stadium",
            "president": "warm_interior",
            "coach": "floodlight",
            "commentator": "broadcast",
            "media": "studio",
            "influencer": "studio",
            "mascot": "stadium",
            "agent": "warm_interior",
            "trickster": "stadium",
            "supporting": "stadium",
        }
        return role_lighting.get(char.role, "stadium")

    # ------------------------------------------------------------------
    # Workflow 02: Expression sheet
    # ------------------------------------------------------------------

    def generate_expression_prompts(
        self,
        character_id: str,
        expressions: list[str] | None = None,
    ) -> dict[str, str]:
        """Generate prompts for expression sheet.

        Each prompt: style_lock + character_desc + expression + portrait.
        Expression keys accept Arabic or English; keys stay as given.
        """
        if expressions is None:
            char = self._characters.get(character_id)
            if char and char.expression_sheet:
                expressions = list(char.expression_sheet.keys())
            else:
                expressions = ["determined", "angry", "happy", "sad", "shocked", "nervous"]

        prompts = {}
        char_desc = self._build_character_desc(character_id)

        for expr in expressions:
            expr_short = self._resolve_expression(expr) or expr

            prompt = (
                f"{self.style_lock}, "
                f"{char_desc}, "
                f"{expr_short}, "
                f"upper body portrait, neutral background, "
                f"detailed face, clean lines"
            )
            prompts[expr] = prompt

        return prompts

    # ------------------------------------------------------------------
    # Workflow 03: Scene still
    # ------------------------------------------------------------------

    def generate_scene_prompt(
        self,
        scene_description: str,
        characters: list[dict[str, Any]],
        environment: str = "stadium",
        lighting: str = "stadium",
        time_of_day: str = "evening",
        universe: str = "prime",
        composition: str = "medium_shot",
    ) -> str:
        """Generate prompt for scene still.

        Structure: style_lock + scene_description + characters + environment.
        scene_description, environment, and time_of_day accept Arabic.
        """
        scene_en = self._to_english(scene_description)

        char_parts = []
        for char_info in characters:
            char_id = char_info.get("id", "")
            expression = char_info.get("expression", "")
            char = self._characters.get(char_id)
            if char:
                char_name = char.name_en
                expr_short = self._resolve_expression(expression) if expression else ""
                if expr_short:
                    char_parts.append(f"{char_name}, {expr_short}")
                else:
                    char_parts.append(char_name)

        char_desc = " and ".join(char_parts) if char_parts else scene_en

        environment_en = self._to_english(environment)
        env_desc = ENVIRONMENT_PRESETS.get(environment_en, environment_en)
        env_short = env_desc.split(",")[0] if env_desc else environment_en

        time_en = self._to_english(time_of_day)
        time_desc = TIME_MODIFIERS.get(time_en, "")
        time_short = time_desc.split(",")[0] if time_desc else ""

        parts = [
            f"{self.style_lock},",
            f"{scene_en},",
            char_desc + ",",
            f"in {env_short},",
        ]

        if time_short:
            parts.append(f"{time_short},")

        parts.append("detailed, clean lines, vibrant colors")

        return " ".join(parts)

    # ------------------------------------------------------------------
    # Workflow 04: I2V micro motion
    # ------------------------------------------------------------------

    def generate_i2v_motion_prompt(
        self,
        character_id: str,
        motion_type: str = "idle",
        duration_seconds: int = 2,
    ) -> str:
        """Generate motion prompt for Wan I2V workflow.

        Wan needs action-oriented prompts: motion verbs, not static
        descriptions. motion_type accepts Arabic or English.
        """
        char = self._characters.get(character_id)
        char_name = char.name_en if char else character_id

        motion_short = self._resolve_motion(motion_type) or motion_type

        return (
            f"{WAN_STYLE_LOCK}, "
            f"{char_name}, {motion_short}, "
            f"smooth natural movement, consistent character"
        )

    # ------------------------------------------------------------------
    # Workflow 05: Lip-sync
    # ------------------------------------------------------------------

    def generate_lipsync_prompt(self, character_id: str) -> str:
        """Generate prompt for the single-speaker dialogue clip.

        Minimal prompt: audio drives the motion in post-processing.
        """
        char = self._characters.get(character_id)
        char_name = char.name_en if char else character_id

        return (
            f"{WAN_STYLE_LOCK}, "
            f"{char_name} speaking, subtle lip sync, "
            f"stable character, static background"
        )

    # ------------------------------------------------------------------
    # ComfyUI workflow builders
    # ------------------------------------------------------------------

    def build_keyframe_workflow(
        self,
        character_id: str,
        expression: str = "neutral",
        width: int = 832,
        height: int = 480,
        steps: int | None = None,
        guidance: float | None = None,
        seed: int | None = None,
        filename_prefix: str = "",
    ) -> dict[str, Any]:
        """Build ComfyUI API workflow for character keyframe generation.

        Selects the correct graph from the model architecture.
        """
        if steps is None:
            steps = self._model.default_steps
        if guidance is None:
            guidance = self._model.default_cfg
        if seed is None:
            seed = random.randint(0, 2**32)

        if not filename_prefix:
            filename_prefix = f"{character_id}_keyframe"

        prompt = self.generate_keyframe_prompt(character_id, expression=expression)

        return self._build_workflow_for_model(
            prompt, width, height, steps, guidance, seed, filename_prefix
        )

    def build_expression_sheet_workflow(
        self,
        character_id: str,
        expressions: list[str] | None = None,
        width: int = 832,
        height: int = 480,
        steps: int | None = None,
        guidance: float | None = None,
        seed: int | None = None,
    ) -> list[tuple[str, dict[str, Any]]]:
        """Build workflows for expression sheet: one workflow per expression."""
        prompts = self.generate_expression_prompts(character_id, expressions)

        if steps is None:
            steps = self._model.default_steps
        if guidance is None:
            guidance = self._model.default_cfg
        if seed is None:
            seed = random.randint(0, 2**32)

        results = []
        for i, (expr, prompt) in enumerate(prompts.items()):
            workflow = self._build_workflow_for_model(
                prompt,
                width,
                height,
                steps,
                guidance,
                seed + i,
                f"{character_id}_{expr}",
            )
            results.append((expr, workflow))

        return results

    def _build_workflow_for_model(
        self,
        prompt: str,
        width: int,
        height: int,
        steps: int,
        guidance: float,
        seed: int,
        filename_prefix: str,
        negative_prompt: str | None = None,
    ) -> dict[str, Any]:
        """Dispatch to the graph builder for the configured model."""
        if self._model.architecture == "qwen_image21":
            return self._build_qwen_workflow(
                prompt,
                width,
                height,
                steps,
                guidance,
                seed,
                filename_prefix,
                negative_prompt=negative_prompt,
            )
        if self._model.architecture == "sdxl":
            return self._build_sdxl_workflow(
                prompt, width, height, steps, guidance, seed, filename_prefix
            )
        return self._build_flux_workflow(
            prompt, width, height, steps, guidance, seed, filename_prefix
        )

    # -- Qwen-Image 2.1 (production) -----------------------------------

    def build_qwen_keyframe_workflow(
        self,
        character_id: str,
        expression: str = "neutral",
        width: int = 1024,
        height: int = 1024,
        steps: int | None = None,
        guidance: float | None = None,
        seed: int | None = None,
        filename_prefix: str = "",
    ) -> dict[str, Any]:
        """Build a Qwen-Image 2.1 keyframe workflow regardless of default model."""
        if seed is None:
            seed = random.randint(0, 2**32)
        if not filename_prefix:
            filename_prefix = f"{character_id}_keyframe"

        prompt = self.generate_keyframe_prompt(character_id, expression=expression)
        return self._build_qwen_workflow(
            prompt,
            width,
            height,
            steps if steps is not None else self._model.default_steps,
            guidance if guidance is not None else self._model.default_cfg,
            seed,
            filename_prefix,
        )

    def build_qwen_expression_sheet_workflow(
        self,
        character_id: str,
        expressions: list[str] | None = None,
        width: int = 1024,
        height: int = 1024,
        steps: int | None = None,
        guidance: float | None = None,
        seed: int | None = None,
    ) -> list[tuple[str, dict[str, Any]]]:
        """Build Qwen-Image 2.1 expression sheet workflows, one per expression."""
        prompts = self.generate_expression_prompts(character_id, expressions)

        if seed is None:
            seed = random.randint(0, 2**32)

        results = []
        for i, (expr, prompt) in enumerate(prompts.items()):
            workflow = self._build_qwen_workflow(
                prompt,
                width,
                height,
                steps if steps is not None else self._model.default_steps,
                guidance if guidance is not None else self._model.default_cfg,
                seed + i,
                f"{character_id}_{expr}",
            )
            results.append((expr, workflow))

        return results

    def build_qwen_scene_workflow(
        self,
        scene_description: str,
        characters: list[dict[str, Any]] | None = None,
        environment: str = "stadium",
        lighting: str = "stadium",
        time_of_day: str = "evening",
        universe: str = "prime",
        composition: str = "medium_shot",
        width: int = 1024,
        height: int = 576,
        steps: int | None = None,
        guidance: float | None = None,
        seed: int | None = None,
        filename_prefix: str = "scene_still",
    ) -> dict[str, Any]:
        """Build a Qwen-Image 2.1 scene still workflow from any-language brief.

        The scene description is translated to English first, then the
        prompt engine assembles style lock, characters, and environment.
        """
        if seed is None:
            seed = random.randint(0, 2**32)

        prompt = self.generate_scene_prompt(
            scene_description,
            characters or [],
            environment=environment,
            lighting=lighting,
            time_of_day=time_of_day,
            universe=universe,
            composition=composition,
        )
        return self._build_qwen_workflow(
            prompt,
            width,
            height,
            steps if steps is not None else self._model.default_steps,
            guidance if guidance is not None else self._model.default_cfg,
            seed,
            filename_prefix,
        )

    def _build_qwen_workflow(
        self,
        prompt: str,
        width: int,
        height: int,
        steps: int,
        guidance: float,
        seed: int,
        filename_prefix: str,
        negative_prompt: str | None = None,
    ) -> dict[str, Any]:
        """Build a Qwen-Image 2.1 int8 graph with the locked recipe.

        Chain matches the verified baseline workflow:
        UNETLoader -> ModelSamplingAuraFlow(shift 3.0, flow) -> KSampler
        (res_multistep/simple/cfg 1.0) -> VAEDecode -> SaveImage, with the
        qwen3vl_8b encoder loaded under CLIP type qwen_image.
        """
        from kora.engines.workflow_loader import substitute

        if negative_prompt is None:
            negative_prompt = self._model.negative_prompt

        base = {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": "qwen_image_2.1_int8_convrot.safetensors",
                    "weight_dtype": "default",
                },
            },
            "2": {
                "class_type": "ModelSamplingAuraFlow",
                "inputs": {"model": ["1", 0], "shift": 3.0, "sampling": "flow"},
            },
            "3": {
                "class_type": "CLIPLoader",
                "inputs": {
                    "clip_name": "qwen3vl_8b_int8_convrot.safetensors",
                    "type": "qwen_image",
                    "device": "default",
                },
            },
            "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": prompt}},
            "5": {
                "class_type": "CLIPTextEncode",
                "inputs": {"clip": ["3", 0], "text": negative_prompt},
            },
            "6": {
                "class_type": "EmptySD3LatentImage",
                "inputs": {"width": width, "height": height, "batch_size": 1},
            },
            "7": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["2", 0],
                    "positive": ["4", 0],
                    "negative": ["5", 0],
                    "latent_image": ["6", 0],
                    "seed": seed,
                    "steps": steps,
                    "cfg": guidance,
                    "sampler_name": "res_multistep",
                    "scheduler": "simple",
                    "denoise": 1.0,
                },
            },
            "8": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"},
            },
            "9": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["8", 0]}},
            "10": {
                "class_type": "SaveImage",
                "inputs": {"images": ["9", 0], "filename_prefix": filename_prefix},
            },
        }
        return substitute(base, {}, strict=True)

    # -- SDXL / Animagine ----------------------------------------------

    def _build_sdxl_workflow(
        self,
        prompt: str,
        width: int,
        height: int,
        steps: int,
        guidance: float,
        seed: int,
        filename_prefix: str,
    ) -> dict[str, Any]:
        """Build a standard SDXL ComfyUI workflow (for Animagine XL 4.0).

        CLIPSetLastLayer (node 4) is wired into both text encoders so the
        clip-skip setting actually takes effect.
        """
        clip_skip = self._model.extra_settings.get("clip_skip", 2)

        return {
            "1": {
                "class_type": "CheckpointLoaderSimple",
                "inputs": {
                    "ckpt_name": self._model.checkpoint_filename,
                },
            },
            "2": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "text": prompt,
                    "clip": ["4", 0],
                },
            },
            "3": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "text": self._model.negative_prompt,
                    "clip": ["4", 0],
                },
            },
            "4": {
                "class_type": "CLIPSetLastLayer",
                "inputs": {
                    "clip": ["1", 1],
                    "stop_at_clip_layer": -clip_skip,
                },
            },
            "5": {
                "class_type": "EmptyLatentImage",
                "inputs": {
                    "width": width,
                    "height": height,
                    "batch_size": 1,
                },
            },
            "6": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["1", 0],
                    "positive": ["2", 0],
                    "negative": ["3", 0],
                    "latent_image": ["5", 0],
                    "seed": seed,
                    "steps": steps,
                    "cfg": guidance,
                    "sampler_name": self._model.default_sampler,
                    "scheduler": self._model.default_scheduler,
                    "denoise": 1.0,
                },
            },
            "7": {
                "class_type": "VAEDecode",
                "inputs": {
                    "samples": ["6", 0],
                    "vae": ["1", 2],
                },
            },
            "8": {
                "class_type": "SaveImage",
                "inputs": {
                    "images": ["7", 0],
                    "filename_prefix": filename_prefix,
                },
            },
        }

    # -- FLUX (retired on this stack, kept for reference) ---------------

    def build_flux_keyframe_workflow(
        self,
        character_id: str,
        expression: str = "neutral",
        width: int = 1024,
        height: int = 1024,
        steps: int = 20,
        guidance: float = 3.5,
        seed: int | None = None,
        filename_prefix: str = "",
    ) -> dict[str, Any]:
        """Build complete ComfyUI API workflow for FLUX keyframe generation."""
        if seed is None:
            seed = random.randint(0, 2**32)

        prompt = self.generate_keyframe_prompt(character_id, expression=expression)

        if not filename_prefix:
            filename_prefix = f"{character_id}_keyframe"

        return self._build_flux_workflow(
            prompt, width, height, steps, guidance, seed, filename_prefix
        )

    def build_flux_expression_sheet_workflow(
        self,
        character_id: str,
        expressions: list[str] | None = None,
        width: int = 1024,
        height: int = 1024,
        steps: int = 20,
        guidance: float = 3.5,
        seed: int | None = None,
    ) -> list[tuple[str, dict[str, Any]]]:
        """Build FLUX workflows for expression sheet, one per expression."""
        prompts = self.generate_expression_prompts(character_id, expressions)

        if seed is None:
            seed = random.randint(0, 2**32)

        results = []
        for i, (expr, prompt) in enumerate(prompts.items()):
            workflow = self._build_flux_workflow(
                prompt, width, height, steps, guidance, seed + i, f"{character_id}_{expr}"
            )
            results.append((expr, workflow))

        return results

    def _build_flux_workflow(
        self,
        prompt: str,
        width: int,
        height: int,
        steps: int,
        guidance: float,
        seed: int,
        filename_prefix: str,
    ) -> dict[str, Any]:
        """Build a standard FLUX ComfyUI workflow."""
        extra = self._model.extra_settings
        return {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": "flux1-dev-fp8.safetensors",
                    "weight_dtype": "default",
                },
            },
            "2": {
                "class_type": "DualCLIPLoader",
                "inputs": {
                    "clip_name1": "clip_l.safetensors",
                    "clip_name2": "t5xxl_fp8_e4m3fn.safetensors",
                    "type": "flux",
                },
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": "ae.safetensors"},
            },
            "4": {
                "class_type": "CLIPTextEncodeFlux",
                "inputs": {
                    "clip": ["2", 0],
                    "clip_l": prompt,
                    "t5xxl": prompt,
                    "guidance": guidance,
                },
            },
            "5": {
                "class_type": "FluxGuidance",
                "inputs": {"conditioning": ["4", 0], "guidance": guidance},
            },
            "6": {
                "class_type": "EmptyLatentImage",
                "inputs": {"width": width, "height": height, "batch_size": 1},
            },
            "7": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["1", 0],
                    "positive": ["5", 0],
                    "negative": ["5", 0],
                    "latent_image": ["6", 0],
                    "seed": seed,
                    "steps": steps,
                    "cfg": 1.0,
                    "sampler_name": "euler",
                    "scheduler": "normal",
                    "denoise": 1.0,
                },
            },
            "8": {
                "class_type": "VAEDecode",
                "inputs": {"samples": ["7", 0], "vae": ["3", 0]},
            },
            "9": {
                "class_type": "SaveImage",
                "inputs": {"images": ["8", 0], "filename_prefix": filename_prefix},
            },
        }

    # ------------------------------------------------------------------
    # Utility methods
    # ------------------------------------------------------------------

    def _resolve_outfit(self, char: CharacterVisual, outfit: str) -> str:
        """Resolve outfit description from character data."""
        model = char.character_model

        jersey = model.get("jersey", "")
        if jersey:
            return jersey

        outfit_desc = model.get("outfit", "")
        if outfit_desc:
            return outfit_desc

        club_id = char.club_id
        if club_id and club_id in CLUB_COLORS:
            colors = CLUB_COLORS[club_id]
            return f"team jersey in {colors.get('primary', 'red')}"

        return "football kit"

    def validate_prompt(self, prompt: str, max_tokens: int = 480) -> tuple[bool, int]:
        """Validate prompt length for model context window."""
        estimated_tokens = len(prompt) // 4
        return estimated_tokens <= max_tokens, estimated_tokens

    def get_prompt_preview(self, prompt: str, max_chars: int = 200) -> str:
        """Truncated preview of a prompt for display."""
        if len(prompt) <= max_chars:
            return prompt
        return prompt[:max_chars] + "..."

    def get_negative_prompt(self) -> str:
        """Get the negative prompt for the current model.

        Returns empty string for FLUX (which ignores negatives).
        """
        return self._model.negative_prompt

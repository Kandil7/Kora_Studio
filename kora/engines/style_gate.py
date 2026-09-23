"""Style Gate — automated visual quality validation for character models.

Runs a 20-image Hamza test matrix to validate that a model produces
stylized 2D output (not photorealistic) before production use.

Acceptance thresholds:
- 18/20 visibly stylized 2D
- 19/20 no photorealism
- 16/20 Hamza identity match
- 20/20 no real logos
- 20/20 no random text
- 17/20 hands/face intact
- 15/20 usable in episode
- <90s generation time
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kora.engines.model_profiles import ModelProfile, get_model

# Hamza's 6 expressions from his character YAML
HAMZA_EXPRESSIONS = ["determined", "angry", "happy", "sad", "shocked", "nervous"]

# Camera angles for the test matrix
CAMERA_ANGLES = [
    "close_up",
    "medium_shot",
    "full_body",
]

# Total images: 6 expressions × 3 angles + 2 bonus = 20
# Bonus: 1 wide_shot determined, 1 action_shot determined


@dataclass
class ImageQualityResult:
    """Quality assessment for a single generated image."""

    image_path: str
    expression: str
    angle: str
    is_stylized_2d: bool = False
    no_photorealism: bool = False
    identity_match: bool = False
    no_logos: bool = False
    no_text: bool = False
    hands_face_intact: bool = False
    usable: bool = False
    generation_time_s: float = 0.0
    notes: str = ""


@dataclass
class StyleGateReport:
    """Aggregated results from a Style Gate validation run."""

    model_id: str
    total_images: int = 0
    results: list[ImageQualityResult] = field(default_factory=list)

    # Scores (out of total_images)
    stylized_2d_count: int = 0
    no_photorealism_count: int = 0
    identity_match_count: int = 0
    no_logos_count: int = 0
    no_text_count: int = 0
    hands_face_count: int = 0
    usable_count: int = 0

    # Timing
    avg_generation_time_s: float = 0.0
    max_generation_time_s: float = 0.0

    # Verdict
    passed: bool = False
    failure_reasons: list[str] = field(default_factory=list)

    @property
    def stylized_2d_rate(self) -> float:
        return self.stylized_2d_count / self.total_images if self.total_images else 0.0

    @property
    def no_photorealism_rate(self) -> float:
        return self.no_photorealism_count / self.total_images if self.total_images else 0.0

    @property
    def identity_match_rate(self) -> float:
        return self.identity_match_count / self.total_images if self.total_images else 0.0

    def summary(self) -> str:
        """Human-readable summary of the report."""
        lines = [
            f"Style Gate Report: {self.model_id}",
            f"  Total images: {self.total_images}",
            f"  Stylized 2D: {self.stylized_2d_count}/{self.total_images} ({self.stylized_2d_rate:.0%})",
            f"  No photorealism: {self.no_photorealism_count}/{self.total_images} ({self.no_photorealism_rate:.0%})",
            f"  Identity match: {self.identity_match_count}/{self.total_images} ({self.identity_match_rate:.0%})",
            f"  No logos: {self.no_logos_count}/{self.total_images}",
            f"  No text: {self.no_text_count}/{self.total_images}",
            f"  Hands/face OK: {self.hands_face_count}/{self.total_images}",
            f"  Usable: {self.usable_count}/{self.total_images}",
            f"  Avg gen time: {self.avg_generation_time_s:.1f}s",
            f"  Max gen time: {self.max_generation_time_s:.1f}s",
            f"  VERDICT: {'PASS' if self.passed else 'FAIL'}",
        ]
        if self.failure_reasons:
            lines.append("  Failure reasons:")
            for reason in self.failure_reasons:
                lines.append(f"    - {reason}")
        return "\n".join(lines)


def generate_hamza_test_prompts(
    model_id: str | None = None,
) -> list[dict[str, Any]]:
    """Generate the 20 prompts for the Hamza style gate test.

    Returns a list of dicts with keys: prompt, negative_prompt, expression, angle, filename.
    """
    from kora.engines.prompt_engine import PromptEngine

    model = get_model(model_id)
    engine = PromptEngine()

    prompts = []

    # 6 expressions × 3 angles = 18 images
    for expression in HAMZA_EXPRESSIONS:
        for angle in CAMERA_ANGLES:
            # Generate the prompt using the engine
            prompt = engine.generate_keyframe_prompt(
                character_id="hamza",
                expression=expression,
                composition=angle,
            )

            # Prepend the model's style lock
            full_prompt = f"{model.style_lock}, {prompt}"

            filename = f"style_gate_hamza_{expression}_{angle}"

            prompts.append(
                {
                    "prompt": full_prompt,
                    "negative_prompt": model.negative_prompt,
                    "expression": expression,
                    "angle": angle,
                    "filename": filename,
                }
            )

    # Bonus 1: wide_shot determined
    prompt = engine.generate_keyframe_prompt(
        character_id="hamza",
        expression="determined",
        composition="wide_shot",
    )
    prompts.append(
        {
            "prompt": f"{model.style_lock}, {prompt}",
            "negative_prompt": model.negative_prompt,
            "expression": "determined",
            "angle": "wide_shot",
            "filename": "style_gate_hamza_determined_wide_shot",
        }
    )

    # Bonus 2: action_shot determined
    prompt = engine.generate_keyframe_prompt(
        character_id="hamza",
        expression="determined",
        composition="action_shot",
    )
    prompts.append(
        {
            "prompt": f"{model.style_lock}, {prompt}",
            "negative_prompt": model.negative_prompt,
            "expression": "determined",
            "angle": "action_shot",
            "filename": "style_gate_hamza_determined_action_shot",
        }
    )

    return prompts


def evaluate_image(
    image_path: str,
    expression: str,
    angle: str,
    generation_time_s: float = 0.0,
    *,
    is_stylized_2d: bool = False,
    no_photorealism: bool = False,
    identity_match: bool = False,
    no_logos: bool = False,
    no_text: bool = False,
    hands_face_intact: bool = False,
    usable: bool = False,
    notes: str = "",
) -> ImageQualityResult:
    """Create an ImageQualityResult for a single image.

    In automated mode, these booleans would come from an image analysis model.
    In manual mode, a human reviewer sets them.
    """
    return ImageQualityResult(
        image_path=image_path,
        expression=expression,
        angle=angle,
        is_stylized_2d=is_stylized_2d,
        no_photorealism=no_photorealism,
        identity_match=identity_match,
        no_logos=no_logos,
        no_text=no_text,
        hands_face_intact=hands_face_intact,
        usable=usable,
        generation_time_s=generation_time_s,
        notes=notes,
    )


def evaluate_style_gate(
    results: list[ImageQualityResult],
    model_id: str | None = None,
) -> StyleGateReport:
    """Aggregate individual image results into a Style Gate report.

    Applies acceptance thresholds from the model profile.
    """
    model = get_model(model_id)
    total = len(results)

    report = StyleGateReport(
        model_id=model.model_id,
        total_images=total,
        results=results,
    )

    # Count passes
    for r in results:
        if r.is_stylized_2d:
            report.stylized_2d_count += 1
        if r.no_photorealism:
            report.no_photorealism_count += 1
        if r.identity_match:
            report.identity_match_count += 1
        if r.no_logos:
            report.no_logos_count += 1
        if r.no_text:
            report.no_text_count += 1
        if r.hands_face_intact:
            report.hands_face_count += 1
        if r.usable:
            report.usable_count += 1

    # Timing
    times = [r.generation_time_s for r in results if r.generation_time_s > 0]
    if times:
        report.avg_generation_time_s = sum(times) / len(times)
        report.max_generation_time_s = max(times)

    # Check thresholds
    failure_reasons = []

    if report.stylized_2d_count < model.min_stylized_2d_score:
        failure_reasons.append(
            f"Stylized 2D: {report.stylized_2d_count}/{total} < {model.min_stylized_2d_score} required"
        )

    if report.no_photorealism_count < model.min_no_photorealism_score:
        failure_reasons.append(
            f"No photorealism: {report.no_photorealism_count}/{total} < {model.min_no_photorealism_score} required"
        )

    if report.identity_match_count < model.min_identity_match_score:
        failure_reasons.append(
            f"Identity match: {report.identity_match_count}/{total} < {model.min_identity_match_score} required"
        )

    if report.no_logos_count < model.min_no_logos_score:
        failure_reasons.append(
            f"No logos: {report.no_logos_count}/{total} < {model.min_no_logos_score} required"
        )

    if report.no_text_count < model.min_no_text_score:
        failure_reasons.append(
            f"No text: {report.no_text_count}/{total} < {model.min_no_text_score} required"
        )

    if report.hands_face_count < model.min_hands_face_score:
        failure_reasons.append(
            f"Hands/face: {report.hands_face_count}/{total} < {model.min_hands_face_score} required"
        )

    if report.usable_count < model.min_usable_score:
        failure_reasons.append(
            f"Usable: {report.usable_count}/{total} < {model.min_usable_score} required"
        )

    if report.max_generation_time_s > model.max_generation_time_s:
        failure_reasons.append(
            f"Max gen time: {report.max_generation_time_s:.1f}s > {model.max_generation_time_s}s limit"
        )

    report.failure_reasons = failure_reasons
    report.passed = len(failure_reasons) == 0

    return report

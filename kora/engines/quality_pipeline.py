"""Quality pipeline for visual generation in ALAM EL KORA.

Runs the Style Gate validation, analyzes generated images, and produces
acceptance reports for production use.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kora.engines.model_profiles import ModelProfile, get_model
from kora.engines.style_gate import (
    ImageQualityResult,
    StyleGateReport,
    evaluate_style_gate,
    generate_hamza_test_prompts,
)


@dataclass
class PipelineConfig:
    """Configuration for the quality pipeline."""

    model_id: str = "animagine-xl-4.0"
    output_dir: Path = field(default_factory=lambda: Path("output/style_gate"))
    save_prompts: bool = True
    save_report: bool = True
    auto_analyze: bool = False  # Whether to use automated image analysis


@dataclass
class PipelineResult:
    """Result from a quality pipeline run."""

    config: PipelineConfig
    report: StyleGateReport | None = None
    prompts: list[dict[str, Any]] = field(default_factory=list)
    output_dir: Path | None = None
    elapsed_s: float = 0.0


class QualityPipeline:
    """Manages the visual quality validation pipeline.

    Workflow:
    1. Generate test prompts (Hamza matrix)
    2. Send to ComfyUI for generation
    3. Collect results (manual or automated)
    4. Evaluate against thresholds
    5. Produce acceptance report
    """

    def __init__(self, config: PipelineConfig | None = None) -> None:
        self._config = config or PipelineConfig()
        self._model = get_model(self._config.model_id)

    @property
    def config(self) -> PipelineConfig:
        return self._config

    @property
    def model(self) -> ModelProfile:
        return self._model

    def generate_test_prompts(self) -> list[dict[str, Any]]:
        """Generate the 20 Hamza test prompts."""
        return generate_hamza_test_prompts(self._config.model_id)

    def prepare_output_dir(self) -> Path:
        """Create and return the output directory."""
        output_dir = self._config.output_dir
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir

    def save_prompts(self, prompts: list[dict[str, Any]], output_dir: Path) -> Path:
        """Save prompts to a JSON file for reference."""
        prompts_file = output_dir / "test_prompts.json"
        with open(prompts_file, "w", encoding="utf-8") as f:
            json.dump(prompts, f, indent=2, ensure_ascii=False)
        return prompts_file

    def evaluate_results(
        self,
        results: list[ImageQualityResult],
    ) -> StyleGateReport:
        """Evaluate image results against style gate thresholds."""
        return evaluate_style_gate(results, self._config.model_id)

    def save_report(self, report: StyleGateReport, output_dir: Path) -> Path:
        """Save the style gate report to a JSON file."""
        report_data = {
            "model_id": report.model_id,
            "total_images": report.total_images,
            "passed": report.passed,
            "failure_reasons": report.failure_reasons,
            "scores": {
                "stylized_2d": report.stylized_2d_count,
                "no_photorealism": report.no_photorealism_count,
                "identity_match": report.identity_match_count,
                "no_logos": report.no_logos_count,
                "no_text": report.no_text_count,
                "hands_face": report.hands_face_count,
                "usable": report.usable_count,
            },
            "timing": {
                "avg_generation_time_s": report.avg_generation_time_s,
                "max_generation_time_s": report.max_generation_time_s,
            },
            "results": [
                {
                    "image_path": r.image_path,
                    "expression": r.expression,
                    "angle": r.angle,
                    "is_stylized_2d": r.is_stylized_2d,
                    "no_photorealism": r.no_photorealism,
                    "identity_match": r.identity_match,
                    "no_logos": r.no_logos,
                    "no_text": r.no_text,
                    "hands_face_intact": r.hands_face_intact,
                    "usable": r.usable,
                    "generation_time_s": r.generation_time_s,
                    "notes": r.notes,
                }
                for r in report.results
            ],
        }

        report_file = output_dir / "style_gate_report.json"
        with open(report_file, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        return report_file

    def run(
        self,
        manual_results: list[ImageQualityResult] | None = None,
    ) -> PipelineResult:
        """Run the full quality pipeline.

        If manual_results is provided, evaluates them directly.
        Otherwise, generates prompts and waits for images.
        """
        start = time.time()
        output_dir = self.prepare_output_dir()
        prompts = self.generate_test_prompts()

        # Save prompts
        if self._config.save_prompts:
            self.save_prompts(prompts, output_dir)

        result = PipelineResult(
            config=self._config,
            prompts=prompts,
            output_dir=output_dir,
        )

        # Evaluate if results provided
        if manual_results:
            result.report = self.evaluate_results(manual_results)

            if self._config.save_report and result.report:
                self.save_report(result.report, output_dir)

        result.elapsed_s = time.time() - start
        return result

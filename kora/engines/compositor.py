"""Compositing engine — multi-layer video/image compositing.

Handles:
- Character-over-background compositing (green screen removal)
- Text overlays (lower thirds, score bugs, nameplates)
- Visual effect overlays (shake, flash, zoom)
- Multi-layer composition via FFmpeg filter graph

Reference: workflows/MANIFEST.yaml
"""

from __future__ import annotations

import logging
import subprocess
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class CompositeMode(StrEnum):
    """Compositing modes."""

    OVERLAY = "overlay"
    GREEN_SCREEN = "green_screen"
    ALPHA_MASK = "alpha_mask"


class TextPosition(StrEnum):
    """Text overlay positions."""

    TOP_LEFT = "top_left"
    TOP_CENTER = "top_center"
    TOP_RIGHT = "top_right"
    CENTER = "center"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_CENTER = "bottom_center"
    BOTTOM_RIGHT = "bottom_right"


class Layer(BaseModel):
    """A single compositing layer."""

    source_path: str
    mode: CompositeMode = CompositeMode.OVERLAY
    position: tuple[int, int] = (0, 0)
    opacity: float = 1.0
    scale: float = 1.0
    start_frame: int = 0
    end_frame: int = 0  # 0 = entire duration


class TextOverlay(BaseModel):
    """Text overlay configuration."""

    text: str
    position: TextPosition = TextPosition.BOTTOM_CENTER
    font_name: str = "Arial"
    font_size: int = 48
    font_color: str = "white"
    outline_color: str = "black"
    outline_width: int = 2
    bg_color: str = ""
    bg_opacity: float = 0.7
    start_frame: int = 0
    end_frame: int = 0
    margin: int = 20


class CompositorConfig(BaseModel):
    """Configuration for the compositor."""

    resolution: tuple[int, int] = (1920, 1080)
    fps: int = 24
    background_color: str = "black"


class CompositeRequest(BaseModel):
    """Request for compositing operation."""

    background_path: str
    layers: list[Layer] = Field(default_factory=list)
    text_overlays: list[TextOverlay] = Field(default_factory=list)
    output_path: str = ""
    config: CompositorConfig = Field(default_factory=CompositorConfig)


class CompositeResult(BaseModel):
    """Result of compositing."""

    success: bool = False
    output_path: str = ""
    layers_composed: int = 0
    text_overlays: int = 0
    error: str = ""


class CompositorEngine:
    """Multi-layer compositing engine via FFmpeg.

    Data flow: background + layers + text -> FFmpeg filter graph -> output
    """

    def __init__(self, config: CompositorConfig | None = None) -> None:
        self._config = config or CompositorConfig()

    def composite(self, request: CompositeRequest) -> CompositeResult:
        """Composite multiple layers and text onto a background."""
        bg_path = Path(request.background_path)
        if not bg_path.exists():
            return CompositeResult(success=False, error=f"Background not found: {bg_path}")

        output_path = (
            Path(request.output_path)
            if request.output_path
            else bg_path.with_stem(f"{bg_path.stem}_composite")
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)

        w, h = request.config.resolution

        cmd = ["ffmpeg", "-y"]
        filter_parts: list[str] = []

        # Input background
        cmd.extend(["-i", str(bg_path)])
        filter_parts.append(
            f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,"
            f"setsar=1,format=rgba[bg]"
        )

        current_label = "[bg]"
        input_idx = 1

        # Add layer inputs and build overlay chain
        for i, layer in enumerate(request.layers):
            layer_path = Path(layer.source_path)
            if not layer_path.exists():
                logger.warning("Layer %d source not found: %s", i, layer_path)
                continue

            cmd.extend(["-i", str(layer_path)])
            layer_label = f"layer_{i}"

            # Scale layer
            if layer.scale != 1.0:
                lw = int(w * layer.scale)
                lh = int(h * layer.scale)
                filter_parts.append(
                    f"[{input_idx}:v]scale={lw}:{lh}:force_original_aspect_ratio=decrease,"
                    f"format=rgba[{layer_label}_scaled]"
                )
                layer_input = f"[{layer_label}_scaled]"
            else:
                filter_parts.append(f"[{input_idx}:v]format=rgba[{layer_label}_scaled]")
                layer_input = f"[{layer_label}_scaled]"

            # Apply opacity
            if layer.opacity < 1.0:
                filter_parts.append(
                    f"{layer_input}colorchannelmixer=aa={layer.opacity}[{layer_label}_opaque]"
                )
                layer_input = f"[{layer_label}_opaque]"

            # Green screen removal
            if layer.mode == CompositeMode.GREEN_SCREEN:
                filter_parts.append(
                    f"{layer_input}colorkey=color=green:similarity=0.3:blend=0.1[{layer_label}_keyed]"
                )
                layer_input = f"[{layer_label}_keyed]"

            # Overlay onto current composition
            x, y = layer.position
            out_label = f"comp_{i}"
            filter_parts.append(f"{current_label}{layer_input}overlay={x}:{y}[{out_label}]")
            current_label = f"[{out_label}]"
            input_idx += 1

        # Add text overlays
        for i, text_cfg in enumerate(request.text_overlays):
            x, y = self._get_text_position(text_cfg.position, w, h, text_cfg.margin)

            # Build drawtext filter
            drawtext = (
                f"drawtext=text='{text_cfg.text}'"
                f":fontfile="
                f":fontsize={text_cfg.font_size}"
                f":fontcolor={text_cfg.font_color}"
                f":borderw={text_cfg.outline_width}"
                f":bordercolor={text_cfg.outline_color}"
                f":x={x}:y={y}"
            )

            if text_cfg.bg_color:
                drawtext += (
                    f":box=1:boxcolor={text_cfg.bg_color}@{text_cfg.bg_opacity}:boxborderw=10"
                )

            out_label = f"text_{i}"
            filter_parts.append(f"{current_label}{drawtext}[{out_label}]")
            current_label = f"[{out_label}]"

        # Build final command
        if filter_parts:
            filter_complex = ";\n".join(filter_parts)
            cmd.extend(["-filter_complex", filter_complex])

        cmd.extend(["-map", current_label])
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-an",
                str(output_path),
            ]
        )

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if result.returncode == 0:
                return CompositeResult(
                    success=True,
                    output_path=str(output_path),
                    layers_composed=len(request.layers),
                    text_overlays=len(request.text_overlays),
                )
            else:
                return CompositeResult(
                    success=False,
                    error=f"FFmpeg failed: {result.stderr[:500]}",
                )
        except Exception as e:
            return CompositeResult(success=False, error=str(e))

    def composite_character_over_background(
        self,
        character_path: str,
        background_path: str,
        output_path: str,
        position: tuple[int, int] = (0, 0),
        scale: float = 1.0,
    ) -> CompositeResult:
        """Composite a character image over a background."""
        request = CompositeRequest(
            background_path=background_path,
            layers=[
                Layer(
                    source_path=character_path,
                    mode=CompositeMode.GREEN_SCREEN,
                    position=position,
                    scale=scale,
                )
            ],
            output_path=output_path,
        )
        return self.composite(request)

    def add_lower_third(
        self,
        video_path: str,
        name_ar: str,
        name_en: str,
        role: str,
        output_path: str,
        start_frame: int = 0,
        end_frame: int = 0,
    ) -> CompositeResult:
        """Add a lower third nameplate to a video."""
        request = CompositeRequest(
            background_path=video_path,
            text_overlays=[
                TextOverlay(
                    text=f"{name_ar} | {name_en}",
                    position=TextPosition.BOTTOM_LEFT,
                    font_size=42,
                    font_color="white",
                    outline_color="black",
                    start_frame=start_frame,
                    end_frame=end_frame,
                ),
                TextOverlay(
                    text=role,
                    position=TextPosition.BOTTOM_LEFT,
                    font_size=28,
                    font_color="yellow",
                    outline_color="black",
                    start_frame=start_frame,
                    end_frame=end_frame,
                ),
            ],
            output_path=output_path,
        )
        return self.composite(request)

    def add_score_bug(
        self,
        video_path: str,
        score: str,
        team_a: str,
        team_b: str,
        output_path: str,
    ) -> CompositeResult:
        """Add a score bug overlay to a video."""
        request = CompositeRequest(
            background_path=video_path,
            text_overlays=[
                TextOverlay(
                    text=f"{team_a} {score} {team_b}",
                    position=TextPosition.TOP_RIGHT,
                    font_size=36,
                    font_color="white",
                    bg_color="black",
                    bg_opacity=0.8,
                ),
            ],
            output_path=output_path,
        )
        return self.composite(request)

    def _get_text_position(
        self, position: TextPosition, w: int, h: int, margin: int
    ) -> tuple[str, str]:
        """Get FFmpeg x:y coordinates for text position."""
        positions = {
            TextPosition.TOP_LEFT: (str(margin), str(margin)),
            TextPosition.TOP_CENTER: ("(w-text_w)/2", str(margin)),
            TextPosition.TOP_RIGHT: (str(w - margin), str(margin)),
            TextPosition.CENTER: ("(w-text_w)/2", "(h-text_h)/2"),
            TextPosition.BOTTOM_LEFT: (str(margin), str(h - margin)),
            TextPosition.BOTTOM_CENTER: ("(w-text_w)/2", str(h - margin)),
            TextPosition.BOTTOM_RIGHT: (str(w - margin), str(h - margin)),
        }
        return positions.get(position, ("(w-text_w)/2", str(h - margin)))

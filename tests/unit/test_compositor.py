"""Tests for compositor engine."""

from pathlib import Path

from kora.engines.compositor import (
    CompositorConfig,
    CompositorEngine,
    CompositeMode,
    CompositeRequest,
    CompositeResult,
    Layer,
    TextOverlay,
    TextPosition,
)


class TestCompositeMode:
    def test_modes(self):
        assert CompositeMode.OVERLAY == "overlay"
        assert CompositeMode.GREEN_SCREEN == "green_screen"
        assert CompositeMode.ALPHA_MASK == "alpha_mask"


class TestTextPosition:
    def test_positions(self):
        assert TextPosition.TOP_LEFT == "top_left"
        assert TextPosition.BOTTOM_CENTER == "bottom_center"
        assert TextPosition.CENTER == "center"


class TestLayer:
    def test_default_layer(self):
        layer = Layer(source_path="char.png")
        assert layer.mode == CompositeMode.OVERLAY
        assert layer.opacity == 1.0
        assert layer.scale == 1.0

    def test_green_screen_layer(self):
        layer = Layer(
            source_path="char.png",
            mode=CompositeMode.GREEN_SCREEN,
            position=(100, 200),
            opacity=0.8,
        )
        assert layer.mode == CompositeMode.GREEN_SCREEN
        assert layer.position == (100, 200)
        assert layer.opacity == 0.8


class TestTextOverlay:
    def test_default_overlay(self):
        overlay = TextOverlay(text="Hello")
        assert overlay.position == TextPosition.BOTTOM_CENTER
        assert overlay.font_size == 48
        assert overlay.font_color == "white"

    def test_custom_overlay(self):
        overlay = TextOverlay(
            text="Score: 2-1",
            position=TextPosition.TOP_RIGHT,
            font_size=36,
            bg_color="black",
        )
        assert overlay.position == TextPosition.TOP_RIGHT
        assert overlay.bg_color == "black"


class TestCompositorEngine:
    def setup_method(self):
        self.engine = CompositorEngine()

    def test_missing_background(self):
        request = CompositeRequest(background_path="nonexistent.png")
        result = self.engine.composite(request)
        assert result.success is False
        assert "not found" in result.error

    def test_text_position_calculation(self):
        x, y = self.engine._get_text_position(TextPosition.BOTTOM_CENTER, 1920, 1080, 20)
        assert "(w-text_w)/2" in x
        assert "1060" in y

    def test_text_position_top_left(self):
        x, y = self.engine._get_text_position(TextPosition.TOP_LEFT, 1920, 1080, 20)
        assert x == "20"
        assert y == "20"

    def test_character_over_background_missing_char(self):
        result = self.engine.composite_character_over_background(
            "nonexistent_char.png", "bg.png", "out.png"
        )
        assert result.success is False

    def test_compositor_config_default(self):
        config = CompositorConfig()
        assert config.resolution == (1920, 1080)
        assert config.fps == 24

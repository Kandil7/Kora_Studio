"""Tests for brand visual prompts (Plan Sections 7.1-7.3)."""

from __future__ import annotations

import pytest

from kora.engines.brand_visuals import (
    BrandAssetType,
    BrandColor,
    BrandStyle,
    BrandVisualGenerator,
    BrandVisualRequest,
    BrandVisualResult,
    NILE_FC_STYLE,
    ThumbnailDirector,
)


def make_test_style() -> BrandStyle:
    return BrandStyle(
        name="Test Style",
        colors=[BrandColor(name="Blue", hex="#0000FF", usage="primary")],
        fonts=["Arial"],
        line_weight="bold",
    )


class TestBrandVisualGenerator:
    def test_generate_logo(self):
        gen = BrandVisualGenerator()
        result = gen.generate(
            BrandVisualRequest(
                asset_type=BrandAssetType.LOGO,
                title="Nile FC",
            )
        )
        assert isinstance(result, BrandVisualResult)
        assert "nile fc" in result.positive_prompt.lower()
        assert result.asset_type == BrandAssetType.LOGO

    def test_generate_thumbnail(self):
        gen = BrandVisualGenerator()
        result = gen.generate(
            BrandVisualRequest(
                asset_type=BrandAssetType.THUMBNAIL,
                title="Episode 1",
                characters=["hamza", "ragab"],
            )
        )
        assert "hamza" in result.positive_prompt
        assert "ragab" in result.positive_prompt
        assert result.aspect_ratio == "16:9"

    def test_generate_crest(self):
        gen = BrandVisualGenerator()
        result = gen.generate(
            BrandVisualRequest(
                asset_type=BrandAssetType.CREST,
                title="Nile FC",
            )
        )
        assert "crest" in result.positive_prompt.lower()
        assert "shield" in result.positive_prompt.lower()

    def test_generate_icon(self):
        gen = BrandVisualGenerator()
        result = gen.generate(
            BrandVisualRequest(
                asset_type=BrandAssetType.ICON,
                title="Nile FC",
            )
        )
        assert "icon" in result.positive_prompt.lower()

    def test_generate_end_card(self):
        gen = BrandVisualGenerator()
        result = gen.generate(
            BrandVisualRequest(
                asset_type=BrandAssetType.END_CARD,
                title="Nile FC",
            )
        )
        assert "end card" in result.positive_prompt.lower()
        assert "subscribe" in result.positive_prompt.lower()

    def test_negative_prompt_excludes_real_logos(self):
        gen = BrandVisualGenerator()
        result = gen.generate(BrandVisualRequest(asset_type=BrandAssetType.LOGO))
        assert "real club logos" in result.negative_prompt

    def test_filename_format(self):
        gen = BrandVisualGenerator()
        result = gen.generate(
            BrandVisualRequest(
                asset_type=BrandAssetType.LOGO,
                title="My Logo",
            )
        )
        assert "brand_logo_my_logo" in result.filename

    def test_custom_style(self):
        style = make_test_style()
        gen = BrandVisualGenerator(style)
        result = gen.generate(
            BrandVisualRequest(
                asset_type=BrandAssetType.LOGO,
                style=style,
            )
        )
        assert result.style_applied == "Test Style"
        assert "Blue" in result.positive_prompt

    def test_default_style(self):
        gen = BrandVisualGenerator()
        result = gen.generate(
            BrandVisualRequest(
                asset_type=BrandAssetType.LOGO,
            )
        )
        assert result.style_applied == "Nile FC Official"

    def test_compliance_notes_valid(self):
        gen = BrandVisualGenerator()
        result = gen.generate(
            BrandVisualRequest(
                asset_type=BrandAssetType.LOGO,
                resolution="1280x720",
                aspect_ratio="16:9",
            )
        )
        assert len(result.compliance_notes) == 0

    def test_compliance_notes_invalid_resolution(self):
        gen = BrandVisualGenerator()
        result = gen.generate(
            BrandVisualRequest(
                asset_type=BrandAssetType.LOGO,
                resolution="640x480",
            )
        )
        assert len(result.compliance_notes) > 0

    def test_metadata_populated(self):
        gen = BrandVisualGenerator()
        result = gen.generate(
            BrandVisualRequest(
                asset_type=BrandAssetType.LOGO,
                platform="tiktok",
            )
        )
        assert result.metadata["platform"] == "tiktok"

    def test_color_palette_in_prompt(self):
        gen = BrandVisualGenerator()
        result = gen.generate(BrandVisualRequest(asset_type=BrandAssetType.LOGO))
        assert "#0A1F44" in result.positive_prompt  # Deep Navy hex


class TestBrandStyle:
    def test_nile_fc_style(self):
        assert NILE_FC_STYLE.name == "Nile FC Official"
        assert len(NILE_FC_STYLE.colors) == 4
        assert NILE_FC_STYLE.line_weight == "bold"

    def test_brand_color(self):
        color = BrandColor(name="Test", hex="#FF0000", usage="accent")
        assert color.hex == "#FF0000"


class TestThumbnailDirector:
    def test_generate_variants(self):
        director = ThumbnailDirector()
        variants = director.generate_variants(
            title="Episode 1",
            episode_number=1,
            characters=["hamza"],
        )
        assert len(variants) == 2
        assert variants[0].metadata["variant"] == "expressive"
        assert variants[1].metadata["variant"] == "minimal"

    def test_variants_different_filenames(self):
        director = ThumbnailDirector()
        variants = director.generate_variants(title="Test", episode_number=1)
        assert variants[0].filename != variants[1].filename

    def test_variants_both_thumbnails(self):
        director = ThumbnailDirector()
        variants = director.generate_variants(title="Test", episode_number=1)
        assert all(v.asset_type == BrandAssetType.THUMBNAIL for v in variants)


class TestEnums:
    def test_asset_types(self):
        assert BrandAssetType.LOGO == "logo"
        assert len(list(BrandAssetType)) == 8

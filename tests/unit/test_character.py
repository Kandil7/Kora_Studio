"""Tests for character consistency engine (P16).

Covers:
- CharacterProfile creation and persistence
- CharacterAppearance details
- CharacterOutfit management
- PromptTemplate rendering
- CharacterRegistry CRUD operations
- Reference image management
- Prompt generation for consistent visuals
- Consistency validation
"""

import pytest

from kora.engines.character import (
    CharacterAppearance,
    CharacterOutfit,
    CharacterProfile,
    CharacterRegistry,
    PromptTemplate,
)


class TestCharacterAppearance:
    def test_defaults(self):
        appearance = CharacterAppearance()
        assert appearance.gender == "male"
        assert appearance.skin_tone == "medium"
        assert appearance.hair_color == "black"

    def test_custom(self):
        appearance = CharacterAppearance(
            age_range="25-30",
            gender="female",
            skin_tone="light",
            hair_color="brown",
            hair_style="long",
        )
        assert appearance.age_range == "25-30"
        assert appearance.hair_style == "long"


class TestCharacterOutfit:
    def test_defaults(self):
        outfit = CharacterOutfit()
        assert outfit.name == "default"
        assert outfit.accessories == []

    def test_custom(self):
        outfit = CharacterOutfit(
            name="formal",
            description="suit and tie",
            top="white shirt",
            bottom="black pants",
            accessories=["watch", "tie"],
        )
        assert outfit.name == "formal"
        assert len(outfit.accessories) == 2


class TestCharacterProfile:
    def test_defaults(self):
        profile = CharacterProfile(id="kareem", name="Kareem")
        assert profile.id == "kareem"
        assert profile.outfits == []
        assert profile.reference_images == []

    def test_default_outfit(self):
        profile = CharacterProfile(
            id="kareem",
            name="Kareem",
            outfits=[CharacterOutfit(name="casual", description="t-shirt")],
        )
        assert profile.default_outfit is not None
        assert profile.default_outfit.name == "casual"

    def test_no_default_outfit(self):
        profile = CharacterProfile(id="kareem", name="Kareem")
        assert profile.default_outfit is None

    def test_get_outfit(self):
        profile = CharacterProfile(
            id="kareem",
            name="Kareem",
            outfits=[
                CharacterOutfit(name="casual"),
                CharacterOutfit(name="formal"),
            ],
        )
        assert profile.get_outfit("formal") is not None
        assert profile.get_outfit("formal").name == "formal"
        assert profile.get_outfit("nonexistent") is None


class TestPromptTemplate:
    def test_render(self):
        template = PromptTemplate(
            character_id="kareem",
            template="{character} in {scene}, {style} style",
            variables={"character": "Kareem", "style": "realistic"},
        )
        result = template.render(scene="kitchen")
        assert result == "Kareem in kitchen, realistic style"

    def test_render_with_kwargs(self):
        template = PromptTemplate(
            character_id="kareem",
            template="{character} wearing {outfit}",
        )
        result = template.render(outfit="formal suit")
        assert "formal suit" in result

    def test_negative_prompt(self):
        template = PromptTemplate(
            character_id="kareem",
            template="test",
            negative_prompt="blurry, distorted",
        )
        assert template.negative_prompt == "blurry, distorted"


class TestCharacterRegistry:
    def test_init(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path / "chars"))
        assert (tmp_path / "chars").exists()

    def test_add_character(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        profile = CharacterProfile(id="kareem", name="Kareem")
        path = registry.add_character(profile)
        assert path.exists()

    def test_get_character(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        profile = CharacterProfile(id="kareem", name="Kareem")
        registry.add_character(profile)

        loaded = registry.get_character("kareem")
        assert loaded is not None
        assert loaded.name == "Kareem"

    def test_get_missing_character(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        loaded = registry.get_character("nonexistent")
        assert loaded is None

    def test_list_characters(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        registry.add_character(CharacterProfile(id="kareem", name="Kareem"))
        registry.add_character(CharacterProfile(id="sara", name="Sara"))

        chars = registry.list_characters()
        assert len(chars) == 2

    def test_remove_character(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        registry.add_character(CharacterProfile(id="kareem", name="Kareem"))

        result = registry.remove_character("kareem")
        assert result is True
        assert registry.get_character("kareem") is None

    def test_remove_nonexistent(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        result = registry.remove_character("nonexistent")
        assert result is False

    def test_persistence(self, tmp_path):
        registry1 = CharacterRegistry(data_dir=str(tmp_path))
        registry1.add_character(CharacterProfile(id="kareem", name="Kareem"))

        registry2 = CharacterRegistry(data_dir=str(tmp_path))
        loaded = registry2.get_character("kareem")
        assert loaded is not None


class TestReferenceImages:
    def test_add_reference_image(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        registry.add_character(CharacterProfile(id="kareem", name="Kareem"))

        result = registry.add_reference_image("kareem", "/images/kareem_01.jpg")
        assert result is True

        profile = registry.get_character("kareem")
        assert "/images/kareem_01.jpg" in profile.reference_images

    def test_add_duplicate_image(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        registry.add_character(CharacterProfile(id="kareem", name="Kareem"))

        registry.add_reference_image("kareem", "/images/kareem_01.jpg")
        registry.add_reference_image("kareem", "/images/kareem_01.jpg")

        profile = registry.get_character("kareem")
        assert profile.reference_images.count("/images/kareem_01.jpg") == 1

    def test_add_image_nonexistent_character(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        result = registry.add_reference_image("nonexistent", "/images/test.jpg")
        assert result is False


class TestPromptGeneration:
    def test_generate_prompt(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        profile = CharacterProfile(
            id="kareem",
            name="Kareem",
            appearance=CharacterAppearance(
                gender="male",
                age_range="30-40",
                skin_tone="medium",
                hair_color="black",
                hair_style="short",
                eye_color="brown",
            ),
            outfits=[
                CharacterOutfit(name="casual", description="white t-shirt and jeans"),
            ],
        )
        registry.add_character(profile)

        prompt = registry.generate_prompt("kareem", "standing in kitchen")
        assert "male" in prompt
        assert "30-40" in prompt
        assert "black" in prompt
        assert "standing in kitchen" in prompt

    def test_generate_prompt_with_outfit(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        profile = CharacterProfile(
            id="kareem",
            name="Kareem",
            appearance=CharacterAppearance(),
            outfits=[
                CharacterOutfit(name="formal", description="suit and tie"),
            ],
        )
        registry.add_character(profile)

        prompt = registry.generate_prompt("kareem", outfit="formal")
        assert "suit and tie" in prompt

    def test_generate_prompt_missing_character(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        prompt = registry.generate_prompt("nonexistent", "test")
        assert prompt == "test"


class TestTemplates:
    def test_add_template(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        template = PromptTemplate(
            character_id="kareem",
            template="{character} in {scene}",
        )
        registry.add_template(template)

        loaded = registry.get_template("kareem")
        assert loaded is not None

    def test_get_missing_template(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        loaded = registry.get_template("nonexistent")
        assert loaded is None


class TestConsistencyValidation:
    def test_valid_character(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        profile = CharacterProfile(
            id="kareem",
            name="Kareem",
            appearance=CharacterAppearance(),
            outfits=[CharacterOutfit()],
            reference_images=["/img1.jpg", "/img2.jpg", "/img3.jpg"],
            voice_id="ar-EG-KareemNeural",
        )
        registry.add_character(profile)

        issues = registry.validate_consistency("kareem")
        assert len(issues) == 0

    def test_incomplete_character(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        profile = CharacterProfile(
            id="kareem",
            name="Kareem",
            appearance=CharacterAppearance(),  # Has defaults but no outfits/refs/voice
        )
        registry.add_character(profile)

        issues = registry.validate_consistency("kareem")
        assert len(issues) > 0
        assert any("outfit" in i.lower() for i in issues)

    def test_missing_character(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        issues = registry.validate_consistency("nonexistent")
        assert len(issues) == 1
        assert "not found" in issues[0].lower()


class TestConsistencyReport:
    def test_report(self, tmp_path):
        registry = CharacterRegistry(data_dir=str(tmp_path))
        registry.add_character(
            CharacterProfile(
                id="kareem",
                name="Kareem",
                appearance=CharacterAppearance(),
                outfits=[CharacterOutfit()],
                voice_id="test",
            )
        )

        report = registry.get_consistency_report()
        assert "kareem" in report
        assert report["kareem"]["outfit_count"] == 1
        assert report["kareem"]["has_voice"] is True

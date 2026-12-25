"""Style profile tests — P4 Visual Style System.

Tests all 8 style profiles: configuration validation, integration,
deterministic output, and rendering pipeline integration.
"""

from __future__ import annotations

import json
import pathlib
import sys
import unittest

# Add repo root and tests to path
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from cinematic_studio.style.profiles import (  # noqa: E402
    StyleProfile,
    STYLE_PROFILES,
    get_profile,
    list_profiles,
    list_priority_profiles,
    validate_all_profiles,
)
from cinematic_studio.style.integration import (  # noqa: E402
    build_render_context,
    blender_job_from_context,
    svg_frame_from_context,
    visual_layers_for_profile,
    list_all_profile_configs,
    build_style_preview_frame,
)
from cinematic_studio.style.validator import (  # noqa: E402
    validate_profile,
    is_profile_valid,
    get_profile_integration,
)
from cinematic_studio.renderers.blender_worker import BlenderJob  # noqa: E402
from cinematic_studio.renderers.svg_renderer import SVGFrame  # noqa: E402


EXPECTED_PROFILE_IDS = [
    "cinematic_learning_world_3d",
    "illustrated_learning_motion_2d",
    "cinematic_3d_explainer",
    "hybrid_data_storytelling",
    "surreal_digital_world",
    "editorial_kinetic_typography",
    "playful_clay_tactile_3d",
    "voxel_stylized_game_world",
]


class StyleProfileDefinitionTests(unittest.TestCase):
    """Tests that all 8 style profiles are properly defined."""

    def test_all_eight_profiles_exist(self):
        self.assertEqual(set(STYLE_PROFILES.keys()), set(EXPECTED_PROFILE_IDS))

    def test_list_profiles_returns_eight(self):
        profiles = list_profiles()
        self.assertEqual(len(profiles), 8)

    def test_priority_profiles_are_education_profiles(self):
        priority = list_priority_profiles()
        self.assertEqual(len(priority), 2)
        ids = {p.id for p in priority}
        self.assertEqual(ids, {"cinematic_learning_world_3d", "illustrated_learning_motion_2d"})

    def test_get_profile_returns_correct_instance(self):
        profile = get_profile("cinematic_learning_world_3d")
        self.assertEqual(profile.name, "Cinematic Learning World (3D)")
        self.assertEqual(profile.kind, "3d")
        self.assertTrue(profile.priority)

    def test_get_profile_raises_for_unknown_id(self):
        with self.assertRaises(KeyError):
            get_profile("nonexistent_profile")

    def test_profile_to_dict_has_all_fields(self):
        profile = get_profile("cinematic_learning_world_3d")
        d = profile.to_dict()
        required = [
            "id", "name", "priority", "kind", "palette", "materials", "lighting",
            "camera_grammar", "motion_principles", "composition", "transitions",
            "typography", "graphic_treatment", "asset_guidance", "quality_checks",
            "blender_engine", "blender_samples", "svg_font_family", "svg_font_size",
        ]
        for field in required:
            self.assertIn(field, d, f"Missing field '{field}' in profile dict")


class StyleProfileValidationTests(unittest.TestCase):
    """Tests style profile configuration validation."""

    def test_all_profiles_pass_validation(self):
        errors = validate_all_profiles()
        self.assertEqual(errors, {}, f"Unexpected validation errors: {errors}")

    def test_each_profile_is_valid(self):
        for pid in EXPECTED_PROFILE_IDS:
            self.assertTrue(is_profile_valid(pid), f"Profile {pid} should be valid")

    def test_validate_profile_returns_errors_for_invalid(self):
        # Create an invalid profile
        bad = StyleProfile(
            id="bad", name="", kind="invalid_kind", priority=False,
            palette=[], materials=[], lighting="", camera_grammar="",
            motion_principles=[], composition="", transitions=[],
            typography="", graphic_treatment="", asset_guidance="",
            quality_checks=[], blender_engine="INVALID", blender_samples=0,
            svg_font_family="", svg_font_size=0,
        )
        errors = bad.validate()
        self.assertTrue(len(errors) > 0)


class StyleProfileIntegrationTests(unittest.TestCase):
    """Tests integration of style profiles with rendering pipeline."""

    def test_build_render_context(self):
        ctx = build_render_context("cinematic_learning_world_3d")
        self.assertEqual(ctx.profile_id, "cinematic_learning_world_3d")
        self.assertEqual(ctx.kind, "3d")
        self.assertEqual(ctx.blender_engine, "BLENDER_EEVEE")
        self.assertEqual(ctx.blender_samples, 64)
        self.assertEqual(ctx.timebase.fps_num, 24)
        self.assertEqual(ctx.timebase.fps_den, 1)

    def test_blender_job_from_context(self):
        ctx = build_render_context("illustrated_learning_motion_2d")
        job = blender_job_from_context(ctx, frame_start=0, frame_end=23)
        self.assertIsInstance(job, BlenderJob)
        self.assertEqual(job.engine, "BLENDER_EEVEE")
        self.assertEqual(job.fps, 24)
        self.assertEqual(job.frame_start, 0)
        self.assertEqual(job.frame_end, 23)

    def test_visual_layers_for_3d_profile(self):
        layers = visual_layers_for_profile("cinematic_learning_world_3d")
        self.assertEqual(layers, ["blender_3d"])

    def test_visual_layers_for_2d_profile(self):
        layers = visual_layers_for_profile("illustrated_learning_motion_2d")
        self.assertEqual(layers, ["svg_2d"])

    def test_visual_layers_for_hybrid_profile(self):
        layers = visual_layers_for_profile("hybrid_data_storytelling")
        self.assertEqual(set(layers), {"blender_3d", "svg_2d"})

    def test_get_profile_integration(self):
        info = get_profile_integration("cinematic_3d_explainer")
        self.assertEqual(info["profile_id"], "cinematic_3d_explainer")
        self.assertEqual(info["kind"], "3d")
        self.assertEqual(info["blender_engine"], "CYCLES")

    def test_list_all_profile_configs(self):
        configs = list_all_profile_configs()
        self.assertEqual(len(configs), 8)
        ids = {c["id"] for c in configs}
        self.assertEqual(ids, set(EXPECTED_PROFILE_IDS))


class HybridLayerRegressionTests(unittest.TestCase):
    def test_hybrid_profile_reports_both_layers(self):
        info = get_profile_integration("hybrid_data_storytelling")
        self.assertEqual(info["visual_layers"], ["blender_3d", "svg_2d"])

class StyleProfileFixtureTests(unittest.TestCase):
    """Tests style profile fixture files."""

    def test_all_profile_fixtures_exist(self):
        fixtures_dir = ROOT / "tests" / "fixtures" / "style_profiles"
        for pid in EXPECTED_PROFILE_IDS:
            fx = fixtures_dir / f"{pid}.json"
            self.assertTrue(fx.exists(), f"Missing fixture: {fx}")

    def test_all_profile_fixtures_are_valid_json(self):
        fixtures_dir = ROOT / "tests" / "fixtures" / "style_profiles"
        for pid in EXPECTED_PROFILE_IDS:
            fx = fixtures_dir / f"{pid}.json"
            data = json.loads(fx.read_text(encoding="utf-8"))
            self.assertEqual(data["id"], pid)
            self.assertTrue(data["valid"], f"Profile {pid} fixture should be valid")
            self.assertEqual(data["validation_errors"], [])

    def test_all_profiles_combined_fixture(self):
        fx = ROOT / "tests" / "fixtures" / "style_profiles" / "all_profiles.json"
        data = json.loads(fx.read_text(encoding="utf-8"))
        self.assertEqual(len(data), 8)
        for entry in data:
            self.assertTrue(entry["valid"], f"Profile {entry['id']} should be valid")


class StylePreviewAdapterTests(unittest.TestCase):
    def test_all_eight_styles_have_distinct_preview_signatures(self):
        frames = [build_style_preview_frame(profile_id, title='A < B') for profile_id in EXPECTED_PROFILE_IDS]
        self.assertEqual(8, len({frame.svg_content for frame in frames}))
        self.assertTrue(all(frame.width == 1920 and frame.height == 1080 for frame in frames))
        self.assertTrue(all('A &lt; B' in frame.svg_content for frame in frames))
        self.assertTrue(all('STYLE PREVIEW' in frame.svg_content for frame in frames))

    def test_preview_rejects_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            build_style_preview_frame(EXPECTED_PROFILE_IDS[0], width=8)

if __name__ == "__main__":
    unittest.main(verbosity=2)

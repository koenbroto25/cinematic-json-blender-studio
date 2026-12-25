"""Style profile definitions — P4.

Eight visual style profiles sharing common rendering infrastructure.
Each profile defines palette, materials, lighting, camera grammar, motion,
transitions, typography/graphic treatment, asset guidance and quality checks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class StyleProfile:
    """A visual style profile configuration."""

    id: str
    name: str
    priority: bool  # True for the two education profiles
    kind: str  # "3d", "2d", or "hybrid"
    palette: list[str]
    materials: list[str]
    lighting: str
    camera_grammar: str
    motion_principles: list[str]
    composition: str
    transitions: list[str]
    typography: str
    graphic_treatment: str
    asset_guidance: str
    quality_checks: list[str]
    blender_engine: str = "BLENDER_EEVEE"
    blender_samples: int = 64
    svg_font_family: str = "DejaVu Sans"
    svg_font_size: int = 56

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "priority": self.priority,
            "kind": self.kind,
            "palette": self.palette,
            "materials": self.materials,
            "lighting": self.lighting,
            "camera_grammar": self.camera_grammar,
            "motion_principles": self.motion_principles,
            "composition": self.composition,
            "transitions": self.transitions,
            "typography": self.typography,
            "graphic_treatment": self.graphic_treatment,
            "asset_guidance": self.asset_guidance,
            "quality_checks": self.quality_checks,
            "blender_engine": self.blender_engine,
            "blender_samples": self.blender_samples,
            "svg_font_family": self.svg_font_family,
            "svg_font_size": self.svg_font_size,
        }

    def validate(self) -> list[str]:
        """Validate profile configuration consistency."""
        errors: list[str] = []
        if not self.id:
            errors.append("Profile id is required")
        if not self.name:
            errors.append("Profile name is required")
        if self.kind not in ("3d", "2d", "hybrid"):
            errors.append(f"Invalid kind '{self.kind}': must be '3d', '2d', or 'hybrid'")
        if self.blender_engine not in ("BLENDER_EEVEE", "CYCLES"):
            errors.append(f"Invalid blender_engine '{self.blender_engine}'")
        if self.blender_samples < 1:
            errors.append("blender_samples must be >= 1")
        if self.svg_font_size < 1:
            errors.append("svg_font_size must be >= 1")
        if not self.palette:
            errors.append("At least one palette color is required")
        if not self.quality_checks:
            errors.append("At least one quality check is required")
        return errors


# --- Eight visual style profiles ---

STYLE_PROFILES: dict[str, StyleProfile] = {}

STYLE_PROFILES["cinematic_learning_world_3d"] = StyleProfile(
    id="cinematic_learning_world_3d",
    name="Cinematic Learning World (3D)",
    priority=True,
    kind="3d",
    palette=["#101827", "#22a6b3", "#ffffff", "#f5a623", "#7ed6df"],
    materials=["principled_bsdf", "emission", "diffuse"],
    lighting="three_point_key_fill_rim",
    camera_grammar="slow_dolly_smooth_pan",
    motion_principles=["ease_in_out", "secondary_motion", "anticipation"],
    composition="rule_of_thirds_centered_subject",
    transitions=["fade", "dissolve", "camera_cut"],
    typography="sans-serif_legible_safe_area",
    graphic_treatment="clean_overlays_minimal_chrome",
    asset_guidance="procedural_primitives_on_demand_assets",
    quality_checks=["frame_count", "alpha_channel", "exact_text_preservation", "color_parity"],
    blender_engine="BLENDER_EEVEE",
    blender_samples=64,
    svg_font_family="DejaVu Sans",
    svg_font_size=56,
)

STYLE_PROFILES["illustrated_learning_motion_2d"] = StyleProfile(
    id="illustrated_learning_motion_2d",
    name="Illustrated Learning Motion (2D)",
    priority=True,
    kind="2d",
    palette=["#ffffff", "#101827", "#22a6b3", "#f5a623", "#e74c3c"],
    materials=["flat_vector", "gradient_fill", "solid_stroke"],
    lighting="even_flat_no_shadows",
    camera_grammar="static_frame_pan_zoom",
    motion_principles=["ease_in_out", "squash_and_stretch", "secondary_motion"],
    composition="grid_based_safe_area",
    transitions=["slide", "wipe", "fade"],
    typography="clear_legible_display",
    graphic_treatment="diagrams_charts_labels_exact_text",
    asset_guidance="svg_vector_assets_inkscape_rasterization",
    quality_checks=["exact_text_preservation", "alpha_channel", "frame_count", "unicode_preservation"],
    blender_engine="BLENDER_EEVEE",
    blender_samples=32,
    svg_font_family="DejaVu Sans",
    svg_font_size=56,
)

STYLE_PROFILES["cinematic_3d_explainer"] = StyleProfile(
    id="cinematic_3d_explainer",
    name="Cinematic 3D Explainer",
    priority=False,
    kind="3d",
    palette=["#0a0a0a", "#ffffff", "#4a90e2", "#ff6b6b", "#4ecdc4"],
    materials=["metallic", "roughness", "subsurface_scattering"],
    lighting="cinematic_key_fill_back",
    camera_grammar="dolly_truck_arc_orbit",
    motion_principles=["ease_in_out", "slow_in_slow_out", "follow_through"],
    composition="depth_layers_rule_of_thirds",
    transitions=["fade_to_black", "dissolve", "camera_rack_focus"],
    typography="cinematic_display_legible",
    graphic_treatment="minimal_hud_clean_labels",
    asset_guidance="procedural_geometry_on_demand_models",
    quality_checks=["frame_count", "alpha_channel", "exact_text_preservation", "lighting_parity"],
    blender_engine="CYCLES",
    blender_samples=128,
    svg_font_family="DejaVu Sans",
    svg_font_size=48,
)

STYLE_PROFILES["hybrid_data_storytelling"] = StyleProfile(
    id="hybrid_data_storytelling",
    name="Hybrid Data Storytelling",
    priority=False,
    kind="hybrid",
    palette=["#ffffff", "#101827", "#22a6b3", "#f5a623", "#2ecc71"],
    materials=["principled_bsdf", "emission", "glass"],
    lighting="balanced_soft_key_fill",
    camera_grammar="static_3d_with_2d_overlay",
    motion_principles=["ease_in_out", "data_driven_motion", "secondary_motion"],
    composition="data_focused_centered",
    transitions=["slide", "fade", "wipe"],
    typography="data_legible_monospace_for_numbers",
    graphic_treatment="charts_graphs_data_overlays_exact_numbers",
    asset_guidance="svg_charts_procedural_3d_environments",
    quality_checks=["exact_text_preservation", "numeric_accuracy", "frame_count", "alpha_channel", "color_parity"],
    blender_engine="BLENDER_EEVEE",
    blender_samples=64,
    svg_font_family="DejaVu Sans",
    svg_font_size=56,
)

STYLE_PROFILES["surreal_digital_world"] = StyleProfile(
    id="surreal_digital_world",
    name="Surreal Digital World",
    priority=False,
    kind="3d",
    palette=["#000000", "#00ff00", "#ff00ff", "#00ffff", "#ffffff"],
    materials=["emission", "glassy", "neon"],
    lighting="volumetric_glow_practical",
    camera_grammar="fluid_camera_dynamic_angles",
    motion_principles=["exaggerated_motion", "morphing", "unexpected_transitions"],
    composition="abstract_asymmetrical",
    transitions=["morph", "glitch", "flash"],
    typography="glitchy_display_experimental",
    graphic_treatment="abstract_overlays_digital_artifacts",
    asset_guidance="procedural_abstract_geometry",
    quality_checks=["frame_count", "alpha_channel", "color_parity"],
    blender_engine="CYCLES",
    blender_samples=96,
    svg_font_family="DejaVu Sans",
    svg_font_size=48,
)

STYLE_PROFILES["editorial_kinetic_typography"] = StyleProfile(
    id="editorial_kinetic_typography",
    name="Editorial & Kinetic Typography",
    priority=False,
    kind="2d",
    palette=["#ffffff", "#000000", "#ff0000", "#0000ff", "#ffff00"],
    materials=["flat_fill", "solid_stroke"],
    lighting="even_flat_no_shadows",
    camera_grammar="static_frame_text_focused",
    motion_principles=["kinetic_typography", "ease_in_out", "rhythmic_motion"],
    composition="typography_centered_safe_area",
    transitions=["cut", "slide", "fade"],
    typography="expressive_kinetic_hierarchy",
    graphic_treatment="text_as_primary_visual_element",
    asset_guidance="svg_typography_vector_lettering",
    quality_checks=["exact_text_preservation", "unicode_preservation", "frame_count", "typography_legibility"],
    blender_engine="BLENDER_EEVEE",
    blender_samples=32,
    svg_font_family="DejaVu Sans",
    svg_font_size=72,
)

STYLE_PROFILES["playful_clay_tactile_3d"] = StyleProfile(
    id="playful_clay_tactile_3d",
    name="Playful Clay & Tactile 3D",
    priority=False,
    kind="3d",
    palette=["#ff6b6b", "#4ecdc4", "#45b7d1", "#f7fff7", "#ff9ff3"],
    materials=["clay", "subsurface_scattering", "roughness"],
    lighting="soft_diffused_key_fill",
    camera_grammar="gentle_orbit_soft_dolly",
    motion_principles=["squash_and_stretch", "bounce", "secondary_motion"],
    composition="centered_playful",
    transitions=["bounce", "morph", "soft_fade"],
    typography="rounded_riendly_legible",
    graphic_treatment="handcrafted_tactile_overlays",
    asset_guidance="procedural_clay_shapes_tactile_textures",
    quality_checks=["frame_count", "alpha_channel", "exact_text_preservation"],
    blender_engine="CYCLES",
    blender_samples=96,
    svg_font_family="DejaVu Sans",
    svg_font_size=56,
)

STYLE_PROFILES["voxel_stylized_game_world"] = StyleProfile(
    id="voxel_stylized_game_world",
    name="Voxel & Stylized Game World",
    priority=False,
    kind="3d",
    palette=["#ff0000", "#00ff00", "#0000ff", "#ffff00", "#ffffff"],
    materials=["voxel", "flat_shading", "emission"],
    lighting="blocky_uniform_no_shadows",
    camera_grammar="grid_aligned_orbit_pan",
    motion_principles=["snap_to_grid", "voxel_animation", "blocky_transitions"],
    composition="isometric_grid",
    transitions=["pixel_cut", "block_wipe", "snap"],
    typography="pixel_bitmap_legible",
    graphic_treatment="voxel_overlays_game_hud",
    asset_guidance="voxel_models_blocky_textures",
    quality_checks=["frame_count", "alpha_channel"],
    blender_engine="BLENDER_EEVEE",
    blender_samples=32,
    svg_font_family="DejaVu Sans",
    svg_font_size=48,
)


def get_profile(profile_id: str) -> StyleProfile:
    """Get a style profile by ID."""
    if profile_id not in STYLE_PROFILES:
        available = ", ".join(sorted(STYLE_PROFILES.keys()))
        raise KeyError(f"Unknown style profile '{profile_id}'. Available: {available}")
    return STYLE_PROFILES[profile_id]


def list_profiles() -> list[dict[str, Any]]:
    """List all style profiles as dicts."""
    return [p.to_dict() for p in STYLE_PROFILES.values()]


def list_priority_profiles() -> list[StyleProfile]:
    """List priority (education) profiles."""
    return [p for p in STYLE_PROFILES.values() if p.priority]


def validate_all_profiles() -> dict[str, list[str]]:
    """Validate all profiles. Returns dict of profile_id -> errors."""
    results: dict[str, list[str]] = {}
    for pid, profile in STYLE_PROFILES.items():
        errors = profile.validate()
        if errors:
            results[pid] = errors
    return results

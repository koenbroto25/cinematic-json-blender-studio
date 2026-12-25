"""Style profile validation — P4."""

from __future__ import annotations

from typing import Any

from .profiles import StyleProfile, STYLE_PROFILES, get_profile, list_profiles


def validate_profile(profile_id: str) -> list[str]:
    """Validate a single style profile configuration."""
    profile = get_profile(profile_id)
    return profile.validate()


def validate_all_profiles() -> dict[str, list[str]]:
    """Validate all style profiles. Returns dict of profile_id -> errors."""
    from .profiles import validate_all_profiles as _va
    return _va()


def is_profile_valid(profile_id: str) -> bool:
    """Check if a profile configuration is valid."""
    return len(validate_profile(profile_id)) == 0


def get_profile_integration(profile_id: str) -> dict[str, Any]:
    """Get rendering integration info for a profile."""
    profile = get_profile(profile_id)
    return {
        "profile_id": profile.id,
        "kind": profile.kind,
        "blender_engine": profile.blender_engine,
        "blender_samples": profile.blender_samples,
        "svg_font_family": profile.svg_font_family,
        "svg_font_size": profile.svg_font_size,
        "quality_checks": profile.quality_checks,
        "visual_layers": (
            (["blender_3d"] if profile.kind in ("3d", "hybrid") else [])
            + (["svg_2d"] if profile.kind in ("2d", "hybrid") else [])
        ),
    }

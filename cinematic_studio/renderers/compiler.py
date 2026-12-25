"""Compile approved Production JSON into a deterministic renderer-neutral plan.

The compiler is deliberately declarative: it emits data, never executes imported
Python, JavaScript, shell commands, or renderer snippets from a production file.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any

from cinematic_studio.core.schema import ProductionContract
from cinematic_studio.style.profiles import get_profile
from cinematic_studio.style.integration import visual_layers_for_profile


class CompileError(ValueError):
    """Raised when a Production JSON document cannot be compiled."""


@dataclass(frozen=True)
class RenderShot:
    id: str
    frame_start: int
    frame_end: int
    backends: tuple[str, ...]
    fact_labels: tuple[str, ...]


@dataclass(frozen=True)
class RenderScene:
    id: str
    frame_start: int
    frame_end: int
    shots: tuple[RenderShot, ...]


@dataclass(frozen=True)
class RenderPlan:
    schema_version: str
    project_id: str
    project_title: str
    style_id: str
    style_kind: str
    palette: tuple[str, ...]
    output: dict[str, Any]
    scenes: tuple[RenderScene, ...]
    source_hash: str
    approval: dict[str, bool]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compile_production(data: dict[str, Any], *, require_approval: bool = True) -> RenderPlan:
    """Validate and compile Production JSON into a stable render plan.

    Approval is mandatory by default. Set require_approval=False only for a
    non-rendering preview/inspection workflow.
    """
    if not isinstance(data, dict):
        raise CompileError("Production document must be a JSON object")
    validation = ProductionContract().validate(data)
    errors = validation["schema"] + validation["semantic"]
    if errors:
        raise CompileError("Production JSON invalid: " + "; ".join(errors))
    approval = data.get("approval", {})
    if require_approval:
        if approval.get("facts_approved") is not True:
            raise CompileError("Compilation blocked: facts_approved must be true")
        if approval.get("storyboard_approved") is not True:
            raise CompileError("Compilation blocked: storyboard_approved must be true")
        if data.get("audio") is not None and approval.get("audio_approved") is not True:
            raise CompileError("Compilation blocked: audio_approved must be true")

    direction = data.get("production_direction") or {}
    style_id = direction.get("style_id") or data.get("style_id")
    if not isinstance(style_id, str) or not style_id:
        # Production 1.0 fixtures may not carry a style; use the stable hybrid
        # default rather than guessing from arbitrary shot text.
        style_id = "hybrid_data_storytelling"
    try:
        profile = get_profile(style_id)
        profile_errors = profile.validate()
    except (KeyError, ValueError) as exc:
        raise CompileError(f"Unknown style profile: {style_id}") from exc
    if profile_errors:
        raise CompileError("Invalid style profile: " + "; ".join(profile_errors))

    facts = {item["id"]: item["display_string"] for item in data.get("facts", [])}
    scenes: list[RenderScene] = []
    for scene in data["scenes"]:
        shots: list[RenderShot] = []
        for shot in scene["shots"]:
            layers = tuple(shot["visual_layers"])
            backends: list[str] = []
            if "blender_3d" in layers:
                backends.append("blender")
            if "svg_2d" in layers:
                backends.append("svg")
            if "reference_image" in layers:
                backends.append("asset_compositor")
            if not backends:
                raise CompileError(f"Shot {shot['id']} has no renderable visual layer")
            labels = tuple(facts[fact_id] for fact_id in shot["fact_ids"])
            shots.append(RenderShot(
                id=shot["id"],
                frame_start=shot["frame_start"],
                frame_end=shot["frame_end"],
                backends=tuple(backends),
                fact_labels=labels,
            ))
        scenes.append(RenderScene(
            id=scene["id"],
            frame_start=scene["frame_start"],
            frame_end=scene["frame_end"],
            shots=tuple(shots),
        ))

    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return RenderPlan(
        schema_version=data["schema_version"],
        project_id=data["project"]["id"],
        project_title=data["project"]["title"],
        style_id=style_id,
        style_kind=profile.kind,
        palette=tuple(profile.palette),
        output=dict(data["output"]),
        scenes=tuple(scenes),
        source_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        approval={
            "facts_approved": approval.get("facts_approved") is True,
            "storyboard_approved": approval.get("storyboard_approved") is True,
            "audio_approved": approval.get("audio_approved") is True,
        },
    )

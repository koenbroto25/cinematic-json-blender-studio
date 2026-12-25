"""Timeline composition — W5.

2D/3D synchronization, layer ordering, transitions, duration validation.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .timebase import Timebase


@dataclass
class Shot:
    id: str
    frame_start: int
    frame_end: int
    visual_layers: list[str]
    fact_ids: list[str]

    @property
    def frame_count(self) -> int:
        return self.frame_end - self.frame_start + 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "frame_start": self.frame_start,
            "frame_end": self.frame_end,
            "visual_layers": self.visual_layers,
            "fact_ids": self.fact_ids,
        }


@dataclass
class Scene:
    id: str
    frame_start: int
    frame_end: int
    shots: list[Shot]

    @property
    def frame_count(self) -> int:
        return self.frame_end - self.frame_start + 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "frame_start": self.frame_start,
            "frame_end": self.frame_end,
            "shots": [s.to_dict() for s in self.shots],
        }


class Timeline:
    """Shared integer-frame timeline for scenes and shots."""

    def __init__(self, fps_num: int = 24, fps_den: int = 1):
        self.timebase = Timebase(fps_num, fps_den)
        self.scenes: list[Scene] = []
        self.frame_start = 0
        self.frame_end = -1

    def add_scene(self, scene: Scene) -> None:
        if self.scenes:
            last = self.scenes[-1]
            if scene.frame_start < last.frame_end + 1:
                raise ValueError(
                    f"Scene {scene.id} overlaps with previous scene {last.id}"
                )
        self.scenes.append(scene)
        if self.frame_end == -1 or scene.frame_end > self.frame_end:
            self.frame_end = scene.frame_end
        if self.frame_start == 0 and self.scenes:
            self.frame_start = min(s.frame_start for s in self.scenes)

    def validate(self) -> list[str]:
        errors: list[str] = []
        all_frames: set[int] = set()
        for scene in self.scenes:
            if scene.frame_start > scene.frame_end:
                errors.append(
                    f"Scene {scene.id}: frame_start > frame_end"
                )
            for shot in scene.shots:
                if shot.frame_start < scene.frame_start:
                    errors.append(
                        f"Shot {shot.id}: frame_start before scene start"
                    )
                if shot.frame_end > scene.frame_end:
                    errors.append(
                        f"Shot {shot.id}: frame_end after scene end"
                    )
                if shot.frame_start > shot.frame_end:
                    errors.append(
                        f"Shot {shot.id}: frame_start > frame_end"
                    )
                for f in range(shot.frame_start, shot.frame_end + 1):
                    if f in all_frames:
                        errors.append(f"Duplicate frame {f} across shots")
                    all_frames.add(f)
        return errors

    @property
    def total_frames(self) -> int:
        if self.frame_end == -1:
            return 0
        return self.frame_end - self.frame_start + 1

    def duration_seconds(self) -> float:
        return self.total_frames * self.timebase.frame_duration

    def to_dict(self) -> dict[str, Any]:
        return {
            "timebase": self.timebase.to_dict(),
            "frame_start": self.frame_start,
            "frame_end": self.frame_end,
            "total_frames": self.total_frames,
            "duration_seconds": self.duration_seconds(),
            "scenes": [s.to_dict() for s in self.scenes],
        }


class Composer:
    """Composes 2D and 3D layers on a shared timeline."""

    def __init__(self, timebase: Timebase):
        self.timebase = timebase

    def validate_sync(self, timeline: Timeline) -> list[str]:
        """Validate that all scenes/shots share the same timebase."""
        errors: list[str] = []
        if not timeline.timebase.matches(self.timebase):
            errors.append(
                f"Timeline timebase {timeline.timebase.to_dict()} "
                f"does not match composer timebase {self.timebase.to_dict()}"
            )
        errors.extend(timeline.validate())
        return errors

    def layer_plan(
        self, timeline: Timeline
    ) -> dict[str, list[dict[str, Any]]]:
        """Build per-frame layer plan from timeline."""
        plan: dict[str, list[dict[str, Any]]] = {}
        for scene in timeline.scenes:
            for shot in scene.shots:
                for frame in range(shot.frame_start, shot.frame_end + 1):
                    key = str(frame)
                    if key not in plan:
                        plan[key] = []
                    plan[key].append({
                        "scene_id": scene.id,
                        "shot_id": shot.id,
                        "frame": frame,
                        "layers": shot.visual_layers,
                        "fact_ids": shot.fact_ids,
                    })
        return plan

    def to_dict(self, timeline: Timeline) -> dict[str, Any]:
        return {
            "timebase": self.timebase.to_dict(),
            "total_frames": timeline.total_frames,
            "duration_seconds": timeline.duration_seconds(),
            "layer_plan": self.layer_plan(timeline),
        }

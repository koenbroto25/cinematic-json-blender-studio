"""Shared rational frame rate across all renderers — W5 Timeline."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class Timebase:
    fps_num: int
    fps_den: int

    @property
    def fps(self) -> float:
        return self.fps_num / self.fps_den

    @property
    def frame_duration(self) -> float:
        return self.fps_den / self.fps_num

    def matches(self, other: "Timebase") -> bool:
        return self.fps_num == other.fps_num and self.fps_den == other.fps_den

    def to_dict(self) -> dict[str, Any]:
        return {"fps_num": self.fps_num, "fps_den": self.fps_den}

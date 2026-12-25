"""Data models for the production contract."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Fact:
    id: str
    source_id: str
    source_locator: str
    display_string: str
    unit: str | None = None
    locale: str | None = None
    verification: str = "source_verified"

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "id": self.id,
            "source_id": self.source_id,
            "source_locator": self.source_locator,
            "display_string": self.display_string,
            "verification": self.verification,
        }
        if self.unit is not None:
            d["unit"] = self.unit
        if self.locale is not None:
            d["locale"] = self.locale
        return d


@dataclass
class Source:
    id: str
    kind: str
    sha256: str
    locator: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "id": self.id,
            "kind": self.kind,
            "sha256": self.sha256,
        }
        if self.locator is not None:
            d["locator"] = self.locator
        return d


@dataclass
class Asset:
    id: str
    source_id: str
    treatment: str  # preserve | reference | recreate
    path: str | None = None
    sha256: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "id": self.id,
            "source_id": self.source_id,
            "treatment": self.treatment,
        }
        if self.path is not None:
            d["path"] = self.path
        if self.sha256 is not None:
            d["sha256"] = self.sha256
        return d


@dataclass
class OutputSpec:
    width: int
    height: int
    fps_num: int
    fps_den: int
    frame_start: int
    frame_end: int
    color_space: str = "sRGB"
    display_transform: str = "AgX"
    alpha_mode: str = "straight"

    def to_dict(self) -> dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "fps_num": self.fps_num,
            "fps_den": self.fps_den,
            "frame_start": self.frame_start,
            "frame_end": self.frame_end,
            "color_space": self.color_space,
            "display_transform": self.display_transform,
            "alpha_mode": self.alpha_mode,
        }

    @property
    def total_frames(self) -> int:
        return self.frame_end - self.frame_start + 1

"""SRT parsing and timeline-preserving narration grouping."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SRTCue:
    start_ms: int
    end_ms: int
    text: str


@dataclass
class SRTGroup:
    start_ms: int
    end_ms: int
    text: str
    cue_count: int


_TIMESTAMP = re.compile(r"^(\d{1,2}):(\d{2}):(\d{2}),(\d{3})$")


def _timestamp_ms(value: str) -> int:
    match = _TIMESTAMP.fullmatch(value.strip())
    if not match:
        raise ValueError(f"Invalid SRT timestamp: {value}")
    hours, minutes, seconds, millis = map(int, match.groups())
    if minutes >= 60 or seconds >= 60:
        raise ValueError(f"Invalid SRT timestamp: {value}")
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + millis


def parse_srt(content: str) -> list[SRTCue]:
    if not content.strip():
        raise ValueError("SRT content must not be empty")
    cues = []
    for block in re.split(r"\n\s*\n", content.replace("\r", "").strip()):
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if index is None:
            continue
        match = re.match(r"^(\d{1,2}:\d{2}:\d{2},\d{3})\s+-->\s+(\d{1,2}:\d{2}:\d{2},\d{3})", lines[index])
        if not match:
            raise ValueError(f"Invalid SRT time range: {lines[index]}")
        start, end = _timestamp_ms(match.group(1)), _timestamp_ms(match.group(2))
        text = re.sub(r"<[^>]+>", "", " ".join(lines[index + 1:])).strip()
        if not text:
            continue
        if end <= start:
            raise ValueError("SRT cue end must be after cue start")
        cues.append(SRTCue(start, end, text))
    if not cues:
        raise ValueError("No timed subtitle cues found in SRT")
    cues.sort(key=lambda item: item.start_ms)
    return cues


def group_srt_cues(cues: list[SRTCue], pause_threshold_ms: int = 8000) -> list[SRTGroup]:
    groups: list[SRTGroup] = []
    for cue in cues:
        current = groups[-1] if groups else None
        if current is None or cue.start_ms - current.end_ms >= pause_threshold_ms:
            groups.append(SRTGroup(cue.start_ms, cue.end_ms, cue.text, 1))
        else:
            if cue.start_ms < current.end_ms:
                raise ValueError("Overlapping SRT cues cannot be merged into one narration segment")
            current.end_ms = cue.end_ms
            current.text += " " + cue.text
            current.cue_count += 1
    return groups

"""Semantic validator for Cinematic JSON Production Contract.
Validates constraints beyond JSON Schema Draft 2020-12:
- Duplicate IDs across sources, facts, assets, scenes, shots
- Reference ID resolution (fact_ids -> facts, source_id -> sources)
- Frame range nesting (shots within scenes, scenes within output)
- Unresolved facts blocking approval
- Timebase consistency

All comparisons are None-safe. Invalid input produces error messages,
never tracebacks.
"""
from __future__ import annotations

import json
import pathlib
import re
from typing import Any


class SemanticError(Exception):
    pass


def _sha256(value: str) -> bool:
    return bool(re.fullmatch(r"[a-f0-9]{64}", value or ""))


def _is_int(value: Any) -> bool:
    """Return True only for genuine integers (bools are excluded)."""
    return isinstance(value, int) and not isinstance(value, bool)


class SemanticValidator:
    def __init__(self, data: Any, schema: dict[str, Any] | None = None):
        if not isinstance(data, dict):
            raise TypeError("SemanticValidator expects a dict as input data")
        self.data = data
        self.schema = schema
        self.errors: list[str] = []

    def _error(self, msg: str) -> None:
        self.errors.append(msg)

    def _require(self, cond: bool, msg: str) -> None:
        if not cond:
            self._error(msg)

    def validate(self) -> list[str]:
        self.errors = []
        self._validate_top_level_structure()
        self._validate_ids_unique()
        self._validate_references()
        self._validate_frame_ranges()
        self._validate_approval_and_facts()
        self._validate_timebase()
        self._validate_audio()
        return self.errors

    def is_valid(self) -> bool:
        return len(self.validate()) == 0

    def _validate_top_level_structure(self) -> None:
        if not isinstance(self.data, dict):
            self._error("Input data is not a JSON object")
            return
        required = ["schema_version", "project", "output", "sources", "facts", "assets", "scenes", "provenance", "approval"]
        for key in required:
            self._require(key in self.data, f"Missing required top-level field: {key}")
        self._require(self.data.get("schema_version") == "1.0.0", "schema_version must be '1.0.0'")

    def _validate_ids_unique(self) -> None:
        # Sources
        source_ids = [s.get("id") for s in self.data.get("sources", []) if isinstance(s, dict)]
        self._require(len(source_ids) == len(set(source_ids)), f"Duplicate source IDs: {source_ids}")
        # Facts
        fact_ids = [f.get("id") for f in self.data.get("facts", []) if isinstance(f, dict)]
        self._require(len(fact_ids) == len(set(fact_ids)), f"Duplicate fact IDs: {fact_ids}")
        # Assets
        asset_ids = [a.get("id") for a in self.data.get("assets", []) if isinstance(a, dict)]
        self._require(len(asset_ids) == len(set(asset_ids)), f"Duplicate asset IDs: {asset_ids}")
        # Scenes
        scene_ids = [s.get("id") for s in self.data.get("scenes", []) if isinstance(s, dict)]
        self._require(len(scene_ids) == len(set(scene_ids)), f"Duplicate scene IDs: {scene_ids}")
        # Shots (global uniqueness)
        all_shot_ids: list[Any] = []
        for scene in self.data.get("scenes", []):
            if isinstance(scene, dict):
                for shot in scene.get("shots", []):
                    if isinstance(shot, dict):
                        all_shot_ids.append(shot.get("id"))
        self._require(len(all_shot_ids) == len(set(all_shot_ids)), f"Duplicate shot IDs: {all_shot_ids}")

    def _validate_references(self) -> None:
        sources = self.data.get("sources", [])
        facts = self.data.get("facts", [])
        source_ids = {s.get("id") for s in sources if isinstance(s, dict)}
        fact_ids = {f.get("id") for f in facts if isinstance(f, dict)}

        # Each fact must reference an existing source
        for fact in facts:
            if not isinstance(fact, dict):
                continue
            sid = fact.get("source_id")
            self._require(sid in source_ids, f"Fact '{fact.get('id')}' references unknown source_id '{sid}'")

        # Each shot's fact_ids must reference existing facts
        for scene in self.data.get("scenes", []):
            if not isinstance(scene, dict):
                continue
            for shot in scene.get("shots", []):
                if not isinstance(shot, dict):
                    continue
                for fid in shot.get("fact_ids", []):
                    self._require(fid in fact_ids, f"Shot '{shot.get('id')}' references unknown fact_id '{fid}'")

        # Each asset's source_id must reference an existing source (when asset has source_id)
        for asset in self.data.get("assets", []):
            if not isinstance(asset, dict):
                continue
            sid = asset.get("source_id")
            if sid is not None:
                self._require(sid in source_ids, f"Asset '{asset.get('id')}' references unknown source_id '{sid}'")

    def _validate_frame_ranges(self) -> None:
        output = self.data.get("output", {})
        if not isinstance(output, dict):
            self._error("Output is not a JSON object")
            return
        out_start = output.get("frame_start")
        out_end = output.get("frame_end")
        self._require(_is_int(out_start) and _is_int(out_end), "Output frame range must be integers")
        if _is_int(out_start) and _is_int(out_end):
            self._require(out_start <= out_end, f"Output frame_start ({out_start}) > frame_end ({out_end})")

        for scene in self.data.get("scenes", []):
            if not isinstance(scene, dict):
                continue
            s_start = scene.get("frame_start")
            s_end = scene.get("frame_end")
            self._require(_is_int(s_start) and _is_int(s_end), f"Scene '{scene.get('id')}' frame range must be integers")
            if _is_int(s_start) and _is_int(s_end):
                self._require(s_start <= s_end, f"Scene '{scene.get('id')}' frame_start ({s_start}) > frame_end ({s_end})")
                if _is_int(out_start) and _is_int(out_end):
                    self._require(s_start >= out_start, f"Scene '{scene.get('id')}' frame_start ({s_start}) < output frame_start ({out_start})")
                    self._require(s_end <= out_end, f"Scene '{scene.get('id')}' frame_end ({s_end}) > output frame_end ({out_end})")

            for shot in scene.get("shots", []):
                if not isinstance(shot, dict):
                    continue
                sh_start = shot.get("frame_start")
                sh_end = shot.get("frame_end")
                self._require(_is_int(sh_start) and _is_int(sh_end), f"Shot '{shot.get('id')}' frame range must be integers")
                if _is_int(sh_start) and _is_int(sh_end):
                    self._require(sh_start <= sh_end, f"Shot '{shot.get('id')}' frame_start ({sh_start}) > frame_end ({sh_end})")
                    if _is_int(s_start) and _is_int(s_end):
                        self._require(sh_start >= s_start, f"Shot '{shot.get('id')}' frame_start ({sh_start}) < scene frame_start ({s_start})")
                        self._require(sh_end <= s_end, f"Shot '{shot.get('id')}' frame_end ({sh_end}) > scene frame_end ({s_end})")

    def _validate_approval_and_facts(self) -> None:
        approval = self.data.get("approval", {})
        if not isinstance(approval, dict):
            return
        facts_approved = approval.get("facts_approved", False)
        storyboard_approved = approval.get("storyboard_approved", False)

        for fact in self.data.get("facts", []):
            if not isinstance(fact, dict):
                continue
            if fact.get("verification") == "unresolved":
                self._require(not facts_approved, f"Fact '{fact.get('id')}' is unresolved but facts_approved is true")
                self._require(not storyboard_approved, f"Fact '{fact.get('id')}' is unresolved but storyboard_approved is true")

    def _validate_audio(self) -> None:
        audio = self.data.get("audio")
        if audio is None:
            return
        if not isinstance(audio, dict):
            self._error("Audio must be an object")
            return
        output = self.data.get("output", {})
        start = output.get("frame_start") if isinstance(output, dict) else None
        end = output.get("frame_end") if isinstance(output, dict) else None
        asset_ids = {item.get("id") for item in self.data.get("assets", []) if isinstance(item, dict)}
        cue_ids: list[Any] = []
        for group in ("narration", "music_beds", "sound_effects"):
            for index, cue in enumerate(audio.get(group, [])):
                if not isinstance(cue, dict):
                    self._error(f"audio.{group}[{index}] must be an object")
                    continue
                cue_id = cue.get("id")
                if cue_id is not None:
                    cue_ids.append(cue_id)
                asset_id = cue.get("asset_id")
                self._require(asset_id in asset_ids, f"Audio cue '{cue_id}' references unknown asset_id '{asset_id}'")
                cue_start = cue.get("start_frame", cue.get("frame"))
                cue_end = cue.get("end_frame", cue.get("frame"))
                self._require(_is_int(cue_start) and _is_int(cue_end), f"Audio cue '{cue_id}' frame positions must be integers")
                if _is_int(cue_start) and _is_int(cue_end):
                    self._require(cue_start <= cue_end, f"Audio cue '{cue_id}' start frame exceeds end frame")
                    if _is_int(start) and _is_int(end):
                        self._require(cue_start >= start and cue_end <= end, f"Audio cue '{cue_id}' falls outside output frame range")
        self._require(len(cue_ids) == len(set(cue_ids)), "Duplicate audio cue IDs")
        approval = self.data.get("approval", {})
        audio_approved = approval.get("audio_approved", False) if isinstance(approval, dict) else False
        for group in ("narration", "music_beds", "sound_effects"):
            for cue in audio.get(group, []):
                if isinstance(cue, dict) and cue.get("approval_status") != "APPROVED":
                    self._require(not audio_approved, f"Audio cue '{cue.get('id')}' is not approved but audio_approved is true")

    def _validate_timebase(self) -> None:
        output = self.data.get("output", {})
        if not isinstance(output, dict):
            return
        fps_num = output.get("fps_num")
        fps_den = output.get("fps_den")
        self._require(_is_int(fps_num) and fps_num >= 1, f"fps_num must be integer >= 1, got {fps_num!r}")
        self._require(_is_int(fps_den) and fps_den >= 1, f"fps_den must be integer >= 1, got {fps_den!r}")
        out_start = output.get("frame_start")
        out_end = output.get("frame_end")
        if _is_int(out_start) and _is_int(out_end):
            total_frames = out_end - out_start + 1
            self._require(total_frames >= 1, f"Total frames must be >= 1, got {total_frames}")
        else:
            self._error("Cannot compute total_frames: output frame_start/frame_end are not integers")


def validate_file(path: str | pathlib.Path) -> list[str]:
    """Load and validate a JSON file. Handles missing files and malformed JSON."""
    p = pathlib.Path(path)
    if not p.exists():
        return [f"File not found: {p}"]
    try:
        raw = p.read_text(encoding="utf-8")
    except OSError as exc:
        return [f"Cannot read file {p}: {exc}"]
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return [f"Malformed JSON in {p}: {exc}"]
    if not isinstance(data, dict):
        return [f"Top-level JSON value is not an object in {p}"]
    return SemanticValidator(data).validate()


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "tests/fixtures/production-valid.json"
    errors = validate_file(target)
    if errors:
        print("SEMANTIC INVALID")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    print("SEMANTIC VALID")
    sys.exit(0)

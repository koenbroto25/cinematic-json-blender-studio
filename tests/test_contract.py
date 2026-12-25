import copy, json, pathlib, tempfile, unittest
from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parents[1]
from cinematic_studio.core.semantic import SemanticValidator, validate_file

SCHEMA = json.loads((ROOT / "schemas/production.schema.json").read_text(encoding="utf-8"))

FIXTURES = {
    "valid": json.loads((ROOT / "tests/fixtures/production-valid.json").read_text(encoding="utf-8")),
    "valid_minimal": json.loads((ROOT / "tests/fixtures/production-valid-minimal.json").read_text(encoding="utf-8")),
    "valid_complex": json.loads((ROOT / "tests/fixtures/production-valid-complex.json").read_text(encoding="utf-8")),
    "invalid_frame_range": json.loads((ROOT / "tests/fixtures/production-invalid-frame-range.json").read_text(encoding="utf-8")),
    "invalid_source_ref": json.loads((ROOT / "tests/fixtures/production-invalid-source-ref.json").read_text(encoding="utf-8")),
    "invalid_fact_ref": json.loads((ROOT / "tests/fixtures/production-invalid-fact-ref.json").read_text(encoding="utf-8")),
    "invalid_executable": json.loads((ROOT / "tests/fixtures/production-invalid-executable.json").read_text(encoding="utf-8")),
    "invalid_timebase": json.loads((ROOT / "tests/fixtures/production-invalid-timebase.json").read_text(encoding="utf-8")),
    "invalid_unresolved_fact": json.loads((ROOT / "tests/fixtures/production-invalid-unresolved-fact.json").read_text(encoding="utf-8")),
    "invalid_duplicate_id": json.loads((ROOT / "tests/fixtures/production-invalid-duplicate-id.json").read_text(encoding="utf-8")),
}

class ProductionContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Draft202012Validator.check_schema(SCHEMA)
        cls.validator = Draft202012Validator(SCHEMA)

    def test_fixture_is_valid(self):
        self.assertEqual([], list(self.validator.iter_errors(FIXTURES["valid"])))

    def test_invalid_fps_is_rejected(self):
        x = copy.deepcopy(FIXTURES["valid"])
        x["output"]["fps_den"] = 0
        self.assertTrue(list(self.validator.iter_errors(x)))

    def test_unknown_executable_field_is_rejected(self):
        x = copy.deepcopy(FIXTURES["valid"])
        x["execute_python"] = "print(1)"
        self.assertTrue(list(self.validator.iter_errors(x)))

    def test_exact_strings_round_trip(self):
        self.assertEqual(["Rp1.250.000", "12,75%", "0,005", "01/02/2026"],
                         [f["display_string"] for f in FIXTURES["valid"]["facts"]])

    def test_fact_references_resolve(self):
        ids = {f["id"] for f in FIXTURES["valid"]["facts"]}
        for scene in FIXTURES["valid"]["scenes"]:
            for shot in scene["shots"]:
                self.assertLessEqual(set(shot["fact_ids"]), ids)

    def test_frame_contract_is_360_frames_at_24fps(self):
        o = FIXTURES["valid"]["output"]
        self.assertEqual(360, o["frame_end"] - o["frame_start"] + 1)
        self.assertEqual((24, 1), (o["fps_num"], o["fps_den"]))

    def test_scene_and_shot_ranges_are_nested(self):
        for scene in FIXTURES["valid"]["scenes"]:
            self.assertLessEqual(scene["frame_start"], scene["frame_end"])
            for shot in scene["shots"]:
                self.assertLessEqual(scene["frame_start"], shot["frame_start"])
                self.assertLessEqual(shot["frame_start"], shot["frame_end"])
                self.assertLessEqual(shot["frame_end"], scene["frame_end"])

class SemanticValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Draft202012Validator.check_schema(SCHEMA)

    def test_valid_minimal_passes_semantic(self):
        v = SemanticValidator(FIXTURES["valid_minimal"])
        self.assertEqual([], v.validate())

    def test_valid_complex_passes_semantic(self):
        v = SemanticValidator(FIXTURES["valid_complex"])
        self.assertEqual([], v.validate())

    def test_valid_passes_semantic(self):
        v = SemanticValidator(FIXTURES["valid"])
        self.assertEqual([], v.validate())

    def test_invalid_frame_range_rejected(self):
        v = SemanticValidator(FIXTURES["invalid_frame_range"])
        self.assertTrue(v.validate())

    def test_invalid_source_ref_rejected(self):
        v = SemanticValidator(FIXTURES["invalid_source_ref"])
        errors = v.validate()
        self.assertTrue(any("unknown source_id" in e for e in errors))

    def test_invalid_fact_ref_rejected(self):
        v = SemanticValidator(FIXTURES["invalid_fact_ref"])
        errors = v.validate()
        self.assertTrue(any("unknown fact_id" in e for e in errors))

    def test_invalid_executable_rejected_by_schema(self):
        errors = list(self._schema_validator().iter_errors(FIXTURES["invalid_executable"]))
        self.assertTrue(errors)

    def _schema_validator(self):
        return Draft202012Validator(SCHEMA)

    def test_invalid_timebase_rejected(self):
        v = SemanticValidator(FIXTURES["invalid_timebase"])
        errors = v.validate()
        self.assertTrue(any("fps_den" in e for e in errors))

    def test_invalid_unresolved_fact_rejected(self):
        v = SemanticValidator(FIXTURES["invalid_unresolved_fact"])
        errors = v.validate()
        self.assertTrue(any("unresolved" in e for e in errors))

    def test_invalid_duplicate_id_rejected(self):
        v = SemanticValidator(FIXTURES["invalid_duplicate_id"])
        errors = v.validate()
        self.assertTrue(any("Duplicate fact IDs" in e for e in errors))

    def test_audio_contract_and_approval_gate(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        x["assets"] = [{"id": "narration-asset", "source_id": "src-001", "treatment": "preserve", "path": "assets/audio/narration.wav", "sha256": None}]
        x["audio"] = {
            "narration": [{"id": "narr-01", "text": "Exact approved script.", "voice_id": "en_US_voice", "language": "en-US", "start_frame": 0, "end_frame": 23, "asset_id": "narration-asset", "approval_status": "NOT_APPROVED"}],
            "music_beds": [], "sound_effects": [],
            "mix": {"sample_rate": 48000, "channels": 2, "loudness_target_lufs": -16, "true_peak_limit_dbtp": -1}
        }
        self.assertEqual([], list(Draft202012Validator(SCHEMA).iter_errors(x)))
        self.assertEqual([], SemanticValidator(x).validate())
        x["approval"]["audio_approved"] = True
        errors = SemanticValidator(x).validate()
        self.assertTrue(any("not approved" in error for error in errors))

    def test_audio_cue_must_resolve_asset_and_stay_inside_output(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        x["audio"] = {
            "narration": [{"id": "narr-01", "text": "Script", "voice_id": "voice", "language": "id-ID", "start_frame": 0, "end_frame": 24, "asset_id": "missing", "approval_status": "NOT_APPROVED"}],
            "music_beds": [], "sound_effects": [],
            "mix": {"sample_rate": 48000, "channels": 2, "loudness_target_lufs": -16, "true_peak_limit_dbtp": -1}
        }
        errors = SemanticValidator(x).validate()
        self.assertTrue(any("unknown asset_id" in error for error in errors))
        self.assertTrue(any("outside output frame range" in error for error in errors))

    def test_duplicate_scene_id_rejected(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        x["scenes"].append(copy.deepcopy(x["scenes"][0]))
        v = SemanticValidator(x)
        errors = v.validate()
        self.assertTrue(any("Duplicate scene IDs" in e for e in errors))

    def test_shot_outside_scene_rejected(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        x["scenes"][0]["shots"][0]["frame_start"] = 999
        x["scenes"][0]["shots"][0]["frame_end"] = 1000
        v = SemanticValidator(x)
        errors = v.validate()
        self.assertTrue(errors)

    # --- Provider response regression tests ---

    def test_provider1_response_is_valid(self):
        """Provider 1 response must be SEMANTIC VALID."""
        p1 = pathlib.Path(ROOT / "docs/evidence/llm-responses/provider-1-response.json")
        errors = validate_file(p1)
        self.assertEqual([], errors, f"Provider 1 should be valid, got: {errors}")

    def test_provider2_response_is_invalid(self):
        """Provider 2 response must be SEMANTIC INVALID (scene missing frame range)."""
        p2 = pathlib.Path(ROOT / "docs/evidence/llm-responses/provider-2-response.json")
        errors = validate_file(p2)
        self.assertTrue(errors, "Provider 2 should be invalid")
        self.assertTrue(any("frame range must be integers" in e for e in errors))

    # --- Missing frame range fields ---

    def test_scene_missing_frame_start(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        del x["scenes"][0]["frame_start"]
        v = SemanticValidator(x)
        errors = v.validate()
        self.assertTrue(any("frame range must be integers" in e for e in errors))

    def test_scene_missing_frame_end(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        del x["scenes"][0]["frame_end"]
        v = SemanticValidator(x)
        errors = v.validate()
        self.assertTrue(any("frame range must be integers" in e for e in errors))

    def test_shot_missing_frame_start(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        del x["scenes"][0]["shots"][0]["frame_start"]
        v = SemanticValidator(x)
        errors = v.validate()
        self.assertTrue(any("frame range must be integers" in e for e in errors))

    def test_shot_missing_frame_end(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        del x["scenes"][0]["shots"][0]["frame_end"]
        v = SemanticValidator(x)
        errors = v.validate()
        self.assertTrue(any("frame range must be integers" in e for e in errors))

    # --- Output frame range issues ---

    def test_output_missing_frame_start(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        del x["output"]["frame_start"]
        v = SemanticValidator(x)
        errors = v.validate()
        self.assertTrue(any("frame range must be integers" in e for e in errors))

    def test_output_missing_frame_end(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        del x["output"]["frame_end"]
        v = SemanticValidator(x)
        errors = v.validate()
        self.assertTrue(any("frame range must be integers" in e for e in errors))

    def test_frame_range_as_string(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        x["output"]["frame_start"] = "0"
        x["output"]["frame_end"] = "23"
        v = SemanticValidator(x)
        errors = v.validate()
        self.assertTrue(any("frame range must be integers" in e for e in errors))

    def test_output_valid_frame_range_passes(self):
        x = copy.deepcopy(FIXTURES["valid_minimal"])
        x["output"]["frame_start"] = 0
        x["output"]["frame_end"] = 23
        v = SemanticValidator(x)
        errors = v.validate()
        self.assertEqual([], errors, f"Valid output frame range should pass, got: {errors}")

    # --- File and JSON error handling ---

    def test_malformed_json_handled(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("{ not valid json ")
            tmp = f.name
        try:
            errors = validate_file(tmp)
            self.assertTrue(any("Malformed JSON" in e for e in errors))
        finally:
            pathlib.Path(tmp).unlink(missing_ok=True)

    def test_file_not_found_handled(self):
        errors = validate_file(pathlib.Path(ROOT / "docs/evidence/llm-responses/nonexistent.json"))
        self.assertTrue(any("File not found" in e for e in errors))

    # --- Existing rules still enforced ---

    def test_duplicate_ids_still_detected(self):
        v = SemanticValidator(FIXTURES["invalid_duplicate_id"])
        errors = v.validate()
        self.assertTrue(any("Duplicate fact IDs" in e for e in errors))

    def test_unknown_references_still_detected(self):
        v = SemanticValidator(FIXTURES["invalid_source_ref"])
        errors = v.validate()
        self.assertTrue(any("unknown source_id" in e for e in errors))

    def test_unresolved_fact_blocks_approval(self):
        v = SemanticValidator(FIXTURES["invalid_unresolved_fact"])
        errors = v.validate()
        self.assertTrue(any("unresolved" in e for e in errors))

    def test_invalid_timebase_still_detected(self):
        v = SemanticValidator(FIXTURES["invalid_timebase"])
        errors = v.validate()
        self.assertTrue(any("fps_den" in e for e in errors))


if __name__ == "__main__":
    unittest.main(verbosity=2)

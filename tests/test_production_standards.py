from __future__ import annotations

import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from cinematic_studio.cli.main import cmd_compose_layered_prompt

from cinematic_studio.ai.standards import (
    StandardsError,
    compose_standard_layers,
    load_standards,
    load_task_contracts,
    get_task_contract,
    load_task_schema,
    render_standard_layers,
)


TASK = {"id": "VISUAL_TREATMENT", "version": "1.0.0", "schema_id": "visual-treatment-v1"}


class ProductionStandardsTests(unittest.TestCase):
    def test_versioned_visual_task_registry_has_seven_unique_contracts(self):
        registry = load_task_contracts()
        self.assertEqual("1.0.0", registry["version"])
        self.assertEqual(7, len(registry["tasks"]))
        self.assertEqual(7, len({item["id"] for item in registry["tasks"]}))
        for task in registry["tasks"]:
            self.assertTrue(task["allowed_inputs"])
            self.assertTrue(task["prohibited_outputs"])
            self.assertTrue(task["schema_id"])
            self.assertTrue(task["provenance_rules"])
            self.assertTrue(task["semantic_checks"])
            self.assertTrue(task["acceptance_rubric"])

    def test_task_contract_lookup_is_versioned_and_fails_closed(self):
        contract = get_task_contract("SCENE_SPECIFICATION", "1.0.0")
        self.assertEqual("scene-specification.v1", contract["schema_id"])
        with self.assertRaises(StandardsError):
            get_task_contract("SCENE_SPECIFICATION", "9.9.9")
        with self.assertRaises(StandardsError):
            get_task_contract("UNKNOWN_TASK")

    def test_all_registered_tasks_have_valid_dedicated_output_schemas(self):
        from jsonschema import Draft202012Validator

        for task in load_task_contracts()["tasks"]:
            schema = load_task_schema(task["id"], task["version"])
            Draft202012Validator.check_schema(schema)
            self.assertEqual(task["schema_id"], schema["$id"])
            self.assertFalse(schema.get("additionalProperties", True))

    def test_task_schema_lookup_rejects_unknown_task(self):
        with self.assertRaises(StandardsError):
            load_task_schema("NOT_A_TASK")

    def test_voice_standards_are_an_explicit_versioned_prompt_layer(self):
        from cinematic_studio.ai.standards import load_voice_standards
        voice = load_voice_standards()
        self.assertEqual("gemini", voice["provider"])
        self.assertEqual(2, len(voice["models"]))
        self.assertEqual(30, len(voice["voices"]))
        self.assertEqual(152, voice["credential_slots"]["maximum"])
        packet = compose_standard_layers(
            production_type="cinematic_3d", style_id="cinematic_learning_world_3d",
            format_id="landscape_1080p_24", task_contract=TASK,
        )
        layer = next(item for item in packet["layers"] if item["layer"] == "voice_standards")
        self.assertEqual(30, len(layer["content"]["voices"]))
        self.assertIn("NO_AUTOMATIC_CREDENTIAL_FALLBACK", layer["content"]["quota_policy"])

    def test_audio_standards_define_timeline_and_secret_handling_policy(self):
        from cinematic_studio.ai.standards import load_audio_standards
        audio = load_audio_standards()
        self.assertEqual(2, len(audio["model_ids"]))
        self.assertEqual(30, audio["voice_count"])
        self.assertTrue(audio["voiceover"]["preserve_long_silences"])
        self.assertTrue(audio["voiceover"]["never_truncate_source_words"])
        self.assertFalse(audio["credentials"]["values_may_be_logged"])
        self.assertFalse(audio["credentials"]["values_may_be_committed"])
        packet = compose_standard_layers(
            production_type="cinematic_3d", style_id="cinematic_learning_world_3d",
            format_id="landscape_1080p_24", task_contract=TASK,
        )
        layer = next(item for item in packet["layers"] if item["layer"] == "audio_standards")
        self.assertTrue(layer["content"]["mix"]["human_listening_approval_required"])

    def test_registry_has_eight_unique_styles(self):
        styles = load_standards()["styles"]["profiles"]
        self.assertEqual(len(styles), 8)
        self.assertEqual(len({item["id"] for item in styles}), 8)

    def test_all_styles_have_required_prompt_fields(self):
        for style in load_standards()["styles"]["profiles"]:
            self.assertTrue(style["visual_direction"])
            self.assertTrue(style["required_checks"])
            self.assertTrue(style["negative_constraints"])

    def test_all_output_formats_have_valid_dimensions_and_timebase(self):
        for item in load_standards()["formats"]["formats"]:
            self.assertGreater(item["width"], 0)
            self.assertGreater(item["height"], 0)
            self.assertGreater(item["fps_num"], 0)
            self.assertGreater(item["fps_den"], 0)

    def test_all_declared_compatible_style_type_pairs_compose(self):
        standards = load_standards()
        for ptype in standards["production_types"]["types"]:
            for style in standards["styles"]["profiles"]:
                if style["kind"] in ptype["compatible_style_kinds"]:
                    packet = compose_standard_layers(
                        production_type=ptype["id"], style_id=style["id"],
                        format_id="landscape_1080p_24", task_contract=TASK,
                    )
                    self.assertEqual(len(packet["layers"]), 9)

    def test_every_style_is_composed_for_every_output_format(self):
        standards = load_standards()
        type_by_kind = {"3d": "cinematic_3d", "2d": "illustrated_2d", "hybrid": "hybrid_2d_3d"}
        for style in standards["styles"]["profiles"]:
            for output_format in standards["formats"]["formats"]:
                packet = compose_standard_layers(
                    production_type=type_by_kind[style["kind"]],
                    style_id=style["id"],
                    format_id=output_format["id"],
                    task_contract=TASK,
                )
                self.assertEqual(style["id"], packet["style_id"])
                self.assertEqual(output_format["id"], packet["format_id"])
                self.assertEqual(9, len(packet["layers"]))

    def test_incompatible_pair_fails_closed(self):
        with self.assertRaises(StandardsError):
            compose_standard_layers(
                production_type="cinematic_3d",
                style_id="illustrated_learning_motion_2d",
                format_id="landscape_1080p_24",
                task_contract=TASK,
            )

    def test_missing_task_contract_fails_closed(self):
        with self.assertRaises(StandardsError):
            compose_standard_layers(
                production_type="cinematic_3d",
                style_id="cinematic_learning_world_3d",
                format_id="landscape_1080p_24",
                task_contract={},
            )

    def test_hash_covers_context_and_revision_rubric(self):
        base = dict(
            production_type="cinematic_3d",
            style_id="cinematic_learning_world_3d",
            format_id="landscape_1080p_24",
            task_contract=TASK,
        )
        first = compose_standard_layers(**base, approved_context={"brief": "A"})
        second = compose_standard_layers(**base, approved_context={"brief": "B"})
        self.assertNotEqual(first["prompt_layers_sha256"], second["prompt_layers_sha256"])

    def test_cli_writes_layered_prompt_and_auditable_packet(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            contract = root / "task.json"
            context = root / "context.json"
            references = root / "references.json"
            output = root / "prompt.txt"
            packet_output = root / "packet.json"
            contract.write_text(json.dumps(TASK), encoding="utf-8")
            context.write_text(json.dumps({"brief": "source-approved"}), encoding="utf-8")
            references.write_text(json.dumps(["source-1"]), encoding="utf-8")
            result = cmd_compose_layered_prompt(Namespace(
                production_type="cinematic_3d",
                style="cinematic_learning_world_3d",
                format="landscape_1080p_24",
                task_contract=str(contract),
                task_id=None,
                task_version=None,
                context=str(context),
                references=str(references),
                output=str(output),
                packet_output=str(packet_output),
            ))
            self.assertEqual(0, result)
            prompt_text = output.read_text(encoding="utf-8")
            packet = json.loads(packet_output.read_text(encoding="utf-8"))
            self.assertIn("universal_constitution", prompt_text)
            self.assertIn("source-approved", prompt_text)
            self.assertEqual("source-1", packet["layers"][7]["content"][0])
            self.assertTrue(packet["approval_required"])

    def test_cli_uses_registered_task_contract_without_custom_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "registered-prompt.txt"
            result = cmd_compose_layered_prompt(Namespace(
                production_type="cinematic_3d",
                style="cinematic_learning_world_3d",
                format="landscape_1080p_24",
                task_contract=None,
                task_id="SCENE_SPECIFICATION",
                task_version="1.0.0",
                context=None,
                references=None,
                output=str(output),
                packet_output=None,
            ))
            self.assertEqual(0, result)
            rendered = output.read_text(encoding="utf-8")
            self.assertIn("scene-specification.v1", rendered)
            self.assertIn("output_schema", rendered)
            self.assertIn("duration_frames", rendered)

    def test_prompt_render_discloses_layers_and_approval(self):
        packet = compose_standard_layers(
            production_type="cinematic_3d",
            style_id="cinematic_learning_world_3d",
            format_id="landscape_1080p_24",
            task_contract=TASK,
        )
        rendered = render_standard_layers(packet)
        self.assertIn("universal_constitution", rendered)
        self.assertIn("Kilo Code in VS Code", rendered)
        self.assertIn("explicit human review", rendered)


if __name__ == "__main__":
    unittest.main()

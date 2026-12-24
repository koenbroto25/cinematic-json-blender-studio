import copy, json, pathlib, unittest
from jsonschema import Draft202012Validator
ROOT=pathlib.Path(__file__).resolve().parents[1]
SCHEMA=json.loads((ROOT/"schemas/production.schema.json").read_text(encoding="utf-8"))
FIXTURE=json.loads((ROOT/"tests/fixtures/production-valid.json").read_text(encoding="utf-8"))
class ProductionContractTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  Draft202012Validator.check_schema(SCHEMA)
  cls.validator=Draft202012Validator(SCHEMA)
 def test_fixture_is_valid(self): self.assertEqual([],list(self.validator.iter_errors(FIXTURE)))
 def test_invalid_fps_is_rejected(self):
  x=copy.deepcopy(FIXTURE); x["output"]["fps_den"]=0
  self.assertTrue(list(self.validator.iter_errors(x)))
 def test_unknown_executable_field_is_rejected(self):
  x=copy.deepcopy(FIXTURE); x["execute_python"]="print(1)"
  self.assertTrue(list(self.validator.iter_errors(x)))
 def test_exact_strings_round_trip(self):
  self.assertEqual(["Rp1.250.000","12,75%","0,005","01/02/2026"],[f["display_string"] for f in FIXTURE["facts"]])
 def test_fact_references_resolve(self):
  ids={f["id"] for f in FIXTURE["facts"]}
  for scene in FIXTURE["scenes"]:
   for shot in scene["shots"]: self.assertLessEqual(set(shot["fact_ids"]),ids)
 def test_frame_contract_is_360_frames_at_24fps(self):
  o=FIXTURE["output"]; self.assertEqual(360,o["frame_end"]-o["frame_start"]+1); self.assertEqual((24,1),(o["fps_num"],o["fps_den"]))
 def test_scene_and_shot_ranges_are_nested(self):
  for scene in FIXTURE["scenes"]:
   self.assertLessEqual(scene["frame_start"],scene["frame_end"])
   for shot in scene["shots"]:
    self.assertLessEqual(scene["frame_start"],shot["frame_start"]); self.assertLessEqual(shot["frame_start"],shot["frame_end"]); self.assertLessEqual(shot["frame_end"],scene["frame_end"])
if __name__=="__main__": unittest.main(verbosity=2)

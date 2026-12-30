import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from plan_batch import plan, ROOT

TEMPLATE = json.loads((ROOT / "templates/batch-v1.json").read_text())

class BatchPlanTest(unittest.TestCase):
    def test_four_routes_and_distinct_motion(self):
        p = plan(TEMPLATE)
        self.assertEqual(p["job_count"], 4)
        self.assertEqual(p["status"], "plan_only_no_models_generated")
        jobs = {j["subject"]: j for j in p["jobs"]}
        self.assertEqual(len({j["work_directory"] for j in jobs.values()}), 4)
        self.assertIn("walk", jobs["human"]["motion_cases"])
        self.assertIn("open", jobs["object"]["motion_cases"])
        self.assertIn("rigid_part_hierarchy_and_pose_extrema", jobs["robot"]["review_gates"])
        self.assertIn("species_specific_timing", jobs["animal"]["review_gates"])
        self.assertNotIn("human", jobs["robot"]["skill"])
        self.assertTrue(all((ROOT / j["skill"]).is_file() for j in jobs.values()))

    def test_static_skips_rig_and_motion(self):
        b = copy.deepcopy(TEMPLATE)
        b["jobs"] = [b["jobs"][1]]
        j = b["jobs"][0]
        j.update(delivery="static", motion_profile="none")
        p = plan(b)["jobs"][0]
        self.assertEqual(p["motion_cases"], [])
        self.assertNotIn("motion_preview", p["expected_artifacts"])
        self.assertNotIn("rig_and_motion", p["stages"])

    def test_reject_unsafe_and_duplicate_ids(self):
        for jid in ("../model", "/tmp/model", "Human", "human-demo"):
            b = copy.deepcopy(TEMPLATE); b["jobs"][1]["id"] = jid
            with self.subTest(jid=jid), self.assertRaises(ValueError):
                plan(b)

    def test_reject_wrong_motion_profile(self):
        b = copy.deepcopy(TEMPLATE); b["jobs"][3]["motion_profile"] = "humanoid"
        with self.assertRaises(ValueError):
            plan(b)

    def test_reject_nonhumanoid_vrm(self):
        b = copy.deepcopy(TEMPLATE); b["jobs"][3]["format"] = "vrm"
        with self.assertRaises(ValueError):
            plan(b)

    def test_scope_edit_requires_source(self):
        b = copy.deepcopy(TEMPLATE); b["jobs"][0]["operation"] = "material"
        with self.assertRaises(ValueError):
            plan(b)
        b["jobs"][0]["source"] = "approved-source-reference"
        job = plan(b)["jobs"][0]
        self.assertNotIn("model", job["stages"])
        self.assertIn("preserve_geometry_and_edit_materials", job["stages"])

    def test_budget_and_unknown_fields(self):
        for key, value in (("max_iterations", 0), ("max_iterations", True), ("auto_publish", True)):
            b = copy.deepcopy(TEMPLATE); b["jobs"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                plan(b)

    def test_cli_refuses_overwrite_and_is_deterministic(self):
        with tempfile.TemporaryDirectory() as t:
            output = Path(t) / "plan.json"
            cmd = [sys.executable, str(ROOT / "scripts/plan_batch.py"), str(ROOT / "templates/batch-v1.json"), "--output", str(output)]
            first = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(first.returncode, 0)
            before = output.read_bytes()
            self.assertEqual(json.loads(before), plan(TEMPLATE))
            second = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(second.returncode, 2)
            self.assertEqual(output.read_bytes(), before)

if __name__ == "__main__":
    unittest.main()

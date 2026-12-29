import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import test_web_quality_pipeline as fixtures
from scripts.web_quality_pipeline import validate_gate

try:
    from jsonschema import Draft202012Validator
except ImportError:
    Draft202012Validator = None


class MilestoneGateContractTests(unittest.TestCase):
    def test_gate_evidence_and_pass_grade(self):
        path = ROOT / ".agents/skills/test-automation-engineer/resources/milestone_gate.schema.json"
        schema = json.loads(path.read_text(encoding="utf-8"))
        check = {"command": "npm test", "exit_code": 0, "evidence": "42 passed"}
        hold = {"schema_version": "1.0.0", "commit_sha": "abcdef1", "verdict": "HOLD", "checks": [check]}
        grade = fixtures.GateTests()._passing_grade()
        passed = dict(hold, verdict="PASS", role_id="frontend_engineer", grading_report=grade)
        cases = [
            (hold, True),
            (passed, True),
            (dict(passed, checks=[dict(check, name="suite", passed=True)]), True),
            (dict(hold, verdict="FAIL", checks=[dict(check, id="suite", exit_code=1, passed=False)]), True),
            (dict(hold, verdict="PASS"), False),
            (dict(passed, grading_report={}), False),
            (dict(passed, grading_report="pass"), False),
            (dict(passed, checks=[check, dict(check, exit_code=1)]), False),
            (dict(hold, checks=[]), False),
            (dict(hold, checks=[dict(check, command=" ")]), False),
            (dict(hold, checks=[dict(check, evidence="\t")]), False),
        ]
        for key in check:
            cases.append((dict(hold, checks=[{k: v for k, v in check.items() if k != key}]), False))
        for gate, valid in cases:
            with self.subTest(gate=gate):
                errors = validate_gate(gate, pass_threshold=8.5)
                self.assertEqual(not errors, valid, errors)
                if Draft202012Validator:
                    self.assertEqual(Draft202012Validator(schema).is_valid(gate), valid)
        item = schema["properties"]["checks"]["items"]
        self.assertCountEqual(item["required"], check)
        self.assertTrue(set(check) <= item["properties"].keys())
        self.assertNotIn("anyOf", item)
        self.assertEqual(schema["properties"]["grading_report"]["type"], "object")
        self.assertIn("grading_report", schema["then"]["required"])
        self.assertFalse(item["additionalProperties"])
        self.assertFalse(schema["additionalProperties"])

from __future__ import annotations

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import grading_rubric as gr


def _grade(score: float = 9.25) -> dict:
    return {
        "schema_version": gr.SCHEMA_VERSION, "grading_id": "core-grade", "domain": "engineering_code",
        "artifact_paths": ["src/core.py"], "commit_sha": "a" * 40,
        "author_role": "developer", "reviewer_role": "qa_lead",
        "author_model": "gemini-test", "reviewer_model": "claude-test",
        "raw_score": score, "gaps_to_10": [] if score >= 10 else ["Cover interrupted writes on restart"],
        "rationale": "Tests cover data recovery and verify the file format.",
        "market_benchmark_parity_proof": "All recovery scenarios preserve each original file and its timestamps.",
        "evidence": [
            {"type": "oracle", "ref": "test_recovery.py", "verified": True},
            {"type": "code_review", "ref": "review/core.diff", "verified": True},
        ],
    }


class GradingBoundaryTests(unittest.TestCase):
    def test_unrounded_decisions(self) -> None:
        for score, bar, action in (
            (4.999, 8.5, "DISCARD"), (8.499, 8.5, "ITERATE"), (8.5, 8.5, "ACCEPT"),
            (8.999, 9, "ITERATE"), (9, 9.001, "ITERATE"), (9.999, 10, "ITERATE"), (10, 10, "ACCEPT"),
        ):
            with self.subTest(score=score, bar=bar):
                result = gr.evaluate_grading_report(_grade(score), pass_threshold=bar)
                self.assertEqual((result["action"], result["final_score"]), (action, score))
        for score, prev, bar in ((10.004, None, 9), (-0.001, None, 9), (9, 10.001, 9),
                                 (9, None, 8.499), (9, None, 10.001), (10**400, None, 9)):
            with self.subTest(score=score, prev=prev, bar=bar):
                result = gr.evaluate_grading_report(dict(_grade(score), previous_score=prev), pass_threshold=bar)
                self.assertEqual(result["action"], "REJECT")
        for score, valid in ((8.199, True), (8.2, False)):
            result = gr.evaluate_grading_report(dict(_grade(score), previous_score=5.2))
            self.assertEqual(result["valid"], valid)

    def test_cap_preserves_precision(self) -> None:
        for cap, action in ((4.999, "DISCARD"), (9.999, "ITERATE"), (10, "ACCEPT")):
            with self.subTest(cap=cap):
                qa = {"ok": True, "pass": True, "full_qa_verified": True, "hard_cap_defects": [], "max_market_score_cap": cap}
                audit = gr.audit_blender_qa_payload(qa)
                self.assertEqual((audit["action"], audit["max_allowed_score"]), (action, cap))

    def test_qa_errors_and_skipped_checks(self) -> None:
        for legacy in (True, False):
            qa = {"ok": True, "pass": True}
            if not legacy:
                qa.update(full_qa_verified=True, hard_cap_defects=[])
            self.assertEqual(gr.audit_blender_qa_payload(qa, legacy=legacy)["action"], "ACCEPT")
            for bad in ("missing texture", {}, None):
                with self.subTest(legacy=legacy, errors=bad):
                    report = dict(qa, errors=bad)
                    result = gr.audit_blender_qa_payload(report, legacy=legacy)
                    self.assertEqual(result["action"], "REJECT")
                    self.assertIn("errors", str(result["errors"]))
                    self.assertIn("unverified_evidence", gr.map_blender_qa_to_defect_flags(report, legacy=legacy))
            for fields in ({"skipped_checks": ["uv"]}, {"errors": ["missing texture"]}, {"floating": [1]}, {"zfighting": [1]}):
                self.assertEqual(gr.audit_blender_qa_payload({**qa, **fields}, legacy=legacy)["action"], "DISCARD")

    def test_malformed_severity_rejected(self) -> None:
        for severity in ([], {}, "undefined"):
            with self.subTest(severity=severity):
                result = gr.evaluate_grading_report(dict(_grade(), defects=[{"severity": severity}]))
                self.assertEqual(result["action"], "REJECT")
                self.assertIn("severity", str(result["errors"]))
        self.assertTrue(gr.evaluate_grading_report(dict(_grade(), defects=[{}]))["valid"])
        defect = {"severity": "critical", "flag": "dead_or_redundant_code"}
        self.assertEqual(gr.evaluate_grading_report(dict(_grade(), defects=[defect]))["final_score"], 2.9)


if __name__ == "__main__":
    unittest.main()

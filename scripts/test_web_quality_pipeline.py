import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import web_quality_pipeline as wq

GOOD_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="A product landing page that explains the offer clearly and quickly.">
<link rel="canonical" href="https://example.com/">
<title>Product</title>
</head>
<body>
<header><a href="/"><img src="logo.svg" alt="Product home" width="40" height="40"></a></header>
<main>
<h1>Ship faster</h1>
<h2>Features</h2>
<form><label for="email">Email</label><input id="email" type="email" autocomplete="email"><button type="submit">Join</button></form>
<a href="https://example.org" target="_blank" rel="noopener noreferrer">Docs</a>
</main>
</body>
</html>
"""


class AuditHtmlTests(unittest.TestCase):
    def test_clean_page_has_no_findings(self) -> None:
        self.assertEqual([f.as_dict() for f in wq.audit_html_text(GOOD_PAGE)], [])

    def test_broken_page_reports_core_wcag_failures(self) -> None:
        page = '<html><head><meta name="viewport" content="width=device-width, maximum-scale=1"></head><body><h2>x</h2><img src="a.png"><button></button><input id="a"><span id="a" tabindex="3"></span></body></html>'
        rules = {f.rule for f in wq.audit_html_text(page)}
        for rule in ("html-lang", "document-title", "viewport-zoom", "single-h1", "img-alt", "button-name", "form-label", "duplicate-id", "positive-tabindex", "landmark-main"):
            self.assertIn(rule, rules)

    def test_image_alt_names_link(self) -> None:
        page = GOOD_PAGE.replace('alt="Product home"', 'alt=""')
        rules = {f.rule for f in wq.audit_html_text(page)}
        self.assertIn("link-name", rules)

    def test_no_seo_skips_search_rules(self) -> None:
        page = GOOD_PAGE.replace('<link rel="canonical" href="https://example.com/">', "")
        self.assertIn("canonical", {f.rule for f in wq.audit_html_text(page)})
        self.assertNotIn("canonical", {f.rule for f in wq.audit_html_text(page, require_seo=False)})

    def test_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "index.html"
            good.write_text(GOOD_PAGE, encoding="utf-8")
            self.assertEqual(wq.main(["audit-html", tmp, "--format", "json"]), 0)
            (Path(tmp) / "bad.html").write_text("<html><body><img src=x></body></html>", encoding="utf-8")
            self.assertEqual(wq.main(["audit-html", tmp, "--format", "json"]), 1)
            self.assertEqual(wq.main(["audit-html", str(Path(tmp) / "missing")]), 2)


class ContrastTests(unittest.TestCase):
    def test_black_on_white_is_21(self) -> None:
        self.assertEqual(wq.contrast_ratio("#000", "#fff"), 21.0)

    def test_grey_777_just_fails_aa_text(self) -> None:
        result = wq.audit_contrast_pairs([{"fg": "#777777", "bg": "#ffffff", "usage": "text"}])
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["pairs"][0]["ratio"], 4.48)

    def test_large_text_threshold_is_three(self) -> None:
        result = wq.audit_contrast_pairs([{"fg": "#777777", "bg": "#ffffff", "usage": "large-text"}])
        self.assertEqual(result["verdict"], "PASS")

    def test_oklch_and_rgb_parse(self) -> None:
        r, g, b, _ = wq.parse_color("oklch(1 0 0)")
        self.assertAlmostEqual(r, 1.0, places=3)
        self.assertAlmostEqual(g, 1.0, places=3)
        self.assertAlmostEqual(b, 1.0, places=3)
        self.assertEqual(wq.parse_color("rgb(255 0 0 / 50%)"), (1.0, 0.0, 0.0, 0.5))

    def test_translucent_foreground_blends(self) -> None:
        self.assertLess(wq.contrast_ratio("rgba(0,0,0,0.5)", "#ffffff"), wq.contrast_ratio("#000000", "#ffffff"))

    def test_unknown_usage_and_bad_color_fail(self) -> None:
        result = wq.audit_contrast_pairs([{"fg": "#000", "bg": "#fff", "usage": "poster"}, {"fg": "nope", "bg": "#fff"}])
        self.assertEqual(result["failures"], 2)


class BudgetTests(unittest.TestCase):
    def test_budget_pass_and_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.js").write_text("console.log(1);" * 10, encoding="utf-8")
            (root / "hero.png").write_bytes(b"\x89PNG" + bytes(300 * 1024))
            report = wq.audit_bundle_budget(root, 170, 50, 1000, 200)
            self.assertEqual(report["verdict"], "FAIL")
            self.assertTrue(any("hero.png" in v for v in report["violations"]))
            self.assertEqual(wq.audit_bundle_budget(root, 170, 50, 1000, 400)["verdict"], "PASS")


class ManifestTests(unittest.TestCase):
    def test_complete_manifest_passes(self) -> None:
        doc = {
            "name": "Product",
            "short_name": "Product",
            "start_url": "/",
            "display": "standalone",
            "theme_color": "#111111",
            "icons": [
                {"src": "/192.png", "sizes": "192x192", "type": "image/png"},
                {"src": "/512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
            ],
        }
        self.assertEqual(wq.audit_web_manifest(doc), [])

    def test_incomplete_manifest_fails(self) -> None:
        errors = wq.audit_web_manifest({"name": "X", "short_name": "A very long name", "display": "kiosk", "icons": []})
        joined = "\n".join(errors)
        for needle in ("start_url", "short_name", "display", "192x192", "maskable", "theme_color"):
            self.assertIn(needle, joined)


def _session(**overrides: object) -> dict:
    base = {
        "schema_version": "1.0.0",
        "persona_id": "usability_tester_newcomer",
        "build": "web-preview-42",
        "commit_sha": "abc1234",
        "viewports": ["390x844", "1440x900"],
        "tasks": [{"id": "sign-up", "outcome": "success", "duration_s": 74}],
        "findings": [],
        "verdict": "PASS",
    }
    base.update(overrides)
    return base


class UsabilityReportTests(unittest.TestCase):
    def test_valid_session(self) -> None:
        self.assertEqual(wq.validate_usability_report(_session()), [])

    def test_panel_with_accessibility_requires_constraints(self) -> None:
        panel = {"sessions": [_session(), _session(persona_id="usability_tester_accessibility")]}
        errors = wq.validate_usability_report(panel)
        self.assertTrue(any("constraints_tested" in e for e in errors))

    def test_pass_with_open_blocker_is_rejected(self) -> None:
        finding = {"id": "F1", "title": "Checkout traps focus", "severity": "blocker", "evidence_type": "trace", "repro_or_evidence": "trace.zip", "status": "open"}
        errors = wq.validate_usability_report(_session(findings=[finding]))
        self.assertTrue(any("contradicted" in e for e in errors))

    def test_unknown_persona_rejected(self) -> None:
        errors = wq.validate_usability_report(_session(persona_id="usability_tester_power_user"))
        self.assertTrue(any("persona_id" in e for e in errors))

    def test_pass_with_three_open_majors_is_rejected(self) -> None:
        majors = [
            {"id": f"M{i}", "title": f"Major {i}", "severity": "major", "evidence_type": "screenshot", "repro_or_evidence": f"shot{i}.png", "status": "open"}
            for i in range(3)
        ]
        errors = wq.validate_usability_report(_session(findings=majors))
        self.assertTrue(any("open major" in e for e in errors))

    def test_usability_rejects_pass_when_grading_report_discards(self) -> None:
        grade = {
            "schema_version": "1.0.0",
            "grading_id": "g-usability-1",
            "domain": "web_app_ui",
            "artifact_paths": ["product/web/index.html"],
            "author_role": "frontend_engineer",
            "reviewer_role": "qa_lead",
            "author_model": "gemini-4-neon",
            "reviewer_model": "claude-opus-5-5",
            "raw_score": 8.0,
            "evidence": [{"type": "screenshot", "ref": "artifacts/shot.png", "verified": True}],
            "defect_flags": ["broken_core_user_flow"],
            "gaps_to_10": ["Checkout flow fails on mobile"],
            "rationale": "Core checkout button is unresponsive on mobile Safari viewport.",
        }
        errors = wq.validate_usability_report(_session(grading_report=grade))
        self.assertTrue(any("grading_report" in e for e in errors))
        req_errors = wq.validate_usability_report(_session(), require_grading=True)
        self.assertTrue(any("--require-grading" in e for e in req_errors))


class GateTests(unittest.TestCase):
    def _passing_grade(self) -> dict[str, object]:
        return {
            "schema_version": "1.0.0",
            "grading_id": "g-gate-pass-1",
            "domain": "web_app_ui",
            "commit_sha": "abcdef1",
            "artifact_paths": ["product/web/dist/index.html"],
            "author_role": "frontend_engineer",
            "reviewer_role": "qa_lead",
            "author_model": "gemini-4-neon",
            "reviewer_model": "claude-opus-5-5",
            "raw_score": 9.0,
            "evidence": [
                {"type": "screenshot", "ref": "artifacts/desktop-1440.png", "verified": True},
                {"type": "oracle", "ref": "python scripts/web_quality_pipeline.py audit-html dist -> exit 0", "verified": True},
            ],
            "defect_flags": [],
            "gaps_to_10": ["Minor animation polish on secondary disclosure panel"],
            "rationale": "Desktop and mobile layouts pass WCAG 2.2 AA and CWV budgets without layout clipping.",
        }

    def test_valid_gate(self) -> None:
        gate = {
            "schema_version": "1.0.0",
            "commit_sha": "abcdef1",
            "milestone": "M3",
            "role_id": "frontend_engineer",
            "reviewer_role_id": "qa_lead",
            "verdict": "PASS",
            "checks": [{"command": "npm test", "exit_code": 0, "evidence": "42 passed"}],
            "grading_report": self._passing_grade(),
        }
        self.assertEqual(wq.validate_gate(gate, pass_threshold=8.5), [])

        gate_missing_grade = dict(gate)
        gate_missing_grade.pop("grading_report")
        self.assertTrue(any("grading_report" in e for e in wq.validate_gate(gate_missing_grade)))

    def test_gate_rejects_self_review_bad_milestone_and_false_pass(self) -> None:
        gate = {"schema_version": "1.0.0", "commit_sha": "abcdef1", "milestone": "M7", "role_id": "qa_lead", "reviewer_role_id": "qa_lead", "verdict": "PASS", "checks": [{"command": "npm test", "exit_code": 1, "evidence": "3 failed"}]}
        joined = "\n".join(wq.validate_gate(gate))
        for needle in ("milestone", "reviewer_role_id", "contradicted"):
            self.assertIn(needle, joined)

    def test_gate_validates_mandatory_grading_report_and_cross_family(self) -> None:
        failing_grade = dict(
            self._passing_grade(),
            grading_id="g-gate-1",
            defect_flags=["layout_overflow_or_clipping"],
            gaps_to_10=["Horizontal overflow at 320px"],
            rationale="Overflow clips primary CTA button at 320px viewport width.",
        )
        gate_bad = {
            "schema_version": "1.0.0",
            "commit_sha": "abcdef1",
            "milestone": "M3",
            "role_id": "frontend_engineer",
            "reviewer_role_id": "qa_lead",
            "verdict": "PASS",
            "checks": [{"command": "npm test", "exit_code": 0, "evidence": "42 passed"}],
            "grading_report": failing_grade,
        }
        self.assertTrue(any("grading_report" in e for e in wq.validate_gate(gate_bad, pass_threshold=8.5)))

        same_family_grade = dict(self._passing_grade(), reviewer_model="gemini-4-carbon")
        gate_same_family = dict(gate_bad, grading_report=same_family_grade)
        self.assertTrue(any("Cross-family" in e for e in wq.validate_gate(gate_same_family, pass_threshold=8.5)))
        self.assertEqual(wq.validate_gate(gate_same_family, pass_threshold=8.5, allow_single_family=True), [])

        unbound_grade = dict(
            self._passing_grade(),
            author_role="content_designer",
            commit_sha="deadbee",
        )
        gate_unbound = dict(gate_bad, grading_report=unbound_grade)
        unbound_joined = "\n".join(wq.validate_gate(gate_unbound, pass_threshold=8.5))
        self.assertIn("author_role", unbound_joined)
        self.assertIn("commit_sha", unbound_joined)

        gate_ok = dict(gate_bad, grading_report=self._passing_grade())
        self.assertEqual(wq.validate_gate(gate_ok, pass_threshold=8.5, expected_reviewer_model="claude-opus-5-5"), [])
        mismatch_errs = wq.validate_gate(gate_ok, pass_threshold=8.5, expected_reviewer_model="gpt-6.2-astra")
        self.assertTrue(any("reviewer_model" in e for e in mismatch_errs))

        no_sha_grade = dict(self._passing_grade())
        no_sha_grade.pop("commit_sha")
        no_sha_errs = wq.validate_gate(dict(gate_bad, grading_report=no_sha_grade), pass_threshold=8.5)
        self.assertTrue(any("commit_sha" in e for e in no_sha_errs))

    def test_cli_gate_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "gate.json"
            path.write_text(json.dumps({"schema_version": "1.0.0", "commit_sha": "abcdef1", "verdict": "HOLD", "checks": [{"command": "npx playwright test", "exit_code": 0, "evidence": "ok"}]}), encoding="utf-8")
            self.assertEqual(wq.main(["audit-gate", str(path), "--format", "json"]), 0)


if __name__ == "__main__":
    unittest.main()

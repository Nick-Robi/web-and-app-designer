from __future__ import annotations

import unittest

from scripts import web_quality_pipeline as api


class QualityAudit(unittest.TestCase):
    def test_revision(self):
        grade = dict(schema_version="1.0.0", grading_id="web-audit", domain="web_app_ui", commit_sha="abcdef123",
                     author_role="frontend_engineer", reviewer_role="qa_lead", artifact_paths=["output.html"],
                     author_model="gemini-4-neon", reviewer_model="claude-opus-5-5", raw_score=9.0,
                     evidence=[dict(type="screenshot", ref="synthetic.png", verified=True),
                               dict(type="oracle", ref="check passed", verified=True)],
                     defect_flags=[], gaps_to_10=["Secondary interaction needs additional polish"],
                     rationale="Synthetic accessibility evidence meets all required viewport checks.")
        session = dict(schema_version="1.0.0", persona_id="usability_tester_newcomer", build="preview",
                       commit_sha="abcdef1", viewports=["390x844", "1440x900"], verdict="PASS",
                       tasks=[dict(id="go", outcome="success", duration_s=2)], findings=[])

        def errors(**data):
            return api.validate_usability_report(data, require_grading=True, pass_threshold=8.5)

        stale = dict(session, commit_sha="deadbee")
        self.assertFalse(errors(**session, grading_report=grade))
        self.assertTrue(errors(**stale, grading_report=grade))
        self.assertFalse(errors(sessions=[session], grading_report=grade))
        self.assertTrue(errors(sessions=[session, stale], grading_report=grade))

    def test_exit(self):
        for code in (0, False, True, "0", 1):
            gate = dict(schema_version="1.0.0", commit_sha="abcdef1", verdict="PASS",
                        checks=[dict(command="sample", evidence="synthetic", exit_code=code)])
            self.assertEqual(bool(api.validate_gate(gate, require_grading=False)), type(code) is not int or code != 0)

    def test_precision(self):
        report = api.audit_contrast_pairs([dict(fg=fg, bg="#fff") for fg in ("#777585", "#767676")])
        self.assertEqual(report["pairs"][0]["ratio"], 4.5)
        self.assertEqual(report["failures"], 1)

    def test_labels(self):
        def missing(html):
            return sum(f.rule == "form-label" for f in api.audit_html_text(html))
        self.assertEqual(missing("<label>Name<input id=x></label>"), 0)
        self.assertEqual(missing("<label>Name<input></label><input>"), 1)
        self.assertEqual(missing("<label for=x>Name</label><input id=x>"), 0)

    def test_references(self):
        html = '<button aria-labelledby="missing t"></button><input aria-labelledby="t">'
        for text, count in [("", 2), ("Yes", 0)]:
            rules = [f.rule for f in api.audit_html_text(html + f"<span id=t>{text}</span>")]
            self.assertEqual(rules.count("button-name") + rules.count("form-label"), count)

    def test_purpose(self):
        for purpose, bad in [("nonmaskable", True), ("any maskable", False)]:
            errors = api.audit_web_manifest(dict(icons=[dict(purpose=purpose)]))
            self.assertEqual(any("maskable" in e for e in errors), bad)

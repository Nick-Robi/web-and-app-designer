#!/usr/bin/env python3
from __future__ import annotations

import io
import json
from pathlib import Path
import re
from shutil import copy2, copytree
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from scripts import check_repository as cr
from scripts import studio_orchestrator as so

REPO_ROOT = Path(__file__).resolve().parents[1]


class StudioOrchestratorTests(unittest.TestCase):
    def test_audit_roster_passes_on_live_repo(self) -> None:
        report = so.audit_studio_roster(REPO_ROOT)
        self.assertTrue(report["valid"], msg=f"Unexpected errors: {report['errors']}")
        self.assertEqual(report["total_agents"], 27)
        self.assertEqual(report["unassigned_roles"], [])
        self.assertEqual(report["missing_reviewers"], [])
        self.assertIn("PRODUCTION.md", report["shared_exact_write_globs"])

    def test_globs_overlap_detection(self) -> None:
        self.assertTrue(so.globs_overlap("PRODUCTION.md", "PRODUCTION.md"))
        self.assertTrue(so.globs_overlap("product/web/src/**", "product/web/src/components/**"))
        self.assertTrue(so.globs_overlap("product/packages/ui/**", "product/packages/ui/button.tsx"))
        self.assertFalse(so.globs_overlap("product/locales/**", "product/api/**"))
        self.assertFalse(so.globs_overlap("product/mobile/**", "product/web/src/**"))

    def test_schedule_wave_serializes_conflicting_writers_and_groups_readers(self) -> None:
        plan = so.schedule_wave(
            REPO_ROOT,
            ["web_designer", "app_designer", "localization_lead", "qa_lead", "security_engineer"],
        )
        self.assertTrue(plan["valid"])
        self.assertTrue(plan["has_writer_conflicts"])
        writer_waves = [w for w in plan["scheduled_waves"] if w["phase"] == "execution_writers"]
        self.assertGreaterEqual(len(writer_waves), 2)
        for wave in writer_waves:
            self.assertFalse("web_designer" in wave["roles"] and "app_designer" in wave["roles"])
        reader_waves = [w for w in plan["scheduled_waves"] if w["phase"] == "read_only_review_and_usability"]
        self.assertEqual(len(reader_waves), 1)
        self.assertEqual(set(reader_waves[0]["roles"]), {"qa_lead", "security_engineer"})

    def test_route_prompt_studio_maintenance_and_tripwires(self) -> None:
        meta = so.route_prompt(REPO_ROOT, "Run /studio-updates to check stale submodules and refresh skills")
        top_roles = [a["role_id"] for a in meta["assignments"]]
        self.assertEqual(top_roles[0], "studio_curator")
        self.assertEqual(meta["provider_policy"], "gemini_first_adaptive")
        self.assertEqual(meta["assignments"][0]["capability_tier"], "frontier_reasoning")

        billing = so.route_prompt(
            REPO_ROOT,
            "Add Stripe subscription billing with passkey login, licensed stock photo hero, and confirm pricing",
            platform="web",
        )
        billing_roles = [a["role_id"] for a in billing["assignments"]]
        self.assertIn("account_engineer", billing_roles)
        self.assertEqual(billing["head_role"], "web_designer")
        tw_triggers = {t["trigger"] for t in billing["tripwires"]}
        self.assertIn("external_or_ai_asset_legal_gate", tw_triggers)
        self.assertIn("security_boundary_review", tw_triggers)
        self.assertIn("owner_authority_escalation", tw_triggers)

        shop = so.route_prompt(
            REPO_ROOT,
            "Build an online store for a small bakery with cart, checkout, Apple Pay, and refunds",
            platform="web",
        )
        shop_roles = [a["role_id"] for a in shop["assignments"]]
        self.assertEqual(shop_roles[0], "commerce_engineer")
        self.assertNotIn("account_engineer", shop_roles)
        shop_triggers = {t["trigger"]: t["required_role"] for t in shop["tripwires"]}
        self.assertEqual(shop_triggers.get("security_boundary_review"), "security_engineer")
        self.assertEqual(shop_triggers.get("commerce_consumer_law_and_tax_review"), "policy_analyst")

        saas = so.route_prompt(REPO_ROOT, "Add passkey login and team roles", platform="web")
        self.assertNotIn("commerce_consumer_law_and_tax_review", {t["trigger"] for t in saas["tripwires"]})
        self.assertNotIn("commerce_engineer", [a["role_id"] for a in saas["assignments"]])

        mobile = so.route_prompt(
            REPO_ROOT,
            "Build the Expo React Native onboarding flow with deep link and push notification support",
            milestone="M0",
        )
        mobile_roles = [a["role_id"] for a in mobile["assignments"]]
        self.assertEqual(mobile["head_role"], "app_designer")
        self.assertIn("app_designer", mobile_roles)
        self.assertIn("native_app_engineer", mobile_roles)

        site = so.route_prompt(REPO_ROOT, "Improve LCP and INP on the Next.js marketing site landing page")
        self.assertEqual(site["head_role"], "web_designer")
        self.assertIn("frontend_engineer", [a["role_id"] for a in site["assignments"]])

    def test_route_prompt_full_usability_panel_and_adaptive_model_policy(self) -> None:
        panel = so.route_prompt(
            REPO_ROOT,
            "Run the full usability panel across all usability testers",
        )
        roles = {a["role_id"] for a in panel["assignments"]}
        for pt in so.USABILITY_TESTER_ROLES:
            self.assertIn(pt, roles)
        self.assertIn("qa_lead", roles)
        self.assertEqual(panel["effort_tier"], "Tier 3")
        self.assertEqual(panel["provider_policy"], "gemini_first_adaptive")
        self.assertTrue(panel["cross_family_review_recommended"])

        restricted = so.route_prompt(
            REPO_ROOT,
            "Run a gemini only accessibility review on checkout",
        )
        self.assertEqual(restricted["provider_policy"], "gemini_only")
        self.assertEqual(restricted["assignments"][0]["swarm_alternatives_unlocked"], {})

    def test_build_delegation_brief_and_self_certification_block(self) -> None:
        brief = so.build_delegation_brief(
            REPO_ROOT,
            "frontend_engineer",
            "Implement the pricing page with streaming server components in Next.js",
            effort_tier="Tier 1",
        )
        self.assertEqual(brief["part_1_role_and_load"]["role_id"], "frontend_engineer")
        self.assertEqual(brief["part_1_role_and_load"]["capability_tier"], "frontier_coding")
        self.assertEqual(brief["part_1_role_and_load"]["provider_policy"], "gemini_first_adaptive")
        self.assertEqual(brief["part_4_acceptance_and_oracles"]["grading_contract"]["domain"], "web_app_ui")
        self.assertEqual(brief["part_4_acceptance_and_oracles"]["grading_contract"]["discard_below"], 5.0)
        self.assertIn("$deep-research", brief["part_4_acceptance_and_oracles"]["deep_research_validation_trigger"])
        self.assertNotEqual(brief["part_7_review_and_escalation"]["independent_reviewer"], "frontend_engineer")
        self.assertEqual(brief["part_5_context_quarantine_and_output"]["default_fail_handoff_template"]["verdict"], "FAIL")

        md = so.format_brief_markdown(brief)
        self.assertIn("Delegation Brief", md)
        self.assertIn("Context Quarantine", md)
        self.assertIn("Market-Calibrated Grading", md)

        with self.assertRaises(ValueError):
            so.build_delegation_brief(REPO_ROOT, "frontend_engineer", "Self check", reviewer="frontend_engineer")

    def test_validate_handoff_payload_default_fail_enforcement(self) -> None:
        valid_cross_family_grade = {
            "schema_version": "1.0.0",
            "grading_id": "grade-fe-001",
            "domain": "web_app_ui",
            "commit_sha": "abcdef123456",
            "artifact_paths": ["product/web/src/app/pricing/page.tsx"],
            "author_role": "frontend_engineer",
            "reviewer_role": "qa_lead",
            "author_model": "gemini-4-neon",
            "reviewer_model": "claude-opus-5-5",
            "raw_score": 9.0,
            "evidence": [
                {"type": "screenshot", "ref": "artifacts/pricing-390px-1440px.png", "verified": True},
                {"type": "oracle", "ref": "python scripts/web_quality_pipeline.py audit-html dist -> exit 0", "verified": True},
            ],
            "defect_flags": [],
            "gaps_to_10": ["Secondary chart hover state lacks micro-easing transition"],
            "rationale": "Pricing table verified on 390px and 1440px viewports with zero WCAG or layout defects.",
        }
        valid_pass_no_grade = {
            "handoff_id": "gp-to-qa-001",
            "from_role": "frontend_engineer",
            "to_role": "qa_lead",
            "commit_sha": "abcdef123456",
            "artifacts": ["product/web/src/app/pricing/page.tsx"],
            "checks_run": [{"command": "python scripts/check_repository.py", "exit_code": 0}],
            "verdict": "PASS",
        }
        res_missing_grade = so.validate_handoff_payload(REPO_ROOT, valid_pass_no_grade, require_pass=True)
        self.assertFalse(res_missing_grade["valid"])
        self.assertTrue(any("grading_report" in e for e in res_missing_grade["errors"]))

        valid_pass = dict(valid_pass_no_grade, grading_report=valid_cross_family_grade)
        res_ok = so.validate_handoff_payload(REPO_ROOT, valid_pass, require_pass=True, pass_threshold=8.5)
        self.assertTrue(res_ok["valid"], msg=str(res_ok["errors"]))

        same_family_grade = dict(valid_cross_family_grade, reviewer_model="gemini-4-carbon")
        res_same_family = so.validate_handoff_payload(
            REPO_ROOT,
            dict(valid_pass_no_grade, grading_report=same_family_grade),
            require_pass=True,
            pass_threshold=8.5,
        )
        self.assertFalse(res_same_family["valid"])

        res_same_family_allowed = so.validate_handoff_payload(
            REPO_ROOT,
            dict(valid_pass_no_grade, grading_report=same_family_grade),
            require_pass=True,
            pass_threshold=8.5,
            allow_single_family=True,
        )
        self.assertTrue(res_same_family_allowed["valid"], res_same_family_allowed["errors"])

        wrong_binding_grade = dict(
            valid_cross_family_grade,
            author_role="content_designer",
            artifact_paths=["docs/unrelated.md"],
            commit_sha="deadbeef9999",
            domain="writing_narrative_spec",
        )
        res_unbound = so.validate_handoff_payload(
            REPO_ROOT,
            dict(valid_pass_no_grade, from_role="ui_designer", grading_report=wrong_binding_grade),
            require_pass=True,
            pass_threshold=8.5,
        )
        self.assertFalse(res_unbound["valid"])
        joined_unbound = "\n".join(res_unbound["errors"])
        for needle in ("author_role", "artifact_paths", "commit_sha", "domain"):
            self.assertIn(needle, joined_unbound)

        missing_sha_grade = dict(valid_cross_family_grade)
        missing_sha_grade.pop("commit_sha")
        res_missing_sha = so.validate_handoff_payload(
            REPO_ROOT,
            dict(valid_pass_no_grade, grading_report=missing_sha_grade),
            require_pass=True,
            pass_threshold=8.5,
        )
        self.assertFalse(res_missing_sha["valid"])
        self.assertTrue(any("commit_sha" in e for e in res_missing_sha["errors"]))

        for visual_path in (
            "product/web/src/components/Hero.tsx",
            "public/og/hero.png",
            "product/assets/hero.jpg",
            "characters/hero.glb",
        ):
            backend_shipping_ui = {
                "handoff_id": "be-ui-001",
                "from_role": "backend_engineer",
                "to_role": "qa_lead",
                "commit_sha": "abcdef123456",
                "artifacts": [visual_path],
                "checks_run": [{"command": "python scripts/check_repository.py", "exit_code": 0}],
                "verdict": "PASS",
            }
            res_backend_ui = so.validate_handoff_payload(REPO_ROOT, backend_shipping_ui, require_pass=True)
            self.assertFalse(res_backend_ui["valid"], visual_path)
            self.assertTrue(any("grading_report" in e for e in res_backend_ui["errors"]))

        res_exp_ok = so.validate_handoff_payload(
            REPO_ROOT,
            valid_pass,
            require_pass=True,
            pass_threshold=8.5,
            expected_reviewer_model="claude-opus-5-5",
        )
        self.assertTrue(res_exp_ok["valid"], res_exp_ok["errors"])
        res_exp_bad = so.validate_handoff_payload(
            REPO_ROOT,
            valid_pass,
            require_pass=True,
            pass_threshold=8.5,
            expected_reviewer_model="gpt-6.2-astra",
        )
        self.assertFalse(res_exp_bad["valid"])
        self.assertTrue(any("reviewer_model" in e for e in res_exp_bad["errors"]))

        bad_pass = dict(valid_pass)
        bad_pass["checks_run"] = [{"command": "pytest", "exit_code": 1}]
        res_bad = so.validate_handoff_payload(REPO_ROOT, bad_pass, pass_threshold=8.5)
        self.assertFalse(res_bad["valid"])

        self_cert = dict(valid_pass)
        self_cert["to_role"] = "frontend_engineer"
        res_self = so.validate_handoff_payload(REPO_ROOT, self_cert, pass_threshold=8.5)
        self.assertFalse(res_self["valid"])

        valid_hold = {
            "handoff_id": "po-to-owner-001",
            "from_role": "production_orchestrator",
            "to_role": "owner",
            "commit_sha": "abcdef123456",
            "artifacts": [],
            "checks_run": [{"command": "python scripts/studio_orchestrator.py audit-roster", "exit_code": 0}],
            "verdict": "HOLD",
        }
        self.assertTrue(so.validate_handoff_payload(REPO_ROOT, valid_hold)["valid"])
        self.assertFalse(so.validate_handoff_payload(REPO_ROOT, valid_hold, require_pass=True)["valid"])

    def test_cli_entrypoints(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            rc = so.main(["audit-roster", "--project-root", str(REPO_ROOT), "--format", "json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(out.getvalue())
        self.assertTrue(parsed["valid"])

        out_wave = io.StringIO()
        with redirect_stdout(out_wave):
            rc_conflict = so.main(
                [
                    "check-wave",
                    "--project-root",
                    str(REPO_ROOT),
                    "--roles",
                    "web_designer,app_designer",
                    "--fail-on-conflict",
                ]
            )
        self.assertEqual(rc_conflict, 1)

        with tempfile.TemporaryDirectory() as tmp:
            hf = Path(tmp) / "handoff.json"
            hf.write_text(
                json.dumps(
                    {
                        "handoff_id": "test-001",
                        "from_role": "localization_lead",
                        "to_role": "qa_lead",
                        "commit_sha": "1234abc",
                        "artifacts": ["product/locales/fr.json"],
                        "checks_run": [{"command": "python scripts/l10n_pipeline.py audit-l10n", "exit_code": 0}],
                        "verdict": "PASS",
                    }
                ),
                encoding="utf-8",
            )
            out_h = io.StringIO()
            with redirect_stdout(out_h):
                rc_h = so.main(["validate-handoff", str(hf), "--project-root", str(REPO_ROOT), "--require-pass"])
            self.assertEqual(rc_h, 0)

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc_err = so.main(["build-brief", "--project-root", str(REPO_ROOT), "--role", "nonexistent_role", "--objective", "x"])
        self.assertEqual(rc_err, 1)

    def test_toolkit_catalog_covers_all_skills_ecosystem_plugins_globals_and_roles(self) -> None:
        catalog_path = REPO_ROOT / so.TOOLKIT_CATALOG_REL
        self.assertTrue(catalog_path.is_file())
        raw_text = catalog_path.read_text(encoding="utf-8")
        self.assertIsNone(cr.PERSONAL_PATH_RE.search(raw_text))
        self.assertIsNone(re.search(r"[A-Za-z]:" + r"\\Unreal\\", raw_text))

        catalog = so.load_toolkit_catalog(REPO_ROOT)
        self.assertTrue(catalog["available"])

        ws_skills = catalog["workspace_skills"]
        actual_skill_dirs = sorted(p.name for p in (REPO_ROOT / ".agents/skills").iterdir() if p.is_dir())
        self.assertEqual(len(ws_skills), 55)
        self.assertEqual(sorted(x["id"] for x in ws_skills), actual_skill_dirs)
        for entry in ws_skills:
            self.assertIn(entry["category"], {"role", "core", "vendored"})
            self.assertTrue(entry["when_to_use"])
            self.assertTrue(entry["why_useful"])
            self.assertTrue(entry["roles"])
            self.assertTrue((REPO_ROOT / entry["relative_path"]).is_file(), entry["relative_path"])

        manifest = json.loads((REPO_ROOT / "tools/web-ecosystem/manifest.json").read_text(encoding="utf-8"))
        manifest_ids = sorted(r["id"] for r in manifest["repositories"])
        eco_tools = catalog["ecosystem_tools"]
        self.assertEqual(len(eco_tools), 13)
        self.assertEqual(sorted(x["id"] for x in eco_tools), manifest_ids)
        for entry in eco_tools:
            self.assertTrue(entry["never_ship_in_product"])
            self.assertTrue(entry["spdx_license"])
            self.assertTrue(entry["when_to_use"])
            self.assertTrue(entry["why_useful"])
            self.assertTrue(entry["roles"])
            self.assertTrue(entry["relative_path"].startswith("tools/web-ecosystem/"))

        plugins = {x["id"]: x for x in catalog["antigravity_mcp_plugins"]}
        self.assertEqual(set(plugins.keys()), {"web-qa-mcp", "mobile-mcp"})
        self.assertTrue(plugins["web-qa-mcp"]["enabled_by_default"])
        self.assertEqual(set(plugins["web-qa-mcp"]["servers"]), {"playwright", "chrome_devtools"})
        self.assertFalse(plugins["mobile-mcp"]["enabled_by_default"])
        self.assertEqual(plugins["mobile-mcp"]["servers"], ["mobile"])
        for plugin_id, entry in plugins.items():
            self.assertTrue(entry["enable_hint"])
            p_dir = REPO_ROOT / entry["relative_path"]
            p_json = json.loads((p_dir / "plugin.json").read_text(encoding="utf-8"))
            m_json = json.loads((p_dir / "mcp_config.json").read_text(encoding="utf-8"))
            self.assertEqual(p_json["name"], plugin_id)
            self.assertEqual(bool(p_json.get("disabled", False)), not entry["enabled_by_default"])
            for srv in entry["servers"]:
                cfg = m_json["mcpServers"][srv]
                self.assertEqual(cfg["command"], "cmd")
                self.assertEqual(cfg["args"][:3], ["/c", "npx", "-y"])

        globals_by_id = {x["id"]: x for x in catalog["global_skills_and_clis"]}
        for required_global in ("demolab", "meshoptimizer", "blender-*", "studio-global-toolkit"):
            self.assertIn(required_global, globals_by_id)
            entry = globals_by_id[required_global]
            self.assertTrue(entry["when_to_use"])
            self.assertTrue(entry["why_useful"])
            self.assertTrue(entry["roles"])
            self.assertTrue(entry["relative_path"].startswith("global:"))

        agents = so.load_studio_agents(REPO_ROOT)
        self.assertEqual(len(agents), 27)
        for role_id in sorted(agents):
            tk = so.toolkit_for_role(role_id, catalog)
            self.assertTrue(tk["catalog_available"])
            self.assertTrue(tk["workspace_skills"], f"Role {role_id} missing workspace skills")
            self.assertTrue(tk["global_skills_and_clis"], f"Role {role_id} missing global skills/CLIs")

        backend_tk = so.toolkit_for_role("backend_engineer", catalog)
        self.assertIn("monid", {s["id"] for s in backend_tk["workspace_skills"]})
        self.assertIn("monid", {e["id"] for e in backend_tk["ecosystem_tools"]})

    def test_route_prompt_and_delegation_brief_emit_toolkit_on_demand(self) -> None:
        routed = so.route_prompt(
            REPO_ROOT, "Build an interactive Three.js landing page with Playwright QA and fast LCP", platform="web"
        )
        self.assertTrue(routed["toolkit_catalog"]["available"])
        self.assertEqual(routed["toolkit_catalog"]["counts"]["workspace_skills"], 55)
        self.assertEqual(routed["toolkit_catalog"]["counts"]["ecosystem_tools"], 13)
        self.assertTrue(routed["assignments"])
        for assignment in routed["assignments"]:
            tk = assignment["toolkit_on_demand"]
            self.assertTrue(tk["catalog_available"])
            self.assertTrue(tk["workspace_skills"])

        web_brief = so.build_delegation_brief(
            REPO_ROOT, "frontend_engineer", "Optimize 3D hero GLB assets and Core Web Vitals on the marketing site"
        )
        web_tk = web_brief["toolkit_on_demand"]
        self.assertTrue(web_tk["catalog_available"])
        self.assertIn("web-qa-mcp", {p["id"] for p in web_tk["antigravity_mcp_plugins"]})
        self.assertIn("meshoptimizer", {g["id"] for g in web_tk["global_skills_and_clis"]})
        self.assertIn("blender-*", {g["id"] for g in web_tk["global_skills_and_clis"]})
        self.assertIn("demolab", {g["id"] for g in web_tk["global_skills_and_clis"]})

        web_md = so.format_brief_markdown(web_brief)
        self.assertIn("Toolkit On Demand", web_md)
        self.assertIn("web-qa-mcp", web_md)
        self.assertIn("meshoptimizer", web_md)

        mobile_brief = so.build_delegation_brief(
            REPO_ROOT, "native_app_engineer", "Verify Expo deep linking on iOS Simulator"
        )
        mobile_plugins = {p["id"]: p for p in mobile_brief["toolkit_on_demand"]["antigravity_mcp_plugins"]}
        self.assertIn("mobile-mcp", mobile_plugins)
        self.assertEqual(mobile_plugins["mobile-mcp"]["status"], "opt_in_disabled")
        mobile_md = so.format_brief_markdown(mobile_brief)
        self.assertIn("mobile-mcp", mobile_md)
        self.assertIn("opt-in disabled", mobile_md)

    def test_toolkit_catalog_graceful_fallback_when_absent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            copytree(REPO_ROOT / ".gemini/agents", root / ".gemini/agents")
            (root / "studio").mkdir(parents=True)
            copy2(REPO_ROOT / "studio/ROSTER.md", root / "studio/ROSTER.md")
            copy2(REPO_ROOT / "studio/model_catalog.json", root / "studio/model_catalog.json")

            missing = so.load_toolkit_catalog(root)
            self.assertFalse(missing["available"])
            self.assertEqual(missing["workspace_skills"], [])
            self.assertEqual(missing["ecosystem_tools"], [])
            self.assertEqual(missing["antigravity_mcp_plugins"], [])
            self.assertEqual(missing["global_skills_and_clis"], [])

            routed = so.route_prompt(root, "Improve LCP on the Next.js site", platform="web")
            self.assertFalse(routed["toolkit_catalog"]["available"])
            self.assertTrue(routed["assignments"])
            self.assertFalse(routed["assignments"][0]["toolkit_on_demand"]["catalog_available"])

            brief = so.build_delegation_brief(root, "frontend_engineer", "Optimize LCP")
            self.assertFalse(brief["toolkit_on_demand"]["catalog_available"])
            md = so.format_brief_markdown(brief)
            self.assertIn("Catalog unavailable", md)

    def test_capability_map_audit_pipelines_route_pipeline_and_grading_handoff(self) -> None:
        cap = so.build_capability_map(REPO_ROOT, include_global=True)
        self.assertEqual(cap["schema_version"], "2.0.0")
        self.assertEqual(cap["studio_kind"], "web_app_studio")
        self.assertIn(cap["global_toolkits_source"], ("live_scan", "advisory_fallback"))
        self.assertEqual(cap["summary"]["roles"], 27)
        self.assertEqual(cap["summary"]["skills"], 55)
        self.assertEqual(cap["summary"]["mcps"], 3)
        self.assertLessEqual(len(cap["global_toolkits"]), 35)
        local_skill_names = {s["name"] for s in cap["skills"]}
        for gt in cap["global_toolkits"]:
            self.assertIn("name", gt)
            self.assertIn("category", gt)
            self.assertIn("domains", gt)
            self.assertNotIn("description", gt)
            self.assertNotIn(gt["name"], local_skill_names)
            self.assertFalse(gt["name"].startswith(so.WEB_EXCLUDED_GLOBAL_PREFIXES))
            self.assertNotIn(gt["name"], so.WEB_EXCLUDED_GLOBAL_NAMES)
        self.assertNotIn("local_precedence_rule", cap)
        self.assertIn("local_precedence_rule", cap["global_toolkits_meta"])
        self.assertNotIn("scenario", {g["name"] for g in cap["global_toolkits"]})
        cap_md = so.format_capability_map_markdown(cap)
        self.assertLess(len(cap_md.encode("utf-8")), 12288)
        self.assertIn("web-app", cap["specialist_affinity"])

        with tempfile.TemporaryDirectory() as gtmp:
            for gname, gdesc in (
                ("web-custom-helper", "Custom web layout utility."),
                ("blender-asset-qa", "3D mesh and UV QA gate."),
                ("scenario", "Scenario game asset root skill."),
                ("scenario-unreal-rig", "Unreal scenario plugin."),
                ("swarm_monitor", "Internal harness monitor."),
                ("qa-lead", "Global shadowed duplicate."),
            ):
                sdir = Path(gtmp) / gname
                sdir.mkdir(parents=True)
                (sdir / "SKILL.md").write_text(
                    f"---\nname: {gname}\ndescription: {gdesc}\n---\nBody\n",
                    encoding="utf-8",
                )
            cap_scan = so.build_capability_map(REPO_ROOT, include_global=True, global_skills_dir=Path(gtmp))
            self.assertEqual(cap_scan["global_toolkits_source"], "live_scan")
            self.assertEqual([g["name"] for g in cap_scan["global_toolkits"]], ["web-custom-helper"])
            self.assertNotIn("description", cap_scan["global_toolkits"][0])
            self.assertEqual(cap_scan["global_toolkits_meta"]["shadowed_by_local_count"], 1)

            cap_verbose = so.build_capability_map(
                REPO_ROOT,
                include_global=True,
                global_skills_dir=Path(gtmp),
                include_all=True,
                verbose=True,
            )
            verbose_names = {g["name"] for g in cap_verbose["global_toolkits"]}
            self.assertIn("blender-asset-qa", verbose_names)
            self.assertNotIn("swarm_monitor", verbose_names)
            self.assertNotIn("qa-lead", verbose_names)
            self.assertTrue(all("description" in g for g in cap_verbose["global_toolkits"]))

        for gt in cap["global_toolkits"]:
            self.assertNotIn(gt["name"], so.EXCLUDED_HARNESS_GLOBAL_SKILLS)

        gemini_only_route = so.route_prompt(
            REPO_ROOT,
            "Gemini only. Audit the checkout security and UI layout.",
            platform="web",
        )
        self.assertEqual(gemini_only_route["provider_policy"], "gemini_only")
        self.assertFalse(gemini_only_route["cross_family_review_recommended"])
        for asgn in gemini_only_route["assignments"]:
            self.assertFalse(asgn["cross_family_review_recommended"])
            self.assertEqual(asgn["swarm_alternatives_unlocked"], {})

        negated_any_route = so.route_prompt(
            REPO_ROOT,
            "Do NOT use any model available. Audit the checkout security.",
            platform="web",
        )
        self.assertEqual(negated_any_route["provider_policy"], "gemini_only")
        self.assertFalse(negated_any_route["cross_family_review_recommended"])

        negated_gemini_only_route = so.route_prompt(
            REPO_ROOT,
            "Do not restrict to gemini-only. Audit the checkout security.",
            platform="web",
        )
        self.assertEqual(negated_gemini_only_route["provider_policy"], "gemini_first_adaptive")

        paudit = so.audit_pipelines(REPO_ROOT, strict=True)
        self.assertTrue(paudit["valid"], paudit["errors"] + paudit["warnings"])
        self.assertEqual(paudit["unmapped_skills"], [])
        self.assertEqual(paudit["unreferenced_mcps"], [])
        self.assertEqual(paudit["head_agents_missing_deep_research"], [])
        for cl in paudit["overlap_clusters"]:
            self.assertEqual(set(cl.keys()), {"cluster_id", "present_skills", "canonical_precedence"})
        cluster_ids = {c["cluster_id"] for c in paudit["overlap_clusters"]}
        self.assertIn("frontend_direction_overlap", cluster_ids)
        self.assertIn("motion_microcraft_overlap", cluster_ids)

        for pname in so.VALID_PIPELINES:
            plan = so.route_pipeline(REPO_ROOT, pname)
            self.assertEqual(
                set(plan.keys()),
                {"schema_version", "studio_kind", "pipeline", "description", "stage_count", "policy_warnings", "stages"},
            )
            self.assertEqual(plan["pipeline"], pname)
            self.assertGreaterEqual(plan["stage_count"], 2)
            for st in plan["stages"]:
                self.assertIn("capability_tier", st)
                self.assertIn("thinking_level", st)
        web_app_plan = so.route_pipeline(REPO_ROOT, "web-app")
        self.assertEqual(web_app_plan["stage_count"], 6)
        self.assertIn("design-taste-frontend", web_app_plan["stages"][0]["excluded_redundant_skills"])
        self.assertIn("seo", web_app_plan["stages"][4]["excluded_redundant_skills"])

        out_cap = io.StringIO()
        with redirect_stdout(out_cap):
            self.assertEqual(so.main(["capability-map", "--project-root", str(REPO_ROOT), "--format", "json"]), 0)
        out_pa = io.StringIO()
        with redirect_stdout(out_pa):
            self.assertEqual(so.main(["audit-pipelines", "--project-root", str(REPO_ROOT), "--strict", "--format", "json"]), 0)
        out_rp = io.StringIO()
        with redirect_stdout(out_rp):
            self.assertEqual(so.main(["route-pipeline", "--project-root", str(REPO_ROOT), "--pipeline", "web-marketing", "--format", "markdown"]), 0)
        self.assertIn("web-marketing", out_rp.getvalue())

        base_handoff = {
            "handoff_id": "fe-to-qa-002",
            "from_role": "frontend_engineer",
            "to_role": "qa_lead",
            "commit_sha": "abcdef123456",
            "artifacts": ["product/web/src/App.tsx"],
            "checks_run": [{"command": "python scripts/check_repository.py", "exit_code": 0}],
            "verdict": "PASS",
            "grading_report": {
                "schema_version": "1.0.0",
                "grading_id": "g-001",
                "domain": "web_app_ui",
                "commit_sha": "abcdef123456",
                "artifact_paths": ["product/web/src/App.tsx"],
                "author_role": "frontend_engineer",
                "reviewer_role": "qa_lead",
                "author_model": "gemini-4-neon",
                "reviewer_model": "claude-opus-5-5",
                "raw_score": 9.0,
                "evidence": [{"type": "screenshot", "ref": "artifacts/320px.png", "verified": True}],
                "defect_flags": ["layout_overflow_or_clipping"],
                "gaps_to_10": ["Header overflows horizontally at 320px viewport"],
                "rationale": "Clipped navigation header overflows horizontally at 320px mobile viewport.",
            },
        }
        res_bad_grade = so.validate_handoff_payload(REPO_ROOT, base_handoff, require_pass=True, pass_threshold=8.5)
        self.assertFalse(res_bad_grade["valid"])
        self.assertEqual(res_bad_grade["grading_evaluation"]["action"], "DISCARD")

        good_handoff = json.loads(json.dumps(base_handoff))
        good_handoff["grading_report"]["defect_flags"] = []
        good_handoff["grading_report"]["raw_score"] = 8.6
        res_good_grade = so.validate_handoff_payload(REPO_ROOT, good_handoff, require_pass=True, pass_threshold=8.5)
        self.assertTrue(res_good_grade["valid"], res_good_grade["errors"])
        self.assertEqual(res_good_grade["grading_evaluation"]["action"], "ACCEPT")

        fe_brief = so.build_delegation_brief(REPO_ROOT, "frontend_engineer", "Build responsive checkout flow")
        self.assertIn("WHY(<kind>):", fe_brief["part_4_acceptance_and_oracles"]["code_comment_policy"])
        self.assertIn("comment_rules.ts", so.format_brief_markdown(fe_brief))
        for non_coding_role in ("qa_lead", "brand_designer", "usability_tester_newcomer"):
            nc_brief = so.build_delegation_brief(REPO_ROOT, non_coding_role, "Evaluate onboarding and contrast")
            self.assertNotIn("code_comment_policy", nc_brief["part_4_acceptance_and_oracles"])
            self.assertNotIn("comment_rules.ts", so.format_brief_markdown(nc_brief))
        blind_brief = so.build_delegation_brief(REPO_ROOT, "usability_tester_newcomer", "Complete onboarding cold")
        self.assertFalse(blind_brief["toolkit_on_demand"]["catalog_available"])


if __name__ == "__main__":
    unittest.main()

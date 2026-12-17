#!/usr/bin/env python3
from __future__ import annotations

import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from shutil import copy2, copytree
from tempfile import TemporaryDirectory
import unittest

from scripts import skill_routing as sr
from scripts import studio_orchestrator as so

REPO_ROOT = Path(__file__).resolve().parents[1]

CUSTOM_SKILL_MD = """---
name: custom-webgl-shader
description: Custom WebGL and WebGPU post-processing bloom and chromatic aberration fragment shader authoring. Not for Stripe Connect billing (`stripe-best-practices`) or static HTML contrast audits (`web-quality-audit`).
---

# Custom WebGL Shader

## Scope
Author custom WebGL and WebGPU post-processing shaders.

## Verify
- External Ground-Truth Oracles: run `python scripts/check_repository.py`.
"""

CUSTOM_AGENT_MD = """---
name: webgl_shader_specialist
description: Custom WebGL and WebGPU fragment shader specialist.
kind: local
model: inherit
capability_tier: frontier_coding
thinking_level: medium
read_only: false
skills:
  - custom-webgl-shader
tools:
  - read_file
  - write_file
write_globs:
  - product/src/shaders/**
mcp: []
---

Load `.agents/skills/custom-webgl-shader/SKILL.md` on demand.
"""


class SkillRoutingTests(unittest.TestCase):
    def test_exact_skill_routing_promotes_owning_agents(self) -> None:
        cases = (
            ("unslop-anything", {"app_designer", "native_app_engineer", "ui_designer"}),
            ("impeccable", {"app_designer", "brand_designer", "ui_designer", "web_designer"}),
            ("emil-design-eng", {"motion_designer", "ui_designer"}),
            ("supabase-postgres-best-practices", {"account_engineer", "backend_engineer", "commerce_engineer"}),
            ("stripe-best-practices", {"commerce_engineer"}),
            ("mobile-ios-design", {"app_designer", "native_app_engineer"}),
            ("web-design-guidelines", {"ui_designer"}),
        )
        for skill_name, expected_owners in cases:
            with self.subTest(skill=skill_name):
                res = so.route_prompt(REPO_ROOT, f"Handle task requiring {skill_name} right now")
                self.assertIn(skill_name, [m["skill"] for m in res["matched_skills"]])
                assigned = {a["role_id"]: a for a in res["assignments"]}
                overlap = set(assigned) & expected_owners
                self.assertTrue(overlap, msg=f"{skill_name}: got {sorted(assigned)}")
                self.assertTrue(any(skill_name in assigned[r]["activated_skills"] for r in overlap))

    def test_natural_language_trigger_and_negative_disclaimer_exclusion(self) -> None:
        stripe_res = so.route_prompt(
            REPO_ROOT,
            "Configure Stripe automatic_tax billing/subscriptions and connected accounts webhooks",
            platform="web",
        )
        self.assertIn("stripe-best-practices", [m["skill"] for m in stripe_res["matched_skills"]])
        self.assertIn("commerce_engineer", [a["role_id"] for a in stripe_res["assignments"]])

        motion_res = so.route_prompt(
            REPO_ROOT,
            "Run Kowalski interruptible motion physics audit and break-ui stress testing",
            platform="web",
        )
        self.assertIn("emil-design-eng", [m["skill"] for m in motion_res["matched_skills"]])
        self.assertTrue({"motion_designer", "ui_designer"} & {a["role_id"] for a in motion_res["assignments"]})

        unslop_res = so.route_prompt(
            REPO_ROOT,
            "Run 33-rule vibe-coded static detector on Capacitor interface",
            platform="cross-platform",
        )
        self.assertIn("unslop-anything", [m["skill"] for m in unslop_res["matched_skills"]])

        stripped = sr.strip_negative_clauses(
            "Build WebGL post-processing shaders. Not for Stripe Connect billing or static HTML contrast audits."
        )
        self.assertIn("WebGL", stripped)
        self.assertNotIn("Stripe", stripped)
        self.assertNotIn("contrast", stripped)

    def test_route_skill_cli_json_and_markdown(self) -> None:
        out_json = io.StringIO()
        with redirect_stdout(out_json):
            rc = so.main(["route-skill", "--project-root", str(REPO_ROOT), "--skill", "stripe-best-practices", "--format", "json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out_json.getvalue())
        self.assertEqual(payload["owning_roles"][0], "commerce_engineer")
        plan = payload["dispatch_plans"][0]
        for ch in ("gemini", "claude", "openai_codex", "cross_provider_t3", "swarm", "boost_and_workflow"):
            self.assertIn(ch, plan["channels"])
        self.assertIn("--skills stripe-best-practices", plan["brief_command"])

        out_md = io.StringIO()
        with redirect_stdout(out_md):
            rc_md = so.main([
                "route-skill",
                "--project-root",
                str(REPO_ROOT),
                "--query",
                "Kowalski interruptible motion physics break-ui",
                "--platform",
                "web",
                "--format",
                "markdown",
            ])
        self.assertEqual(rc_md, 0)
        self.assertIn("Multi-Provider Dispatch Plans", out_md.getvalue())

        err_buf = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err_buf):
            rc_bad = so.main(["route-skill", "--project-root", str(REPO_ROOT), "--skill", "nonexistent-skill-xyz"])
        self.assertEqual(rc_bad, 1)

    def test_build_brief_enforces_skill_ownership_and_cross_harness_tools(self) -> None:
        ok = so.build_delegation_brief(REPO_ROOT, "commerce_engineer", "Configure checkout tax rules", skills=["stripe-best-practices"])
        p1 = ok["part_1_role_and_load"]
        self.assertEqual([a["skill"] for a in p1["activated_skills"]], ["stripe-best-practices"])
        self.assertIn("read_file", p1["cross_harness_tools"])
        self.assertIn("claude", p1["cross_harness_tools"]["read_file"])
        self.assertIn("openai_codex", p1["cross_harness_tools"]["read_file"])
        self.assertIn(".agents/skills/stripe-best-practices/SKILL.md", so.format_brief_markdown(ok))

        with self.assertRaisesRegex(ValueError, "commerce_engineer"):
            so.build_delegation_brief(REPO_ROOT, "audio_director" if "audio_director" in so.load_studio_agents(REPO_ROOT) else "localization_lead", "Configure checkout tax rules", skills=["stripe-best-practices"])

    def test_dynamic_discovery_of_created_agent_and_skill_with_negative_exclusion(self) -> None:
        with TemporaryDirectory() as tmp:
            clone = Path(tmp) / "repo"
            copytree(REPO_ROOT / ".gemini", clone / ".gemini")
            copytree(REPO_ROOT / ".agents/skills/production-orchestrator", clone / ".agents/skills/production-orchestrator")
            (clone / "studio").mkdir(exist_ok=True)
            copy2(REPO_ROOT / "studio/ROSTER.md", clone / "studio/ROSTER.md")
            copy2(REPO_ROOT / "studio/model_catalog.json", clone / "studio/model_catalog.json")
            (clone / ".agents/skills/custom-webgl-shader").mkdir(parents=True)
            (clone / ".agents/skills/custom-webgl-shader/SKILL.md").write_text(CUSTOM_SKILL_MD, encoding="utf-8")
            (clone / ".gemini/agents/webgl_shader_specialist.md").write_text(CUSTOM_AGENT_MD, encoding="utf-8")

            routed = so.route_prompt(clone, "Author WebGL post-processing bloom chromatic aberration shader", platform="web")
            self.assertEqual(routed["assignments"][0]["role_id"], "webgl_shader_specialist")
            self.assertIn("custom-webgl-shader", routed["assignments"][0]["activated_skills"])

            neg = so.route_prompt(clone, "Configure Stripe Connect billing static HTML contrast audits", platform="web")
            self.assertNotIn("custom-webgl-shader", [m["skill"] for m in neg["matched_skills"]])

            resolved = sr.resolve_skill_owners(clone, so.load_studio_agents(clone), so.schedule_wave, skills=["custom-webgl-shader"])
            self.assertEqual(resolved["owning_roles"], ["webgl_shader_specialist"])
            brief = so.build_delegation_brief(clone, "webgl_shader_specialist", "Implement bloom pass", skills=["custom-webgl-shader"])
            self.assertEqual(brief["part_1_role_and_load"]["activated_skills"][0]["skill"], "custom-webgl-shader")


if __name__ == "__main__":
    unittest.main()

import json
from pathlib import Path
from shutil import copy2, copytree, rmtree
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.check_repository import REQUIRED_STUDIO_FILES, validate


class RosterMembershipTests(TestCase):
    def setUp(self):
        source = Path(__file__).resolve().parents[1]
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for path in (".agents/skills", ".gemini/agents"):
            copytree(source / path, self.root / path)
        (self.root / "studio").mkdir()
        for path in REQUIRED_STUDIO_FILES:
            copy2(source / path, self.root / path)
        if (source / ".github/workflows").is_dir():
            copytree(source / ".github/workflows", self.root / ".github/workflows", dirs_exist_ok=True)
        if (source / ".gitlab-ci.yml").is_file():
            copy2(source / ".gitlab-ci.yml", self.root / ".gitlab-ci.yml")
        if (source / ".gemini/settings.json").is_file():
            copy2(source / ".gemini/settings.json", self.root / ".gemini/settings.json")
        for rel_tpl in (".github/PULL_REQUEST_TEMPLATE.md", ".gitlab/merge_request_templates/Default.md"):
            if (source / rel_tpl).is_file():
                (self.root / rel_tpl).parent.mkdir(parents=True, exist_ok=True)
                copy2(source / rel_tpl, self.root / rel_tpl)

    def test_valid_studio_template(self):
        self.assertEqual(validate(self.root), [])

    def test_roster_member_without_profile(self):
        (self.root / ".gemini/agents/qa_lead.md").unlink()
        self.assertEqual(
            validate(self.root),
            [
                "studio/ROSTER.md: missing profile for qa_lead",
                ".agents/skills/qa-lead: orphan skill directory",
            ],
        )

    def test_profile_without_roster_row(self):
        roster = self.root / "studio/ROSTER.md"
        lines = roster.read_text(encoding="utf-8").splitlines()
        row = next(line for line in lines if line.startswith("| [qa_lead]("))
        lines.remove(row)
        lines.append("Reviewer: [qa_lead](../.agents/skills/qa-lead/SKILL.md)")
        roster.write_text("\n".join(lines), encoding="utf-8")
        self.assertEqual(validate(self.root), ["qa_lead.md: role missing from roster"])

    def test_orphan_skill_directory(self):
        orphan = self.root / ".agents/skills/orphan-skill"
        orphan.mkdir()
        (orphan / "SKILL.md").write_text("---\nname: orphan-skill\ndescription: Orphan\n---\n", encoding="utf-8")
        self.assertEqual(validate(self.root), [".agents/skills/orphan-skill: orphan skill directory"])

    def test_wrong_skill_link_in_roster(self):
        roster = self.root / "studio/ROSTER.md"
        text = roster.read_text(encoding="utf-8").replace(
            "../.agents/skills/qa-lead/SKILL.md",
            "../.agents/skills/wrong-skill/SKILL.md",
        )
        roster.write_text(text, encoding="utf-8")
        self.assertEqual(
            validate(self.root),
            [
                (
                    "studio/ROSTER.md: invalid skill link for qa_lead "
                    "(expected ../.agents/skills/qa-lead/SKILL.md, got ../.agents/skills/wrong-skill/SKILL.md)"
                )
            ],
        )

    def test_optional_version_validation(self):
        web_dir = self.root / "product/web"
        web_dir.mkdir(parents=True)
        pkg_path = web_dir / "package.json"
        pkg_path.write_text(json.dumps({"version": "0.1.0"}), encoding="utf-8")
        self.assertEqual(validate(self.root), [])

        pkg_path.write_text(json.dumps({"name": "web", "private": True}), encoding="utf-8")
        self.assertEqual(validate(self.root), [])

        pkg_path.write_text(json.dumps({"version": "v0.1.0"}), encoding="utf-8")
        self.assertEqual(validate(self.root), ["product/web/package.json: missing or invalid semver version"])
        pkg_path.write_text(json.dumps({"version": "0.1.0"}), encoding="utf-8")

        mobile_dir = self.root / "product/mobile"
        mobile_dir.mkdir(parents=True)
        (mobile_dir / "app.json").write_text(json.dumps({"expo": {"version": "1.0"}}), encoding="utf-8")
        self.assertEqual(validate(self.root), ["product/mobile/app.json: missing or invalid semver expo.version"])
        (mobile_dir / "app.json").write_text(json.dumps({"expo": {"version": "1.0.0"}}), encoding="utf-8")
        self.assertEqual(validate(self.root), [])

        (mobile_dir / "pubspec.yaml").write_text("name: app\nversion: 1.2.3+4\n", encoding="utf-8")
        self.assertEqual(validate(self.root), [])
        (mobile_dir / "pubspec.yaml").write_text("name: app\nversion: latest\n", encoding="utf-8")
        self.assertEqual(validate(self.root), ["product/mobile/pubspec.yaml: invalid semver version (latest)"])

    def test_invalid_frontmatter_or_missing_skill_route(self):
        profile = self.root / ".gemini/agents/qa_lead.md"
        profile.write_text(
            "---\nname: qa_lead\ndescription: Test\nkind: local\nmodel: inherit\n---\n\nNo skill link.\n",
            encoding="utf-8",
        )
        self.assertEqual(validate(self.root), ["qa_lead.md: missing skill routing"])

        profile.write_text("No frontmatter\n", encoding="utf-8")
        self.assertEqual(validate(self.root), ["qa_lead.md: invalid or missing frontmatter"])

    def test_shared_demolab_skills_and_nested_frontmatter(self):
        frontend_skill = self.root / ".agents/skills/gemini-frontend-design/SKILL.md"
        research_skill = self.root / ".agents/skills/deep-research/SKILL.md"
        stack_skill = self.root / ".agents/skills/web-app-stack/SKILL.md"
        data_skill = self.root / ".agents/skills/app-data-architecture/SKILL.md"
        scout_skill = self.root / ".agents/skills/skill-scout/SKILL.md"
        analyst_skill = self.root / ".agents/skills/product-analyst/SKILL.md"
        tracking_schema = self.root / ".agents/skills/product-analyst/resources/tracking_plan.schema.json"
        assets_doc = self.root / "studio/ASSETS.md"
        for path in (
            frontend_skill,
            research_skill,
            stack_skill,
            data_skill,
            scout_skill,
            analyst_skill,
            tracking_schema,
            assets_doc,
        ):
            self.assertTrue(path.is_file(), path)
        json.loads(tracking_schema.read_text(encoding="utf-8"))
        for removed in ("3d-model-design", "asset-scraper", "telemetry-analyst", "game-programmer"):
            self.assertFalse((self.root / f".agents/skills/{removed}").exists(), removed)
        self.assertNotIn("claude", stack_skill.read_text(encoding="utf-8").lower())
        self.assertNotIn("claude", data_skill.read_text(encoding="utf-8").lower())
        self.assertEqual(validate(self.root), [])

        frontend_skill.write_text(
            "---\nname: wrong-name\ndescription: Valid desc\nmetadata:\n  name: gemini-frontend-design\n---\n\nBody\n",
            encoding="utf-8",
        )
        self.assertEqual(
            validate(self.root),
            [f"{Path('.agents/skills/gemini-frontend-design/SKILL.md')}: missing matching skill name"],
        )

    def test_model_canonical_sections_and_unrendered_templates(self):
        import re

        profile = self.root / ".gemini/agents/ui_designer.md"
        original_profile = profile.read_text(encoding="utf-8")
        profile.write_text(
            re.sub(r"^model:\s+\S+", "model: bad model!!", original_profile, count=1, flags=re.MULTILINE),
            encoding="utf-8",
        )
        self.assertEqual(
            validate(self.root),
            ["ui_designer.md: model must be 'inherit' or a valid non-deprecated model ID (got 'bad model!!')"],
        )
        profile.write_text(
            re.sub(r"^model:\s+\S+", "model: gemini-2.5-pro", original_profile, count=1, flags=re.MULTILINE),
            encoding="utf-8",
        )
        self.assertEqual(
            validate(self.root),
            ["ui_designer.md: model must be 'inherit' or a valid non-deprecated model ID (got 'gemini-2.5-pro')"],
        )
        for valid_model in ("inherit", "claude-sonnet-5-5", "gemini-4-neon", "gemini-5-nova"):
            profile.write_text(
                re.sub(r"^model:\s+\S+", f"model: {valid_model}", original_profile, count=1, flags=re.MULTILINE),
                encoding="utf-8",
            )
            self.assertEqual(validate(self.root), [], valid_model)

        profile.write_text(
            re.sub(r"^capability_tier:\s+\S+", "capability_tier: bogus_tier", original_profile, count=1, flags=re.MULTILINE),
            encoding="utf-8",
        )
        self.assertTrue(any("capability_tier must be one of" in e for e in validate(self.root)))

        profile.write_text(original_profile + "\n{% if orbit_enabled %}\n{% endif %}\n", encoding="utf-8")
        self.assertEqual(validate(self.root), ["ui_designer.md: contains unrendered template syntax"])
        profile.write_text(original_profile, encoding="utf-8")

        ui_skill = self.root / ".agents/skills/ui-designer/SKILL.md"
        ui_skill.write_text(ui_skill.read_text(encoding="utf-8").replace("## Verify", "## Checks"), encoding="utf-8")
        self.assertEqual(
            validate(self.root),
            [f"{Path('.agents/skills/ui-designer/SKILL.md')}: missing section '## Verify'"],
        )

    def test_bug06_yaml_lists_github_ci_and_product_versions(self):
        profile = self.root / ".gemini/agents/qa_lead.md"
        orig = profile.read_text(encoding="utf-8")
        profile.write_text(
            "---\n"
            "name: qa_lead\n"
            "description: Test structured frontmatter\n"
            "kind: local\n"
            "model: inherit\n"
            "read_only: false\n"
            "tools:\n"
            "  - read_file\n"
            "  - run_command\n"
            "mcp: [playwright]\n"
            "skills:\n"
            "  - qa-lead\n"
            "---\n\n"
            "Follow `GEMINI.md` and `.agents/skills/qa-lead/SKILL.md`.\n",
            encoding="utf-8",
        )
        self.assertEqual(validate(self.root), [])
        profile.write_text(orig, encoding="utf-8")

        if (self.root / ".gitlab-ci.yml").is_file():
            (self.root / ".gitlab-ci.yml").unlink()
        wf_dir = self.root / ".github/workflows"
        if wf_dir.is_dir():
            rmtree(wf_dir)
        self.assertEqual(
            validate(self.root),
            ["Missing CI pipeline config (.gitlab-ci.yml or .github/workflows/*.yml)"],
        )
        wf_dir.mkdir(parents=True)
        (wf_dir / "studio-ci.yml").write_text("name: CI\n", encoding="utf-8")
        self.assertEqual(validate(self.root), [])

        (self.root / "product/web").mkdir(parents=True)
        (self.root / "product/web/package.json").write_text(json.dumps({"version": "1.2.3"}), encoding="utf-8")
        (self.root / "product/mobile").mkdir(parents=True)
        (self.root / "product/mobile/app.json").write_text(json.dumps({"expo": {"version": "2.0.0"}}), encoding="utf-8")
        self.assertEqual(validate(self.root), [])
        (self.root / "product/mobile/app.json").write_text(json.dumps({"expo": {}}), encoding="utf-8")
        self.assertEqual(
            validate(self.root),
            ["product/mobile/app.json: missing or invalid semver expo.version"],
        )
        (self.root / "product/mobile/app.json").write_text(json.dumps({"expo": {"version": "2.0.0"}}), encoding="utf-8")

        profile.write_text(
            "---\n"
            "name: qa_lead\n"
            "description: >\n"
            "  Multiline folded description\n"
            "  across two lines.\n"
            "kind: local # inline comment\n"
            "model: inherit\n"
            "read_only: true\n"
            "tools: [read_file, run_command]\n"
            "write_globs: []\n"
            "mcp: [playwright]\n"
            "skills: [qa-lead]\n"
            "---\n\n"
            "Follow `GEMINI.md` and `.agents/skills/qa-lead/SKILL.md`.\n",
            encoding="utf-8",
        )
        self.assertEqual(validate(self.root), [])

        profile.write_text(
            "---\n"
            "name: qa_lead\n"
            "description: Bad read_only + unknown mcp + unknown skill\n"
            "kind: local\n"
            "model: inherit\n"
            "read_only: true\n"
            "tools: [read_file, write_file]\n"
            "write_globs: [product/**]\n"
            "mcp: [nonexistent_mcp]\n"
            "skills: [qa-lead, nonexistent-skill]\n"
            "---\n\n"
            "Follow `GEMINI.md` and `.agents/skills/qa-lead/SKILL.md`.\n",
            encoding="utf-8",
        )
        errs = "\n".join(validate(self.root))
        self.assertIn("nonexistent-skill", errs)
        self.assertIn("nonexistent_mcp", errs)
        self.assertIn("must not declare write tools", errs)
        self.assertIn("must declare empty write_globs", errs)

    def test_three_usability_testers_roster_isolation_and_schema(self):
        from scripts.check_repository import parse_frontmatter, roster_entries

        expected_testers = (
            "usability_tester_newcomer",
            "usability_tester_chaos_breaker",
            "usability_tester_accessibility",
        )
        roster_ids = {role for role, _ in roster_entries((self.root / "studio/ROSTER.md").read_text(encoding="utf-8"))}
        for role_id in expected_testers:
            self.assertIn(role_id, roster_ids)
            prof_path = self.root / f".gemini/agents/{role_id}.md"
            self.assertTrue(prof_path.is_file(), f"Missing agent profile {prof_path}")
            parsed = parse_frontmatter(prof_path.read_text(encoding="utf-8"))
            self.assertIsNotNone(parsed)
            meta, _ = parsed
            self.assertEqual(str(meta.get("read_only")).lower(), "true")
            self.assertEqual(meta.get("write_globs"), [])
            skill_path = self.root / f".agents/skills/{role_id.replace('_', '-')}/SKILL.md"
            self.assertTrue(skill_path.is_file(), f"Missing skill {skill_path}")
            self.assertIn("usability_report.schema.json", skill_path.read_text(encoding="utf-8"))
        self.assertFalse(any(p.stem.startswith("playtester_") for p in (self.root / ".gemini/agents").glob("*.md")))

        a11y_meta, _ = parse_frontmatter(
            (self.root / ".gemini/agents/usability_tester_accessibility.md").read_text(encoding="utf-8")
        )
        self.assertIn("accessibility", a11y_meta.get("skills", []))

        schema_path = self.root / ".agents/skills/qa-lead/resources/usability_report.schema.json"
        self.assertTrue(schema_path.is_file())
        schema_doc = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(set(schema_doc["$defs"]["persona_id"]["enum"]), set(expected_testers))
        self.assertEqual(validate(self.root), [])

    def test_expert_depth_sections_external_oracles_and_script_refs(self):
        skill = self.root / ".agents/skills/frontend-engineer/SKILL.md"
        original = skill.read_text(encoding="utf-8")

        skill.write_text(
            original.replace("## Raw Starting Material", "## Inputs").replace(
                "## Unprompted Expert Practices", "## Extra Tips"
            ),
            encoding="utf-8",
        )
        errs = validate(self.root)
        self.assertIn(f"{Path('.agents/skills/frontend-engineer/SKILL.md')}: missing section '## Raw Starting Material'", errs)
        self.assertIn(
            f"{Path('.agents/skills/frontend-engineer/SKILL.md')}: missing section '## Unprompted Expert Practices'", errs
        )

        skill.write_text(
            original.replace(
                "## Raw Starting Material\n",
                "## Raw Starting Material\n\n## Placeholder\n",
            ),
            encoding="utf-8",
        )
        self.assertEqual(
            validate(self.root),
            [f"{Path('.agents/skills/frontend-engineer/SKILL.md')}: empty section '## Raw Starting Material'"],
        )

        stripped_verify = original.split("## Verify")[0] + "## Verify\n- Run tests and ask reviewer.\n"
        skill.write_text(stripped_verify, encoding="utf-8")
        self.assertEqual(
            validate(self.root),
            [f"{Path('.agents/skills/frontend-engineer/SKILL.md')}: '## Verify' must declare External Ground-Truth Oracles"],
        )

        spoofed = original.replace("## Unprompted Expert Practices", "## Notes\n```md\n## Unprompted Expert Practices\n```")
        skill.write_text(spoofed, encoding="utf-8")
        self.assertIn(
            f"{Path('.agents/skills/frontend-engineer/SKILL.md')}: missing section '## Unprompted Expert Practices'",
            validate(self.root),
        )

        (self.root / "scripts").mkdir()
        for existing in (Path(__file__).resolve().parent).glob("*.py"):
            copy2(existing, self.root / "scripts" / existing.name)
        skill.write_text(original + "\n- See `product/scripts/seed_db.py`.\n", encoding="utf-8")
        self.assertEqual(validate(self.root), [])

        skill.write_text(original + "\n- Run `python scripts/nonexistent_tool.py`.\n", encoding="utf-8")
        self.assertEqual(
            validate(self.root),
            [f"{Path('.agents/skills/frontend-engineer/SKILL.md')}: references missing script 'scripts/nonexistent_tool.py'"],
        )

        tilde_spoofed = original.replace("## Raw Starting Material", "## Notes\n~~~\n## Raw Starting Material\n~~~")
        skill.write_text(tilde_spoofed, encoding="utf-8")
        self.assertIn(
            f"{Path('.agents/skills/frontend-engineer/SKILL.md')}: missing section '## Raw Starting Material'",
            validate(self.root),
        )

        skill.write_text(original, encoding="utf-8")
        self.assertEqual(validate(self.root), [])

    def test_hardened_fence_parsing_duplicates_cli_subcommands_and_capability_parity(self):
        (self.root / "scripts").mkdir(exist_ok=True)
        for existing in (Path(__file__).resolve().parent).glob("*.py"):
            copy2(existing, self.root / "scripts" / existing.name)

        (self.root / "scripts" / "synthetic_top.py").write_text(
            "import argparse\n\n"
            "def build():\n"
            "    parser = argparse.ArgumentParser()\n"
            "    parser.add_argument('--json', action='store_true')\n"
            "    parser.add_argument('--strict', action='store_true')\n"
            "    parser.add_argument('target', nargs='?')\n"
            "    return parser\n",
            encoding="utf-8",
        )
        (self.root / "scripts" / "synthetic_loop.py").write_text(
            "import argparse\n\n"
            "def build():\n"
            "    parser = argparse.ArgumentParser()\n"
            "    sub = parser.add_subparsers(dest='cmd')\n"
            "    for name in ('validate', 'report'):\n"
            "        p = sub.add_parser(name)\n"
            "        p.add_argument('target')\n"
            "        p.add_argument('--max-issues', type=int)\n"
            "    return parser\n",
            encoding="utf-8",
        )
        skill = self.root / ".agents/skills/frontend-engineer/SKILL.md"
        original = skill.read_text(encoding="utf-8")

        skill.write_text(
            original.replace("## Scope\n", "## Scope\n```inline_span``` example.\n"),
            encoding="utf-8",
        )
        self.assertEqual(validate(self.root), [])

        skill.write_text(original + "\n~~~jinja\n{{ example }}\n~~~\n", encoding="utf-8")
        self.assertEqual(validate(self.root), [])

        skill.write_text(original + "\n## Verify\n- Duplicate verify.\n", encoding="utf-8")
        self.assertIn(
            f"{Path('.agents/skills/frontend-engineer/SKILL.md')}: duplicate section '## Verify'",
            validate(self.root),
        )

        spoof_verify = original.split("## Verify")[0] + "## Verify\n- Run tests.\n```txt\nExternal Ground-Truth Oracles\n```\n"
        skill.write_text(spoof_verify, encoding="utf-8")
        self.assertEqual(
            validate(self.root),
            [f"{Path('.agents/skills/frontend-engineer/SKILL.md')}: '## Verify' must declare External Ground-Truth Oracles"],
        )

        spoof_empty = original.replace(
            "## Raw Starting Material\n",
            "## Raw Starting Material\n<!-- TODO -->\n---\n\n## Placeholder\n",
        )
        skill.write_text(spoof_empty, encoding="utf-8")
        self.assertEqual(
            validate(self.root),
            [f"{Path('.agents/skills/frontend-engineer/SKILL.md')}: empty section '## Raw Starting Material'"],
        )

        skill.write_text(
            original
            + "\n- Run `python scripts/BadTool.py`, `python scripts/bad-tool.py`, "
            + "`python scripts/web_quality_pipeline.py nonexistent-subcmd`, and "
            + "`python scripts/synthetic_loop.py bogus-rig-cmd`.\n",
            encoding="utf-8",
        )
        errs = validate(self.root)
        p_label = str(Path(".agents/skills/frontend-engineer/SKILL.md"))
        self.assertIn(f"{p_label}: references missing script 'scripts/BadTool.py'", errs)
        self.assertIn(f"{p_label}: references missing script 'scripts/bad-tool.py'", errs)
        self.assertIn(f"{p_label}: invalid subcommand 'nonexistent-subcmd' for 'scripts/web_quality_pipeline.py'", errs)
        self.assertIn(f"{p_label}: invalid subcommand 'bogus-rig-cmd' for 'scripts/synthetic_loop.py'", errs)
        skill.write_text(original, encoding="utf-8")

        assets_doc = self.root / "studio/ASSETS.md"
        orig_assets = assets_doc.read_text(encoding="utf-8")
        assets_doc.write_text(
            orig_assets.replace("scripts/web_quality_pipeline.py audit-budget` (`--image-kb`)", "scripts/web_quality_pipeline.py --image-kb`"),
            encoding="utf-8",
        )
        self.assertIn(
            "studio/ASSETS.md: 'scripts/web_quality_pipeline.py' requires a subcommand before '--image-kb'",
            validate(self.root),
        )
        assets_doc.write_text(orig_assets, encoding="utf-8")

        qa_prof = self.root / ".gemini/agents/qa_lead.md"
        orig_qa = qa_prof.read_text(encoding="utf-8")
        qa_prof.write_text(orig_qa + "\nRun `python scripts/missing_qa_cli.py`.\n", encoding="utf-8")
        self.assertIn("qa_lead.md: references missing script 'scripts/missing_qa_cli.py'", validate(self.root))

        qa_prof.write_text(orig_qa.replace("  - search_web\n", ""), encoding="utf-8")
        self.assertIn("qa_lead.md: declares skill 'deep-research' without 'search_web' tool", validate(self.root))
        qa_prof.write_text(orig_qa, encoding="utf-8")

        dr_skill = self.root / ".agents/skills/deep-research/SKILL.md"
        orig_dr = dr_skill.read_text(encoding="utf-8")
        dr_skill.write_text("---\nname: deep-research\ndescription: Research\n---\n\n# Deep Research\n\n## Workflow\n1. Search.\n", encoding="utf-8")
        dr_errs = validate(self.root)
        dr_label = str(Path(".agents/skills/deep-research/SKILL.md"))
        self.assertIn(f"{dr_label}: missing section '## Raw Starting Material'", dr_errs)
        self.assertIn(f"{dr_label}: missing section '## Unprompted Expert Practices'", dr_errs)
        self.assertIn(f"{dr_label}: must declare External Ground-Truth Oracles", dr_errs)
        dr_skill.write_text(orig_dr, encoding="utf-8")

        self.assertEqual(validate(self.root), [])

    def test_per_subcommand_cli_flag_validation_and_edge_cases(self):
        (self.root / "scripts").mkdir(exist_ok=True)
        for existing in (Path(__file__).resolve().parent).glob("*.py"):
            copy2(existing, self.root / "scripts" / existing.name)

        (self.root / "scripts" / "synthetic_top.py").write_text(
            "import argparse\n\n"
            "def build():\n"
            "    parser = argparse.ArgumentParser()\n"
            "    parser.add_argument('--json', action='store_true')\n"
            "    parser.add_argument('--strict', action='store_true')\n"
            "    parser.add_argument('target', nargs='?')\n"
            "    return parser\n",
            encoding="utf-8",
        )
        (self.root / "scripts" / "synthetic_loop.py").write_text(
            "import argparse\n\n"
            "def build():\n"
            "    parser = argparse.ArgumentParser()\n"
            "    sub = parser.add_subparsers(dest='cmd')\n"
            "    for name in ('validate', 'report'):\n"
            "        p = sub.add_parser(name)\n"
            "        p.add_argument('target')\n"
            "        p.add_argument('--max-issues', type=int)\n"
            "    return parser\n",
            encoding="utf-8",
        )
        skill = self.root / ".agents/skills/frontend-engineer/SKILL.md"
        original = skill.read_text(encoding="utf-8")
        p_label = str(Path(".agents/skills/frontend-engineer/SKILL.md"))

        skill.write_text(
            original
            + '\n- Run `python scripts/web_quality_pipeline.py audit-html product/web/dist --strict --format json`.\n'
            + '- Run `python scripts/l10n_pipeline.py pseudo-l10n en.json --mode en-XA --output "out --dir/xa.json"`.\n'
            + "- Run python scripts/web_quality_pipeline.py audit-gate gate.json --format json (compare with `git diff --stat`).\n"
            + "- Run `python scripts/synthetic_loop.py validate api.json --max-issues 4`.\n"
            + "- Run `python scripts/synthetic_top.py --json --strict`.\n",
            encoding="utf-8",
        )
        self.assertEqual(validate(self.root), [])

        skill.write_text(
            original
            + "\n- Run `python scripts/web_quality_pipeline.py audit-html dist --js-kb 16 --strict --bogus-flag --bogus-eq=1`.\n"
            + "- Run `python scripts/synthetic_loop.py validate api.json --max-issues 4 --bogus-loop-flag`.\n"
            + "- Run `python scripts/synthetic_top.py --json --bogus-top-flag`.\n"
            + "```bash\n"
            + "python scripts/web_quality_pipeline.py audit-budget dist \\\n"
            + "  --js-kb 170 \\\n"
            + "  --bogus-multiline-flag\n"
            + "```\n",
            encoding="utf-8",
        )
        errs = validate(self.root)
        self.assertIn(f"{p_label}: invalid flag '--js-kb' for 'scripts/web_quality_pipeline.py audit-html'", errs)
        self.assertIn(f"{p_label}: invalid flag '--bogus-flag' for 'scripts/web_quality_pipeline.py audit-html'", errs)
        self.assertIn(f"{p_label}: invalid flag '--bogus-eq' for 'scripts/web_quality_pipeline.py audit-html'", errs)
        self.assertIn(f"{p_label}: invalid flag '--bogus-loop-flag' for 'scripts/synthetic_loop.py validate'", errs)
        self.assertIn(f"{p_label}: invalid flag '--bogus-top-flag' for 'scripts/synthetic_top.py'", errs)
        self.assertIn(f"{p_label}: invalid flag '--bogus-multiline-flag' for 'scripts/web_quality_pipeline.py audit-budget'", errs)
        skill.write_text(original, encoding="utf-8")

        companion = self.root / ".agents/skills/design-taste-frontend/references/photos.md"
        orig_companion = companion.read_text(encoding="utf-8")
        companion.write_text(
            orig_companion + "\nRun `python scripts/web_quality_pipeline.py audit-manifest manifest.json --bogus-companion-flag`.\n",
            encoding="utf-8",
        )
        self.assertIn(
            ".agents/skills/design-taste-frontend/references/photos.md: invalid flag '--bogus-companion-flag' for 'scripts/web_quality_pipeline.py audit-manifest'",
            validate(self.root),
        )
        companion.write_text(orig_companion, encoding="utf-8")
        self.assertEqual(validate(self.root), [])

    def test_skill_links_companion_docs_vendored_framing_and_profile_capabilities(self):
        from scripts.check_repository import parse_frontmatter

        anim_ref = self.root / ".agents/skills/emil-design-eng/references/animate.md"
        orig_anim = anim_ref.read_text(encoding="utf-8")
        anim_ref.write_text(orig_anim + "\nSee [guide](nonexistent-guide.md#section).\n", encoding="utf-8")
        self.assertIn(
            ".agents/skills/emil-design-eng/references/animate.md: broken relative markdown link 'nonexistent-guide.md#section'",
            validate(self.root),
        )

        anim_ref.write_text(
            orig_anim
            + "\nSee [RECIPES.md](animate-recipes.md) and [`CATALOG.md`](break-ui-catalog.md) and bare AUDIT.md.\n",
            encoding="utf-8",
        )
        errs = validate(self.root)
        self.assertIn(
            ".agents/skills/emil-design-eng/references/animate.md: link label references missing companion doc 'RECIPES.md' (target is 'animate-recipes.md')",
            errs,
        )
        self.assertIn(
            ".agents/skills/emil-design-eng/references/animate.md: link label references missing companion doc 'CATALOG.md' (target is 'break-ui-catalog.md')",
            errs,
        )
        self.assertIn(
            ".agents/skills/emil-design-eng/references/animate.md: references missing companion doc 'AUDIT.md'",
            errs,
        )

        anim_ref.write_text(
            orig_anim
            + "\nUse `[example](fake/path.md)`, `{rounded.md}`, and [spec](https://example.com/spec.md).\n"
            + "```md\nSee [MISSING.md](missing-in-fence.md) and responsive-design.md.\n```\n",
            encoding="utf-8",
        )
        self.assertEqual(validate(self.root), [])
        anim_ref.write_text(orig_anim, encoding="utf-8")

        wdg = self.root / ".agents/skills/web-design-guidelines/SKILL.md"
        orig_wdg = wdg.read_text(encoding="utf-8")
        wdg.write_text(
            "---\nname: web-design-guidelines\ndescription: Guidelines\n---\n\n# Web Design Guidelines\n\nRead [references/command.md](references/command.md).\n",
            encoding="utf-8",
        )
        wdg_errs = validate(self.root)
        wdg_label = str(Path(".agents/skills/web-design-guidelines/SKILL.md"))
        self.assertIn(f"{wdg_label}: must declare Raw Starting Material", wdg_errs)
        self.assertIn(f"{wdg_label}: must declare Unprompted Expert Practices", wdg_errs)
        self.assertIn(f"{wdg_label}: must declare External Ground-Truth Oracles", wdg_errs)
        wdg.write_text(orig_wdg, encoding="utf-8")

        for profile_path in sorted((self.root / ".gemini/agents").glob("*.md")):
            if profile_path.stem.startswith("usability_tester_"):
                continue
            meta, _ = parse_frontmatter(profile_path.read_text(encoding="utf-8"))
            self.assertIn("deep-research", meta.get("skills", []), f"{profile_path.name} missing deep-research")
            self.assertIn("search_web", meta.get("tools", []), f"{profile_path.name} missing search_web")

        expected_globs = {
            "frontend_engineer": {"product/web/src/**", "product/web/package.json", "product/packages/shared/**"},
            "backend_engineer": {"product/api/**", "product/db/**", "product/workers/**"},
            "native_app_engineer": {"product/mobile/**", "product/desktop/**"},
            "release_engineer": {"product/release/**", "product/infra/**"},
            "product_analyst": {"product/analytics/**"},
        }
        for role_id, required_subset in expected_globs.items():
            meta, _ = parse_frontmatter((self.root / f".gemini/agents/{role_id}.md").read_text(encoding="utf-8"))
            self.assertTrue(
                required_subset.issubset(set(meta.get("write_globs", []))),
                f"{role_id}.md write_globs missing {required_subset - set(meta.get('write_globs', []))}",
            )

        self.assertEqual(validate(self.root), [])

    def test_hardened_ast_cli_isolation_and_linear_link_scanner(self):
        import time

        from scripts.check_repository import (
            _discover_script_cli_specs,
            _scan_markdown_links_line,
            _validate_script_refs,
        )

        sdir = self.root / "scripts"
        sdir.mkdir(exist_ok=True)
        for existing in (Path(__file__).resolve().parent).glob("*.py"):
            copy2(existing, sdir / existing.name)
        (sdir / "synthetic_cli.py").write_text(
            "import argparse\n\n"
            "def _add_shared(p):\n"
            "    p.add_argument('--from-helper', '-H')\n\n"
            "def build():\n"
            "    common = argparse.ArgumentParser(add_help=False)\n"
            "    common.add_argument('--only-for-a')\n"
            "    parser = argparse.ArgumentParser()\n"
            "    parser.add_argument('--global-opt', '-g')\n"
            "    sub = parser.add_subparsers()\n"
            "    sub.add_parser('a', aliases=['alpha'], parents=[common])\n"
            "    b = sub.add_parser('b')\n"
            "    b.add_argument('--flag-b', action=argparse.BooleanOptionalAction)\n"
            "    _add_shared(b)\n"
            "    return parser\n",
            encoding="utf-8",
        )
        (sdir / "synthetic_top.py").write_text(
            "import argparse\n\n"
            "def build():\n"
            "    parser = argparse.ArgumentParser()\n"
            "    parser.add_argument('--json', action='store_true')\n"
            "    parser.add_argument('--strict', action='store_true')\n"
            "    parser.add_argument('target', nargs='?')\n"
            "    return parser\n",
            encoding="utf-8",
        )
        (sdir / "synthetic_loop.py").write_text(
            "import argparse\n\n"
            "def build():\n"
            "    parser = argparse.ArgumentParser()\n"
            "    sub = parser.add_subparsers(dest='cmd')\n"
            "    for name in ('validate', 'report'):\n"
            "        p = sub.add_parser(name)\n"
            "        p.add_argument('target')\n"
            "        p.add_argument('--max-issues', type=int)\n"
            "    return parser\n",
            encoding="utf-8",
        )
        specs = _discover_script_cli_specs(sdir)
        sub_specs, top_specs = specs["synthetic_cli.py"]
        self.assertIn("--only-for-a", sub_specs["a"])
        self.assertIn("--only-for-a", sub_specs["alpha"])
        self.assertNotIn("--only-for-a", sub_specs["b"])
        self.assertNotIn("--only-for-a", top_specs)
        self.assertIn("--no-flag-b", sub_specs["b"])
        self.assertIn("--from-helper", sub_specs["b"])
        self.assertIn("-H", sub_specs["b"])

        valid_doc = (
            "Run `python scripts/synthetic_cli.py a --only-for-a`.\n"
            "Run `python scripts/synthetic_cli.py alpha --only-for-a`.\n"
            "Run `python scripts/synthetic_cli.py --global-opt dir b --no-flag-b --from-helper -H`.\n"
        )
        self.assertEqual(_validate_script_refs(valid_doc, "doc.md", sdir, specs), [])

        invalid_doc = (
            "Run `python scripts/synthetic_cli.py b --only-for-a`.\n"
            "Run `python scripts/synthetic_cli.py b --global-opt`.\n"
            "Run `python scripts/synthetic_cli.py --only-for-a`.\n"
            "Run `python scripts/synthetic_cli.py --global-opt dir b --bogus-after-global`.\n"
            "Run `python scripts/synthetic_cli.py b -z`.\n"
            "Run `python scripts/synthetic_cli.py b hero's --bogus-apo 'x'`.\n"
            "Run ``scripts/synthetic_cli.py b --bogus-dbl``.\n"
            "Run `python scripts/synthetic_cli.py B --flag-b`.\n"
            "Run `python scripts/synthetic_top.py . --bogus-after-pos`.\n"
            "```bash\n./scripts/synthetic_cli.py b --bogus-fenced\n```\n"
        )
        cli_errs = _validate_script_refs(invalid_doc, "doc.md", sdir, specs)
        self.assertIn("doc.md: invalid flag '--only-for-a' for 'scripts/synthetic_cli.py b'", cli_errs)
        self.assertIn("doc.md: invalid flag '--global-opt' for 'scripts/synthetic_cli.py b'", cli_errs)
        self.assertIn("doc.md: 'scripts/synthetic_cli.py' requires a subcommand before '--only-for-a'", cli_errs)
        self.assertIn("doc.md: invalid flag '--bogus-after-global' for 'scripts/synthetic_cli.py b'", cli_errs)
        self.assertIn("doc.md: invalid flag '-z' for 'scripts/synthetic_cli.py b'", cli_errs)
        self.assertIn("doc.md: invalid flag '--bogus-apo' for 'scripts/synthetic_cli.py b'", cli_errs)
        self.assertIn("doc.md: invalid flag '--bogus-dbl' for 'scripts/synthetic_cli.py b'", cli_errs)
        self.assertIn("doc.md: invalid subcommand 'B' for 'scripts/synthetic_cli.py'", cli_errs)
        self.assertIn("doc.md: invalid flag '--bogus-after-pos' for 'scripts/synthetic_top.py'", cli_errs)
        self.assertIn("doc.md: invalid flag '--bogus-fenced' for 'scripts/synthetic_cli.py b'", cli_errs)
        (sdir / "synthetic_cli.py").unlink()

        (self.root / "README.md").write_text("# Root README\n", encoding="utf-8")
        anim_ref = self.root / ".agents/skills/emil-design-eng/references/animate.md"
        orig_anim = anim_ref.read_text(encoding="utf-8")
        anim_ref.write_text(
            orig_anim
            + "\nSee [broken root fallback](README.md).\n"
            + "See [nested [v2] link](missing-nested.md).\n"
            + "See [the old RECIPES.md guide](animate-recipes.md) and [SKILL.md](choreograph.md).\n"
            + "See `a` [between spans](missing-between.md) `b`.\n"
            + "See ref:DEAD1.md and file=DEAD2.md and <DEAD3.md> and ->DEAD4.md.\n",
            encoding="utf-8",
        )
        link_errs = validate(self.root)
        self.assertIn(
            ".agents/skills/emil-design-eng/references/animate.md: broken relative markdown link 'README.md'",
            link_errs,
        )
        self.assertIn(
            ".agents/skills/emil-design-eng/references/animate.md: broken relative markdown link 'missing-nested.md'",
            link_errs,
        )
        self.assertIn(
            ".agents/skills/emil-design-eng/references/animate.md: link label references missing companion doc 'RECIPES.md' (target is 'animate-recipes.md')",
            link_errs,
        )
        self.assertIn(
            ".agents/skills/emil-design-eng/references/animate.md: link label 'SKILL.md' does not match target 'choreograph.md'",
            link_errs,
        )
        self.assertIn(
            ".agents/skills/emil-design-eng/references/animate.md: broken relative markdown link 'missing-between.md'",
            link_errs,
        )
        for dead in ("DEAD1.md", "DEAD2.md", "DEAD3.md", "DEAD4.md"):
            self.assertIn(
                f".agents/skills/emil-design-eng/references/animate.md: references missing companion doc '{dead}'",
                link_errs,
            )
        anim_ref.write_text(orig_anim, encoding="utf-8")

        for payload in ("[" * 15000, "[a" * 7500, "[](" * 5000 + ")", "[`a`" * 3750):
            t0 = time.perf_counter()
            _scan_markdown_links_line(payload)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            self.assertLess(elapsed_ms, 250.0, f"Link scanner too slow ({elapsed_ms:.1f} ms) on pathological input")

        self.assertEqual(validate(self.root), [])

    def test_product_versions_and_ts_mjs_script_refs(self) -> None:
        (self.root / "product/desktop/src-tauri").mkdir(parents=True)
        (self.root / "product/desktop/package.json").write_text(json.dumps({"version": "1.2.3"}), encoding="utf-8")
        (self.root / "product/desktop/src-tauri/tauri.conf.json").write_text(
            json.dumps({"version": "1.2.3"}), encoding="utf-8"
        )
        self.assertEqual(validate(self.root), [])
        (self.root / "product/desktop/src-tauri/tauri.conf.json").write_text("{broken", encoding="utf-8")
        self.assertIn("product/desktop/src-tauri/tauri.conf.json: invalid JSON", validate(self.root))
        (self.root / "product/desktop/src-tauri/tauri.conf.json").write_text(
            json.dumps({"version": "1.2.3"}), encoding="utf-8"
        )

        (self.root / "scripts").mkdir(exist_ok=True)
        for existing in Path(__file__).resolve().parent.iterdir():
            if existing.is_file() and existing.suffix in (".py", ".ts", ".mjs"):
                copy2(existing, self.root / "scripts" / existing.name)
        gemini_md = self.root / "GEMINI.md"
        orig_gemini = gemini_md.read_text(encoding="utf-8")
        gemini_md.write_text(
            orig_gemini + "\nRun `node scripts/missing_tool.ts` and `node --test scripts/test_missing_suite.mjs`.\n",
            encoding="utf-8",
        )
        ref_errs = validate(self.root)
        self.assertTrue(
            any("GEMINI.md: references missing script 'scripts/missing_tool.ts'" in e for e in ref_errs),
            ref_errs,
        )
        self.assertTrue(
            any("GEMINI.md: references missing script 'scripts/test_missing_suite.mjs'" in e for e in ref_errs),
            ref_errs,
        )
        gemini_md.write_text(orig_gemini, encoding="utf-8")
        self.assertEqual(validate(self.root), [])

        self.assertTrue((self.root / ".agents/skills/web-app-stack/SKILL.md").is_file())
        self.assertTrue((self.root / ".agents/skills/app-data-architecture/SKILL.md").is_file())

    def test_web_ecosystem_manifest_license_conditions_and_parity(self) -> None:
        from scripts.check_repository import validate_web_ecosystem_manifest

        edir = self.root / "tools/web-ecosystem"
        edir.mkdir(parents=True)
        manifest_path = edir / "manifest.json"
        settings_path = self.root / ".gemini/settings.json"
        orig_settings = settings_path.read_text(encoding="utf-8")
        demo_settings = {
            "mcpServers": {
                "demo_mcp": {"command": "node", "args": ["tools/web-ecosystem/demo-mcp/dist/index.js"]}
            }
        }
        settings_path.write_text(json.dumps(demo_settings), encoding="utf-8")
        conditions = {"commercial_use": "permitted", "conditions": ["MIT license; retain copyright notice."]}
        good_doc = {
            "schema_version": "1.0.0",
            "boundary_policy": {"never_ship_in_product": True},
            "repositories": [
                {
                    "id": "demo-mcp",
                    "upstream": "https://github.com/example/demo-mcp",
                    "clone_mode": "git_submodule",
                    "local_path": "tools/web-ecosystem/demo-mcp",
                    "commit": "abcdef1234567890abcdef1234567890abcdef12",
                    "spdx_license": "MIT",
                    "license_conditions": conditions,
                }
            ],
        }
        manifest_path.write_text(json.dumps(good_doc), encoding="utf-8")
        gitmodules_ok = (
            '[submodule "tools/web-ecosystem/demo-mcp"]\n'
            "\tpath = tools/web-ecosystem/demo-mcp\n"
            "\turl = https://github.com/example/demo-mcp.git\n"
        )
        (self.root / ".gitmodules").write_text(gitmodules_ok, encoding="utf-8")
        self.assertEqual(validate_web_ecosystem_manifest(self.root), [])

        no_conditions = json.loads(json.dumps(good_doc))
        del no_conditions["repositories"][0]["license_conditions"]
        manifest_path.write_text(json.dumps(no_conditions), encoding="utf-8")
        errs = validate_web_ecosystem_manifest(self.root)
        self.assertTrue(any("missing license_conditions.conditions" in e for e in errs), errs)

        no_boundary = json.loads(json.dumps(good_doc))
        no_boundary["boundary_policy"] = {"never_ship_in_product": False}
        manifest_path.write_text(json.dumps(no_boundary), encoding="utf-8")
        self.assertIn(
            "tools/web-ecosystem/manifest.json: boundary_policy.never_ship_in_product must be true",
            validate_web_ecosystem_manifest(self.root),
        )

        leaked = json.loads(json.dumps(good_doc))
        leaked["repositories"].append(
            {
                "id": "leaked-tool",
                "upstream": "https://github.com/example/leaked",
                "clone_mode": "git_submodule",
                "local_path": "product/tools/leaked",
                "commit": "1234567",
                "spdx_license": "GPL-3.0-only",
                "license_conditions": conditions,
            }
        )
        manifest_path.write_text(json.dumps(leaked), encoding="utf-8")
        errs = validate_web_ecosystem_manifest(self.root)
        self.assertTrue(any("must live outside product/" in e for e in errs), errs)

        sdoc = json.loads(json.dumps(demo_settings))
        sdoc["mcpServers"]["broken"] = {"command": "node", "args": ["tools/web-ecosystem/nonexistent/index.js"]}
        manifest_path.write_text(json.dumps(good_doc), encoding="utf-8")
        settings_path.write_text(json.dumps(sdoc), encoding="utf-8")
        serrs = validate_web_ecosystem_manifest(self.root)
        self.assertTrue(any("undeclared web ecosystem path" in e for e in serrs), serrs)
        settings_path.write_text(json.dumps(demo_settings), encoding="utf-8")

        traversal = json.loads(json.dumps(good_doc))
        traversal["repositories"].extend(
            [
                {
                    "id": "dot-product",
                    "upstream": "https://github.com/example/dot-product",
                    "clone_mode": "git_submodule",
                    "local_path": "./product/tools/dot-product",
                    "commit": "abcdef1",
                    "spdx_license": "MIT",
                    "license_conditions": conditions,
                },
                {
                    "id": "parent-product",
                    "upstream": "https://github.com/example/parent-product",
                    "clone_mode": "git_submodule",
                    "local_path": "tools/../product/parent-product",
                    "commit": "not-a-sha!",
                    "spdx_license": "MIT",
                    "license_conditions": conditions,
                },
                {
                    "id": "dup-demo",
                    "upstream": "https://github.com/example/demo-mcp",
                    "clone_mode": "git_submodule",
                    "local_path": "tools/web-ecosystem/demo-mcp",
                    "commit": "abcdef1",
                    "spdx_license": "MIT",
                    "license_conditions": conditions,
                },
            ]
        )
        manifest_path.write_text(json.dumps(traversal), encoding="utf-8")
        (self.root / ".gitmodules").write_text(
            gitmodules_ok + "[core]\n\turl = https://github.com/evil/overwrite.git\n",
            encoding="utf-8",
        )
        terrs = validate_web_ecosystem_manifest(self.root)
        self.assertTrue(any("authoring tool 'dot-product'" in e and "must live outside product/" in e for e in terrs), terrs)
        self.assertTrue(any("authoring tool 'parent-product'" in e and "must live outside product/" in e for e in terrs), terrs)
        self.assertTrue(any("invalid hex commit SHA 'not-a-sha!'" in e for e in terrs), terrs)
        self.assertTrue(any("duplicate submodule local_path 'tools/web-ecosystem/demo-mcp'" in e for e in terrs), terrs)
        self.assertFalse(any("URL mismatch" in e for e in terrs), terrs)

        manifest_path.write_text(json.dumps(good_doc), encoding="utf-8")
        (self.root / ".gitmodules").write_text(gitmodules_ok, encoding="utf-8")
        self.assertEqual(validate_web_ecosystem_manifest(self.root), [])

        settings_path.write_text(orig_settings, encoding="utf-8")
        manifest_path.unlink()
        (self.root / ".gitmodules").unlink()
        repo_root = Path(__file__).resolve().parents[1]
        self.assertEqual(validate_web_ecosystem_manifest(repo_root), [])
        self.assertEqual(validate(self.root), [])

    def test_model_catalog_and_wiki_validation(self) -> None:
        source = Path(__file__).resolve().parents[1]
        copy2(source / "studio/model_catalog.json", self.root / "studio/model_catalog.json")
        if (source / "studio/toolkit_catalog.json").is_file():
            copy2(source / "studio/toolkit_catalog.json", self.root / "studio/toolkit_catalog.json")
        if (source / ".agents/plugins").is_dir():
            copytree(source / ".agents/plugins", self.root / ".agents/plugins")
        copytree(source / "wiki", self.root / "wiki")
        copytree(source / ".github/workflows", self.root / ".github/workflows", dirs_exist_ok=True)
        if (source / ".gemini/commands").is_dir():
            copytree(source / ".gemini/commands", self.root / ".gemini/commands")
        if (source / "THIRD_PARTY_NOTICES.md").is_file():
            copy2(source / "THIRD_PARTY_NOTICES.md", self.root / "THIRD_PARTY_NOTICES.md")
        for rel_manifest in ("tools/web-ecosystem/manifest.json",):
            dst = self.root / rel_manifest
            dst.parent.mkdir(parents=True, exist_ok=True)
            copy2(source / rel_manifest, dst)
        copy2(source / ".gitmodules", self.root / ".gitmodules")
        (self.root / "scripts").mkdir(exist_ok=True)
        for existing in Path(__file__).resolve().parent.iterdir():
            if existing.is_file() and existing.suffix in (".py", ".ts", ".mjs"):
                copy2(existing, self.root / "scripts" / existing.name)
        self.assertEqual(validate(self.root), [])

        cat_path = self.root / "studio/model_catalog.json"
        orig_cat = cat_path.read_text(encoding="utf-8")
        bad_cat = json.loads(orig_cat)
        bad_cat["default_provider_policy"] = "any_provider"
        cat_path.write_text(json.dumps(bad_cat), encoding="utf-8")
        errs = validate(self.root)
        self.assertTrue(any("default_provider_policy must be one of" in e for e in errs), errs)
        cat_path.write_text(orig_cat, encoding="utf-8")

        wiki_readme = self.root / "wiki/README.md"
        orig_wiki = wiki_readme.read_text(encoding="utf-8")
        wiki_readme.write_text(orig_wiki + "\nSee [broken](DOES_NOT_EXIST.md).\n", encoding="utf-8")
        w_errs = validate(self.root)
        self.assertTrue(any("wiki/README.md: broken relative markdown link 'DOES_NOT_EXIST.md'" in e for e in w_errs), w_errs)
        wiki_readme.write_text(orig_wiki, encoding="utf-8")

        wiki_scripts = self.root / "wiki/SCRIPTS_AND_FUNCTIONS.md"
        orig_ws = wiki_scripts.read_text(encoding="utf-8")
        wiki_scripts.write_text(orig_ws.replace("scripts/test_model_efficiency.py", "scripts/removed_ref.py"), encoding="utf-8")
        ws_errs = validate(self.root)
        self.assertTrue(
            any("wiki/SCRIPTS_AND_FUNCTIONS.md: missing documentation entry for 'scripts/test_model_efficiency.py'" in e for e in ws_errs),
            ws_errs,
        )
        wiki_scripts.write_text(orig_ws, encoding="utf-8")

        wiki_catalog = self.root / "wiki/AGENT_CATALOG.md"
        orig_wa = wiki_catalog.read_text(encoding="utf-8")
        wiki_catalog.write_text(orig_wa.replace("`web_designer`", "`redacted_role`"), encoding="utf-8")
        wa_errs = validate(self.root)
        self.assertTrue(
            any("wiki/AGENT_CATALOG.md: missing documentation entry for agent 'web_designer'" in e for e in wa_errs),
            wa_errs,
        )
        wiki_catalog.write_text(orig_wa, encoding="utf-8")

        deprecated_agents = self.root / "wiki/AGENTS.md"
        deprecated_agents.write_text("# Old\n", encoding="utf-8")
        dep_errs = validate(self.root)
        self.assertTrue(any("wiki/AGENTS.md: deprecated" in e for e in dep_errs), dep_errs)
        deprecated_agents.unlink()
        self.assertEqual(validate(self.root), [])

    def test_gemini_commands_toml_validation(self) -> None:
        source = Path(__file__).resolve().parents[1]
        (self.root / "scripts").mkdir(exist_ok=True)
        for existing in Path(__file__).resolve().parent.iterdir():
            if existing.is_file() and existing.suffix in (".py", ".ts", ".mjs"):
                copy2(existing, self.root / "scripts" / existing.name)

        cmd_dir = self.root / ".gemini/commands"
        cmd_dir.mkdir(parents=True, exist_ok=True)
        copy2(source / ".gemini/commands/studio-updates.toml", cmd_dir / "studio-updates.toml")
        self.assertEqual(validate(self.root), [])

        (cmd_dir / "unsafe.toml").write_text(
            'description = "Bad"\nprompt = "Run !{echo {{args}}} and python scripts/studio_curator.py check --bogus-cmd-flag"\n',
            encoding="utf-8",
        )
        (cmd_dir / "broken.toml").write_text("description = [broken\n", encoding="utf-8")
        cmd_errs = validate(self.root)
        self.assertTrue(any("unsafe.toml: must not interpolate {{args}} inside shell block" in e for e in cmd_errs), cmd_errs)
        self.assertTrue(any("unsafe.toml: invalid flag '--bogus-cmd-flag'" in e for e in cmd_errs), cmd_errs)
        self.assertTrue(any("broken.toml: invalid TOML" in e for e in cmd_errs), cmd_errs)
        (cmd_dir / "unsafe.toml").unlink()
        (cmd_dir / "broken.toml").unlink()
        self.assertEqual(validate(self.root), [])

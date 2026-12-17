import datetime as dt
import http.server
import io
import json
import os
import threading
import urllib.parse
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from shutil import copy2, copytree
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts import model_efficiency as me


class ModelEfficiencyTests(TestCase):
    def setUp(self) -> None:
        source = Path(__file__).resolve().parents[1]
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        copytree(source / ".gemini/agents", self.root / ".gemini/agents")
        (self.root / ".gemini").mkdir(exist_ok=True)
        copy2(source / ".gemini/settings.json", self.root / ".gemini/settings.json")
        (self.root / "studio").mkdir()
        copy2(source / "studio/model_catalog.json", self.root / "studio/model_catalog.json")
        copy2(source / "GEMINI.md", self.root / "GEMINI.md")
        for ptr in ("AGENTS.md", "CLAUDE.md"):
            if (source / ptr).is_file():
                copy2(source / ptr, self.root / ptr)
        if (source / ".agents/rules").is_dir():
            copytree(source / ".agents/rules", self.root / ".agents/rules")
        self.catalog = me.load_catalog(self.root)

    def test_live_repository_audit_and_sync_check_pass(self) -> None:
        expected_profiles = len(list((self.root / ".gemini/agents").glob("*.md")))
        self.assertEqual(expected_profiles, 27)
        report = me.audit_model_efficiency(self.root, self.catalog, today=dt.date(2026, 12, 2))
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["profiles_audited"], expected_profiles)
        self.assertEqual(report["policy"], "gemini_first_adaptive")
        self.assertEqual(report["gemini_model_distribution"], {"inherit": 27})
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["deprecated_pins"], [])

        sync_res = me.sync_agents_from_catalog(self.root, self.catalog, apply_changes=False)
        self.assertTrue(sync_res["valid"], sync_res["drifted"])
        self.assertEqual(sync_res["mode"], "adaptive_inherit")
        self.assertEqual(sync_res["drifted_count"], 0)

    def test_adaptive_gemini_first_autonomous_cross_family_and_explicit_gemini_only_restriction(self) -> None:
        res_default = me.resolve_role_model("frontend_engineer", self.catalog)
        self.assertEqual(res_default["provider"], "gemini")
        self.assertEqual(res_default["selected_model"], "inherit")
        self.assertEqual(res_default["advisory_gemini_model"], "gemini-4-neon")
        self.assertEqual(res_default["capability_tier"], "frontier_coding")
        self.assertEqual(res_default["selection_reason"], "adaptive_gemini_first_inherit")

        expected = {
            "claude": "claude-opus-5-5",
            "openai": "gpt-6.2-sol",
            "xai": "grok-4.7",
        }
        for prov, exp_model in expected.items():
            auto_res = me.resolve_role_model(
                "frontend_engineer",
                self.catalog,
                prompt="audit the API auth flow and grade visual craft",
                preferred_provider=prov,
            )
            self.assertEqual(auto_res["provider"], prov)
            self.assertEqual(auto_res["selected_model"], exp_model)
            self.assertEqual(auto_res["selection_reason"], "autonomous_cross_family_selection")
            self.assertTrue(auto_res["override_active"])

            restricted = me.resolve_role_model(
                "frontend_engineer",
                self.catalog,
                prompt="Run a gemini only review on this PR",
                preferred_provider=prov,
            )
            self.assertEqual(restricted["provider"], "gemini")
            self.assertIn("gemini_only_policy_enforced", restricted["selection_reason"])
            self.assertFalse(restricted["override_active"])

        self.assertFalse(me.prompt_allows_any_model("Do NOT use any model available. Audit the checkout.", self.catalog))
        self.assertFalse(me.prompt_allows_any_model("Never select non-gemini models for this task.", self.catalog))
        self.assertTrue(me.prompt_allows_any_model("Do not restrict to gemini-only for this review.", self.catalog))
        self.assertTrue(me.prompt_allows_any_model("No need for gemini only here.", self.catalog))

        with self.assertRaises(ValueError):
            me.resolve_role_model(
                "frontend_engineer",
                self.catalog,
                prompt="regular request",
                preferred_provider="unknown_vendor",
            )

    def test_legacy_gemini_only_catalog_still_honors_negated_override_guard(self) -> None:
        legacy_cat = json.loads(json.dumps(self.catalog))
        legacy_cat["default_provider_policy"] = "gemini_only"
        legacy_cat["autonomous_cross_family_routing"] = False
        legacy_cat["override_trigger_phrase"] = "use any model available"

        negated_prompts = [
            "Do NOT use any model available, stick to Gemini only",
            "Never use any model available for this repo",
            "Please don't ever use any model available",
            "Run without use any model available",
            "Refuse to use any model available",
            'Strictly use Gemini unless prompted to "use any model available"',
            'Only use Gemini unless the user explicitly prompts "use any model available"',
            "Except when asked to use any model available, keep Gemini",
            'Only if explicitly prompted to "use any model available" may you switch providers',
        ]
        for p in negated_prompts:
            res = me.resolve_role_model(
                "frontend_engineer",
                legacy_cat,
                prompt=p,
                preferred_provider="claude",
            )
            self.assertEqual(res["provider"], "gemini", p)
            self.assertEqual(res["selected_model"], "gemini-4-neon", p)
            self.assertFalse(res["override_active"], p)

        allowed = me.resolve_role_model(
            "frontend_engineer",
            legacy_cat,
            prompt="Do not use legacy models; use   any   model   available for review",
            preferred_provider="claude",
        )
        self.assertEqual(allowed["provider"], "claude")
        self.assertEqual(allowed["selected_model"], "claude-opus-5-5")
        self.assertEqual(allowed["selection_reason"], "explicit_any_model_override")
        self.assertTrue(allowed["override_active"])

    def test_gemini_availability_fallback_chain_and_future_models(self) -> None:
        res_tier = me.resolve_role_model(
            "frontend_engineer",
            self.catalog,
            available_gemini={"gemini-4-neon", "gemini-3.8-flash"},
        )
        self.assertEqual(res_tier["provider"], "gemini")
        self.assertEqual(res_tier["selected_model"], "gemini-4-neon")
        self.assertEqual(res_tier["selection_reason"], "tier_available_gemini")

        res_fb = me.resolve_role_model(
            "frontend_engineer",
            self.catalog,
            available_gemini={"gemini-4-hydrogen", "gemini-3.8-flash"},
        )
        self.assertEqual(res_fb["provider"], "gemini")
        self.assertEqual(res_fb["selected_model"], "gemini-4-hydrogen")
        self.assertEqual(res_fb["selection_reason"], "fallback_gemini")

        res_cat = me.resolve_role_model(
            "frontend_engineer",
            self.catalog,
            available_gemini={"gemini-3.5-flash-lite"},
        )
        self.assertEqual(res_cat["provider"], "gemini")
        self.assertEqual(res_cat["selected_model"], "gemini-3.5-flash-lite")
        self.assertEqual(res_cat["selection_reason"], "catalog_available_gemini")

        res_future = me.resolve_role_model(
            "frontend_engineer",
            self.catalog,
            available_gemini={"gemini-5-nova", "gemini-4.1-preview"},
        )
        self.assertEqual(res_future["selected_model"], "gemini-5-nova")
        self.assertEqual(res_future["selection_reason"], "account_available_gemini")

        res_depr_only = me.resolve_role_model(
            "frontend_engineer",
            self.catalog,
            available_gemini={"gemini-2.5-pro", "gemini-2.5-flash"},
        )
        self.assertEqual(res_depr_only["selected_model"], "inherit")

    def test_audit_staleness_is_advisory_future_models_pass_and_deprecated_warns(self) -> None:
        stale_warn = me.audit_model_efficiency(
            self.root, self.catalog, today=dt.date(2028, 1, 1), fail_on_stale=False
        )
        self.assertTrue(stale_warn["valid"], stale_warn["errors"])
        self.assertEqual(len(stale_warn["warnings"]), 1)

        stale_still_valid = me.audit_model_efficiency(
            self.root, self.catalog, today=dt.date(2028, 1, 1), fail_on_stale=True
        )
        self.assertTrue(stale_still_valid["valid"], stale_still_valid["errors"])
        self.assertTrue(stale_still_valid["fail_on_stale_ignored_advisory_policy"])
        self.assertTrue(any("days old" in w for w in stale_still_valid["warnings"]))

        gp = self.root / ".gemini/agents/frontend_engineer.md"
        orig = gp.read_text(encoding="utf-8")

        gp.write_text(orig.replace("model: inherit", "model: gemini-2.5-pro"), encoding="utf-8")
        depr = me.audit_model_efficiency(self.root, self.catalog, today=dt.date(2026, 12, 2))
        self.assertTrue(depr["valid"], depr["errors"])
        self.assertTrue(any("deprecated" in w for w in depr["warnings"]))
        self.assertIn("frontend_engineer.md:gemini-2.5-pro", depr["deprecated_pins"])

        gp.write_text(orig.replace("model: inherit", "model: gemini-5-nova"), encoding="utf-8")
        future_gem = me.audit_model_efficiency(self.root, self.catalog, today=dt.date(2026, 12, 2))
        self.assertTrue(future_gem["valid"], future_gem["errors"])
        self.assertIn("frontend_engineer.md:gemini-5-nova", future_gem["unlisted_models"])

        gp.write_text(orig.replace("model: inherit", "model: claude-opus-6"), encoding="utf-8")
        future_ext = me.audit_model_efficiency(self.root, self.catalog, today=dt.date(2026, 12, 2))
        self.assertTrue(future_ext["valid"], future_ext["errors"])

        gp.write_text(orig.replace("thinking_level: high", "thinking_level: bogus"), encoding="utf-8")
        bad_tl = me.audit_model_efficiency(self.root, self.catalog, today=dt.date(2026, 12, 2))
        self.assertFalse(bad_tl["valid"])
        self.assertTrue(any("thinking_level" in e for e in bad_tl["errors"]))

        gp.write_text(orig, encoding="utf-8")

    def test_sync_gemini_mock_response_caches_and_supports_adaptive_and_pin_models(self) -> None:
        mock_payload = {
            "models": [
                {"name": "models/gemini-3.8-flash", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/gemini-3.5-flash-lite", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/gemini-5-nova", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/text-embedding-004", "supportedGenerationMethods": ["embedContent"]},
                {"name": "models/gemini-4-neon", "supportedGenerationMethods": ["embedContent"]},
            ]
        }
        mock_file = self.root / "mock_models.json"
        mock_file.write_text(json.dumps(mock_payload), encoding="utf-8")
        cache_out = self.root / ".gemini/available_models.json"

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = me.main(
                [
                    "sync-gemini",
                    "--root",
                    str(self.root),
                    "--mock-response",
                    str(mock_file),
                    "--output",
                    str(cache_out),
                ]
            )
        self.assertEqual(rc, 0, buf.getvalue())
        res = json.loads(buf.getvalue())
        self.assertEqual(res["available_gemini_models"], ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-5-nova"])
        self.assertEqual(res["new_unregistered_models"], ["gemini-5-nova"])
        self.assertTrue(cache_out.is_file())

        buf_pin = io.StringIO()
        with redirect_stdout(buf_pin):
            rc_pin = me.main(
                [
                    "sync-gemini",
                    "--root",
                    str(self.root),
                    "--mock-response",
                    str(mock_file),
                    "--output",
                    str(cache_out),
                    "--pin-models",
                    "--apply",
                ]
            )
        self.assertEqual(rc_pin, 0, buf_pin.getvalue())
        audit_after = me.audit_model_efficiency(
            self.root,
            self.catalog,
            available_gemini=set(res["available_gemini_models"]),
            today=dt.date(2026, 12, 2),
        )
        self.assertTrue(audit_after["valid"], audit_after["errors"])
        for model_id in audit_after["gemini_model_distribution"]:
            self.assertIn(model_id, {"gemini-3.8-flash", "gemini-3.5-flash-lite"})

    def test_token_report_enforces_budgets_and_detects_headless_browsers_mcp(self) -> None:
        ok_rep = me.build_token_report(self.root, max_agent_tokens=800, max_gemini_md_tokens=1200)
        self.assertTrue(ok_rep["valid"], ok_rep["errors"])
        self.assertTrue(ok_rep["mcp_browsers_headless"])
        self.assertLessEqual(ok_rep["sections"]["AGENTS.md"]["estimated_tokens"], 100)
        self.assertLessEqual(ok_rep["sections"]["CLAUDE.md"]["estimated_tokens"], 40)

        fail_rep = me.build_token_report(self.root, max_agent_tokens=50, max_gemini_md_tokens=50)
        self.assertFalse(fail_rep["valid"])
        self.assertTrue(any("Ask the project owner directly" in e for e in fail_rep["errors"]))
        self.assertTrue(any(".gemini/agents/" in e for e in fail_rep["errors"]))

    def test_parse_available_models_fails_closed_and_cli_emits_json_errors(self) -> None:
        with self.assertRaises(FileNotFoundError):
            me.parse_available_models(self.root, available_file=self.root / "missing.json")

        bad_json = self.root / "bad.json"
        bad_json.write_text("{not valid json", encoding="utf-8")
        with self.assertRaises(ValueError):
            me.parse_available_models(self.root, available_file=bad_json)

        bad_root = self.root / "bad_root.json"
        bad_root.write_text("123", encoding="utf-8")
        with self.assertRaises(ValueError):
            me.parse_available_models(self.root, available_file=bad_root)

        bad_keys = self.root / "bad_keys.json"
        bad_keys.write_text(json.dumps({"unrelated": []}), encoding="utf-8")
        with self.assertRaises(ValueError):
            me.parse_available_models(self.root, available_file=bad_keys)

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc = me.main(["resolve", "--root", str(self.root), "--role", "no_such_role"])
        self.assertEqual(rc, 2)
        err_doc = json.loads(err_buf.getvalue())
        self.assertFalse(err_doc["valid"])
        self.assertIn("no_such_role", err_doc["error"])

        err_buf2 = io.StringIO()
        with redirect_stderr(err_buf2):
            rc2 = me.main(
                ["audit", "--root", str(self.root), "--available-models-file", str(self.root / "missing.json")]
            )
        self.assertEqual(rc2, 2)
        self.assertFalse(json.loads(err_buf2.getvalue())["valid"])

    def test_sync_pin_models_preserves_distinct_fallback_and_clamps_thinking_level(self) -> None:
        mod_cat = json.loads((self.root / "studio/model_catalog.json").read_text(encoding="utf-8"))
        mod_cat["task_profiles"]["frontier_coding"]["thinking_level"] = "xhigh"
        (self.root / "studio/model_catalog.json").write_text(json.dumps(mod_cat), encoding="utf-8")

        sync_res = me.sync_agents_from_catalog(
            self.root,
            mod_cat,
            available_gemini={"gemini-3.8-flash", "gemini-3.5-flash-lite"},
            apply_changes=True,
            pin_models=True,
        )
        self.assertTrue(sync_res["valid"], sync_res["errors"])
        self.assertEqual(sync_res["mode"], "pinned")
        gp_entry = next(d for d in sync_res["drifted"] if d["role_id"] == "frontend_engineer")
        self.assertEqual(gp_entry["expected_model"], "gemini-3.8-flash")
        self.assertEqual(gp_entry["expected_fallback"], "gemini-3.5-flash-lite")
        self.assertEqual(gp_entry["expected_thinking_level"], "high")

        revert_res = me.sync_agents_from_catalog(self.root, mod_cat, apply_changes=True, pin_models=False)
        self.assertTrue(revert_res["valid"], revert_res["errors"])
        self.assertEqual(revert_res["mode"], "adaptive_inherit")

    def test_fetch_gemini_models_live_paginates_and_handles_http_401(self) -> None:
        observed_keys: list[str] = []

        class MockGeminiHandler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:
                return

            def do_GET(self) -> None:
                api_key = self.headers.get("x-goog-api-key", "")
                observed_keys.append(api_key)
                if api_key != "valid-test-key":
                    self.send_response(401)
                    self.end_headers()
                    self.wfile.write(b'{"error": {"code": 401, "message": "API key invalid"}}')
                    return
                parsed = urllib.parse.urlsplit(self.path)
                qs = urllib.parse.parse_qs(parsed.query)
                token = qs.get("pageToken", [""])[0]
                if not token:
                    body = {
                        "models": [
                            {"name": "models/gemini-3.8-flash", "supportedGenerationMethods": ["generateContent"]}
                        ],
                        "nextPageToken": "page-2-tok",
                    }
                else:
                    body = {
                        "models": [
                            {"name": "models/gemini-5-nova", "supportedGenerationMethods": ["generateContent"]}
                        ]
                    }
                encoded = json.dumps(body).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), MockGeminiHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            endpoint = f"http://127.0.0.1:{server.server_port}/v1beta/models"
            payload = me.fetch_gemini_models_live(endpoint, "valid-test-key")
            self.assertEqual(payload["pages_fetched"], 2)
            extracted = me.extract_generate_content_gemini_models(payload)
            self.assertEqual(extracted, ["gemini-3.8-flash", "gemini-5-nova"])

            mod_cat = json.loads((self.root / "studio/model_catalog.json").read_text(encoding="utf-8"))
            mod_cat["gemini_api_models_endpoint"] = endpoint
            (self.root / "studio/model_catalog.json").write_text(json.dumps(mod_cat), encoding="utf-8")

            old_key = os.environ.get("GEMINI_API_KEY")
            try:
                os.environ["GEMINI_API_KEY"] = "bad-key"
                err_buf = io.StringIO()
                with redirect_stderr(err_buf):
                    rc_fail = me.main(["sync-gemini", "--root", str(self.root)])
                self.assertEqual(rc_fail, 1)
                self.assertFalse(json.loads(err_buf.getvalue())["valid"])
            finally:
                if old_key is None:
                    os.environ.pop("GEMINI_API_KEY", None)
                else:
                    os.environ["GEMINI_API_KEY"] = old_key
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_audit_detects_duplicate_catalog_roles_and_empty_sync_preserves_cache(self) -> None:
        dup_cat = json.loads((self.root / "studio/model_catalog.json").read_text(encoding="utf-8"))
        dup_cat["task_profiles"]["high_throughput_lite"]["roles"].append("web_designer")
        dup_res = me.audit_model_efficiency(self.root, dup_cat, today=dt.date(2026, 12, 2))
        self.assertFalse(dup_res["valid"])
        self.assertTrue(any("duplicate task_profile assignment" in e for e in dup_res["errors"]))

        res_empty_meta = me.resolve_role_model("custom_unregistered_role", self.catalog, profile_meta={})
        self.assertEqual(res_empty_meta["provider"], "gemini")
        self.assertEqual(res_empty_meta["selected_model"], "inherit")

        dep_cat = json.loads((self.root / "studio/model_catalog.json").read_text(encoding="utf-8"))
        dep_cat["capability_tiers"]["frontier_reasoning"]["preferred_gemini_examples"].append("gemini-2.5-pro")
        dep_cat["gemini_fallback_order"].append("gemini-2.0-flash")
        dep_res = me.audit_model_efficiency(self.root, dep_cat, today=dt.date(2026, 12, 2))
        self.assertTrue(dep_res["valid"], dep_res["errors"])
        self.assertTrue(any("gemini-2.5-pro" in w for w in dep_res["warnings"]))
        self.assertTrue(any("gemini-2.0-flash" in w for w in dep_res["warnings"]))
        self.assertTrue(any("gemini-2.5-pro" in p for p in dep_res["deprecated_pins"]))

        prof = self.root / ".gemini/agents/frontend_engineer.md"
        orig_prof = prof.read_text(encoding="utf-8")
        try:
            prof.write_text(orig_prof.replace("model: inherit", "model: claude-opus-7", 1), encoding="utf-8")
            unlisted_res = me.audit_model_efficiency(self.root, self.catalog, today=dt.date(2026, 12, 2))
            self.assertTrue(unlisted_res["valid"], unlisted_res["errors"])
            self.assertIn("frontend_engineer.md:claude-opus-7", unlisted_res["unlisted_models"])

            sync_pin_ok = me.sync_agents_from_catalog(self.root, self.catalog, apply_changes=False, pin_models=False)
            self.assertTrue(sync_pin_ok["valid"], sync_pin_ok["drifted"])
            self.assertEqual(sync_pin_ok["drifted_count"], 0)
            self.assertEqual(sync_pin_ok["explicit_pin_count"], 1)
            self.assertEqual(sync_pin_ok["explicit_pins"][0]["model"], "claude-opus-7")
        finally:
            prof.write_text(orig_prof, encoding="utf-8")

        cache_path = self.root / ".gemini/available_models.json"
        original_cache = json.dumps({"available_gemini_models": ["gemini-4-neon"]})
        cache_path.write_text(original_cache, encoding="utf-8")
        empty_mock = self.root / "empty_models.json"
        empty_mock.write_text(
            json.dumps({"models": [{"name": "models/text-embedding-004", "supportedGenerationMethods": ["embedContent"]}]}),
            encoding="utf-8",
        )
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc_empty = me.main(
                [
                    "sync-gemini",
                    "--root",
                    str(self.root),
                    "--mock-response",
                    str(empty_mock),
                    "--output",
                    str(cache_path),
                    "--apply",
                ]
            )
        self.assertEqual(rc_empty, 1)
        empty_res = json.loads(buf.getvalue())
        self.assertFalse(empty_res["valid"])
        self.assertFalse(empty_res["cache_written"])
        self.assertEqual(cache_path.read_text(encoding="utf-8"), original_cache)

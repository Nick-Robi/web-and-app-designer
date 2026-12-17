import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts import claude_adapter as ca

WRITER_PROFILE = (
    "---\n"
    "name: web_designer\n"
    "description: Head web designer: gate authority.\n"
    "kind: local\n"
    "model: inherit\n"
    "capability_tier: frontier_reasoning\n"
    "thinking_level: high\n"
    "read_only: false\n"
    "skills:\n  - web-designer\n  - deep-research\n"
    "tools:\n  - read_file\n  - write_file\n  - run_command\n  - generate_image\n"
    "write_globs:\n  - PRODUCTION.md\n  - handoff.md\n"
    "mcp: []\n"
    "---\n\nBody.\n"
)

READER_PROFILE = (
    "---\n"
    "name: qa_lead\n"
    "description: QA lead.\n"
    "kind: local\n"
    "model: inherit\n"
    "capability_tier: frontier_reasoning\n"
    "thinking_level: high\n"
    "read_only: true\n"
    "skills:\n  - qa-lead\n"
    "tools:\n  - read_file\n  - run_command\n"
    "write_globs: []\n"
    "mcp:\n  - playwright\n"
    "---\n\nBody.\n"
)


class ClaudeAdapterTests(TestCase):
    def _fixture(self) -> Path:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / ".gemini/agents").mkdir(parents=True)
        (root / ".gemini/commands").mkdir(parents=True)
        (root / ".gemini/agents/web_designer.md").write_text(WRITER_PROFILE, encoding="utf-8")
        (root / ".gemini/agents/qa_lead.md").write_text(READER_PROFILE, encoding="utf-8")
        (root / ".gemini/commands/orchestrate.toml").write_text(
            'description = "Triage and route."\nprompt = """\nDo it: {{args}}\n"""\n', encoding="utf-8"
        )
        (root / ".gemini/settings.json").write_text(
            json.dumps({"mcpServers": {"playwright": {"command": "npx", "args": ["-y", "@playwright/mcp@0.0.86"], "description": "x"}}}),
            encoding="utf-8",
        )
        return root

    def _gemini_snapshot(self, root: Path) -> dict[str, bytes]:
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in (root / ".gemini").rglob("*") if p.is_file()}

    def test_sync_generates_agents_commands_and_mcp(self) -> None:
        root = self._fixture()
        result = ca.sync(root, write=True)
        self.assertEqual(result["generated"], 4)
        writer = (root / ".claude/agents/web-designer.md").read_text(encoding="utf-8")
        self.assertIn("name: web-designer\n", writer)
        self.assertNotIn("disallowedTools", writer)
        self.assertIn("`PRODUCTION.md`, `handoff.md`", writer)
        self.assertIn("`generate_image` -> no Claude Code equivalent", writer)
        reader = (root / ".claude/agents/qa-lead.md").read_text(encoding="utf-8")
        self.assertIn("disallowedTools: Edit, Write, NotebookEdit", reader)
        self.assertIn("Read-only role", reader)
        self.assertIn("MCP servers `playwright`", reader)
        command = (root / ".claude/commands/orchestrate.md").read_text(encoding="utf-8")
        self.assertIn("Read `.gemini/commands/orchestrate.toml`", command)
        self.assertIn("$ARGUMENTS", command)
        self.assertIn("`{{args}}`", command)
        mcp = json.loads((root / ".mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(mcp, {"mcpServers": {"playwright": {"command": "npx", "args": ["-y", "@playwright/mcp@0.0.86"]}}})

    def test_sync_never_modifies_gemini_sources(self) -> None:
        root = self._fixture()
        before = self._gemini_snapshot(root)
        ca.sync(root, write=True)
        self.assertEqual(before, self._gemini_snapshot(root))

    def test_description_with_colon_is_quoted_yaml(self) -> None:
        root = self._fixture()
        ca.sync(root, write=True)
        parsed = ca.cr.parse_frontmatter((root / ".claude/agents/web-designer.md").read_text(encoding="utf-8"))
        self.assertIsNotNone(parsed)
        self.assertIn("Head web designer: gate authority.", parsed[0]["description"])

    def test_check_detects_drift_and_stale_files(self) -> None:
        root = self._fixture()
        self.assertTrue(ca.sync(root, write=False)["drift"])
        ca.sync(root, write=True)
        self.assertEqual(ca.sync(root, write=False)["drift"], [])
        (root / ".gemini/agents/qa_lead.md").unlink()
        result = ca.sync(root, write=False)
        self.assertEqual(result["stale"], [".claude/agents/qa-lead.md"])
        removed = ca.sync(root, write=True)["removed"]
        self.assertEqual(removed, [".claude/agents/qa-lead.md"])
        self.assertFalse((root / ".claude/agents/qa-lead.md").exists())

    def test_hand_written_claude_files_are_never_overwritten_or_removed(self) -> None:
        root = self._fixture()
        (root / ".claude/agents").mkdir(parents=True)
        (root / ".claude/agents/custom.md").write_text("---\nname: custom\n---\n", encoding="utf-8")
        (root / ".claude/agents/qa-lead.md").write_text("---\nname: qa-lead\n---\nmine\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            ca.sync(root, write=True)
        (root / ".claude/agents/qa-lead.md").unlink()
        ca.sync(root, write=True)
        self.assertTrue((root / ".claude/agents/custom.md").exists())

    def test_main_check_exit_codes(self) -> None:
        root = self._fixture()
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(ca.main(["check", "--root", str(root)]), 1)
            self.assertEqual(ca.main(["sync", "--root", str(root)]), 0)
            self.assertEqual(ca.main(["check", "--root", str(root)]), 0)
        (root / ".gemini/settings.json").write_text("{", encoding="utf-8")
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(ca.main(["check", "--root", str(root)]), 2)

    def test_repository_adapter_is_in_sync(self) -> None:
        result = ca.sync(ca.REPO_ROOT, write=False)
        self.assertEqual(result["drift"], [], "run: python scripts/claude_adapter.py sync")
        self.assertEqual(result["stale"], [])

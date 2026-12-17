# Contributing to Web & App Designer Studio

Thank you for contributing to Web & App Designer Studio. Please read [GEMINI.md](GEMINI.md), [wiki/GOVERNANCE_CI_AND_COMPLIANCE.md](wiki/GOVERNANCE_CI_AND_COMPLIANCE.md), and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) before opening a pull request.

## Prerequisites

- **Python 3.12+** (zero third-party pip dependencies required for core governance and pipeline CLIs)
- **Node 24** (`node scripts/comment_rules.ts` and `node --test`)
- **Git** with optional submodules initialized when inspecting companion toolkits:

```bash
git -c core.longpaths=true submodule update --init --checkout --depth 1
```

## Working Rules & Boundaries

1. **Keep studio tooling outside shipping builds**: Never copy `tools/web-ecosystem/`, `.agents/`, `.gemini/`, `scripts/`, or `tools/rehab/` into `product/`.
2. **Code comments (`scripts/comment_rules.ts`)**: `scripts/*.py`, `scripts/*.ts`, `scripts/*.mjs`, and product code follow the strict 13-rule `WHY(<kind>):` policy—do not add docstrings, block comments, JSDoc, or narration comments.
3. **Generated wiki indexes & Claude adapter parity**: Never hand-edit `<!-- BEGIN GENERATED:... -->` tables in [wiki/COMMANDS_AND_SKILL_CALLS.md](wiki/COMMANDS_AND_SKILL_CALLS.md) or [wiki/AGENT_CATALOG.md](wiki/AGENT_CATALOG.md). Run `python scripts/wiki_sync.py index` and `python scripts/claude_adapter.py check` after editing agents, skills, commands, or script flags, and document public symbols in [wiki/SCRIPTS_AND_FUNCTIONS.md](wiki/SCRIPTS_AND_FUNCTIONS.md).
4. **Asset & privacy disclosures**: When adding third-party or AI-generated assets under `product/`, complete the checklists in [the pull request template](.github/PULL_REQUEST_TEMPLATE.md) and update `product/brand/licenses.json`.
5. **Context budget**: Keep `GEMINI.md` at or below 120 lines / 1,200 tokens and each agent profile within 800 tokens.

## Local Verification Checklist

Run these checks from the repository root before pushing:

```bash
python scripts/check_repository.py
python scripts/wiki_sync.py index --check
python scripts/model_efficiency.py audit
python scripts/model_efficiency.py sync-agents --check
python scripts/model_efficiency.py token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200
python scripts/studio_orchestrator.py audit-roster --format json
python scripts/studio_orchestrator.py audit-pipelines --format json
python scripts/grading_rubric.py anchors --format json
python scripts/claude_adapter.py check
python scripts/studio_curator.py check
python scripts/web_quality_pipeline.py audit-contrast --fg "#1a1a1a" --bg "#ffffff"
python -m unittest discover -s scripts -p "test_*.py" -v
node scripts/comment_rules.ts --strict scripts/comment_rules.ts scripts/test_comment_rules.mjs scripts/check_repository.py scripts/test_check_repository.py scripts/claude_adapter.py scripts/test_claude_adapter.py scripts/test_unslop_anything.mjs scripts/skill_test_helpers.mjs scripts/model_efficiency.py scripts/test_model_efficiency.py scripts/studio_curator.py scripts/test_studio_curator.py scripts/skill_scout.py scripts/test_skill_scout.py scripts/wiki_sync.py scripts/test_wiki_sync.py scripts/studio_orchestrator.py scripts/test_studio_orchestrator.py scripts/web_quality_pipeline.py scripts/test_web_quality_pipeline.py scripts/l10n_pipeline.py scripts/test_l10n_pipeline.py scripts/grading_rubric.py scripts/test_grading_rubric.py scripts/test_guard_protected_paths.py
node --test scripts/test_design_taste_frontend.mjs scripts/test_unslop_anything.mjs scripts/test_comment_rules.mjs
python -IB tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json
```

## License

Contributions to this repository are licensed under the [Apache License 2.0](LICENSE) (see also [NOTICE](NOTICE)).

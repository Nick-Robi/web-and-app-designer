# Web & App Production Studio Wiki

This wiki is a reference grounded in the repository itself. It covers every **agent**, **skill**, **script/function**, **MCP server**, **pinned tool**, and **model-routing rule**.

> **Progressive disclosure:** do not load every wiki page at once. Open only the page that matches your current task.

## Navigation

| Wiki Page | Contents | Scope |
|---|---|---|
| [**Commands & Skill Calls Index**](COMMANDS_AND_SKILL_CALLS.md) | **Start here.** Intent-first lookup, then every slash command, `@agent` call, skill load, script subcommand, Node tool, and CI entry point. Generated tables are rebuilt by `python scripts/wiki_sync.py index`. | `.gemini/commands/`, `.gemini/agents/`, `.agents/skills/`, [`scripts/`](../scripts/), CI files |
| [**Agents Catalog**](AGENT_CATALOG.md) | Generated compact table of all **27 agents** across 4 pods (`wiki_sync.py index`): mode, `capability_tier`, `thinking_level`, advisory Gemini model, skills, MCPs, and purpose. | [`.gemini/agents/*.md`](../.gemini/agents/) & [`studio/ROSTER.md`](../studio/ROSTER.md) |
| [**Skills Catalog**](SKILLS.md) | All **55 playbooks**: 27 role playbooks, 7 core shared workflows, and 21 vendored web/app craft skills. | [`.agents/skills/*/SKILL.md`](../.agents/skills/) |
| [**Scripts & Functions**](SCRIPTS_AND_FUNCTIONS.md) | Every Python CLI and Node tool, with its subcommands, flags, public API, and test suites. | [`scripts/`](../scripts/) |
| [**Tools & MCP Bridges**](TOOLS_AND_MCP.md) | The `playwright`, `chrome_devtools`, and `mobile` MCP servers; the pinned web ecosystem manifest; and the recommended product toolchain. | [`.gemini/settings.json`](../.gemini/settings.json) & [`tools/web-ecosystem/manifest.json`](../tools/web-ecosystem/manifest.json) |
| [**Model Efficiency & Token Optimization**](MODEL_EFFICIENCY.md) | Adaptive Gemini-first capability-tier routing (`gemini_first_adaptive`), autonomous cross-family escalation, and token budgets. | [`studio/model_catalog.json`](../studio/model_catalog.json) & [`scripts/model_efficiency.py`](../scripts/model_efficiency.py) |
| [**Governance, CI/CD & Compliance**](GOVERNANCE_CI_AND_COMPLIANCE.md) | Autonomy modes, `M0 -> M6` gates, quality budgets, licensing and privacy gates, CI matrix, and the no-comments rule. | [`GEMINI.md`](../GEMINI.md), [`PRODUCTION.md`](../PRODUCTION.md), [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md), `.github/`, `.gitlab-ci.yml` |

## Repository architecture

| Layer | Path | Contents |
|---|---|---|
| **Governance & notices** | [`GEMINI.md`](../GEMINI.md), [`PRODUCTION.md`](../PRODUCTION.md), [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md), [`handoff.md`](../handoff.md), [`studio/`](../studio/) | Autonomy & AI-Content modes; one writer plus an independent reviewer per artifact; Default-FAIL JSON handoffs; asset licensing; security baseline. |
| **Agents & commands** | [`.gemini/agents/*.md`](../.gemini/agents/), [`.gemini/commands/*.toml`](../.gemini/commands/) | 27 roles, plus the `/orchestrate`, `/studio-updates`, and `/skill-scout` commands. |
| **Skills** | [`.agents/skills/*/SKILL.md`](../.agents/skills/) | Web and app engineering, commerce and payments, design systems, accessibility, performance, SEO, data, mobile, security, testing, and release playbooks. |
| **Executable pipelines** | [`scripts/`](../scripts/) | `grading_rubric.py`, `web_quality_pipeline.py`, `l10n_pipeline.py`, `studio_orchestrator.py`, `studio_curator.py`, `skill_scout.py`, `model_efficiency.py`, `wiki_sync.py`, `check_repository.py`, and `comment_rules.ts`, each with tests. |
| **MCP & ecosystem** | [`.gemini/settings.json`](../.gemini/settings.json), [`tools/web-ecosystem/`](../tools/web-ecosystem/) | 3 local MCP servers and 13 pinned submodules, isolated from `product/`. |
| **Product** | `product/` *(created at `M1`)* | `web/`, `api/`, `db/`, `workers/`, `mobile/`, `desktop/`, `packages/`, `locales/`, `content/`, `tests/`, `release/`, `infra/`. |
| **CI** | [`.github/workflows/`](../.github/workflows/) | Repo integrity, tests, comment linter, model-efficiency checks, and curator freshness checks. |

## Core verification commands

```bash
python scripts/check_repository.py
python scripts/wiki_sync.py index --check
python scripts/model_efficiency.py audit
python scripts/model_efficiency.py sync-agents --check
python scripts/model_efficiency.py token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200
python scripts/studio_orchestrator.py audit-roster --format json
python scripts/studio_orchestrator.py audit-pipelines --format json
python scripts/grading_rubric.py anchors --format json
python scripts/studio_curator.py check --format markdown
python -m unittest discover -s scripts -p "test_*.py" -v
node --test scripts/test_comment_rules.mjs scripts/test_design_taste_frontend.mjs scripts/test_unslop_anything.mjs
node scripts/comment_rules.ts --strict scripts/comment_rules.ts scripts/web_quality_pipeline.py scripts/l10n_pipeline.py scripts/studio_orchestrator.py
```

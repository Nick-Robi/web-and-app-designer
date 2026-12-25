<img src="assets/icon.svg" width="64" height="64" alt="">

# Web & App Designer Studio

A reusable, contract-first, multi-agent studio template for producing **websites, web apps, and native or cross-platform apps** (iOS, Android, desktop). It supports **fully autonomous AI production** (`ai_first_autonomous`), **hybrid AI + human** (`hybrid_ai`), and **human-only** (`human_only`) modes, from Discovery (`M0`) to Operate (`M6`). Created in [T3 Code](https://t3.codes); retrofitted from the `ai-game-production` studio template.

Two **head designer** agents own product direction:
- **`web_designer`** for websites, landing pages, content sites, SaaS and other web apps, and PWAs.
- **`app_designer`** for iOS, Android, desktop, and cross-platform apps.

A first-call **`production_orchestrator`** routes work to 24 other specialists across 4 pods.

## Studio Structure

| Path | Purpose |
|---|---|
| [GEMINI.md](GEMINI.md) · [AGENTS.md](AGENTS.md) · [CLAUDE.md](CLAUDE.md) | Canonical lean dispatch rules (`GEMINI.md <= 1200` tokens + thin `AGENTS.md`/`CLAUDE.md` pointers + `.agents/rules/code-comments.md`), Autonomy & AI-Content modes, document policy, web + app quality/privacy invariants, and the 13-rule `WHY(<kind>):` code-comment spec enforced by `scripts/comment_rules.ts`. |
| [PRODUCTION.md](PRODUCTION.md) | Product plan template: vision and JTBD, users and journeys, business model, platform budgets, risk register and cut order, accounts and license gates, `M0 -> M6` gates. |
| [handoff.md](handoff.md) | Active cross-session role handoffs. |
| [studio/ROSTER.md](studio/ROSTER.md) | The **27-role** roster in 4 pods, with ownership, frameworks and tools, and independent review pairings. |
| [studio/WORKBOARD.md](studio/WORKBOARD.md) | Milestone board, device and browser lab, and card lifecycle. |
| [studio/ASSETS.md](studio/ASSETS.md) | License matrix for images, icons, fonts, and code; recommended sources; provenance record; asset optimization. |
| [studio/DEVOPS.md](studio/DEVOPS.md) | `product/` directory map, trunk-based flow, local CI replay, promotion tracks, rollbacks, store submission. |
| [studio/SECURITY.md](studio/SECURITY.md) | Threat modeling, web platform controls (CSP, cookies, CSRF), auth and billing, mobile storage, supply chain, release gate. |
| [wiki/README.md](wiki/README.md) | Progressive-disclosure wiki covering the generated agent catalog (`wiki/AGENT_CATALOG.md`), skills, scripts, commands, MCP and tools, model efficiency, and governance. |
| [studio/model_catalog.json](studio/model_catalog.json) | Adaptive Gemini-first capability-tier reference guide (`gemini_first_adaptive` policy; autonomous cross-family routing without magic phrases). |
| `.gemini/agents/*.md`, `.gemini/commands/*.toml`, `.gemini/settings.json` | 27 agent profiles (`model: inherit` + `capability_tier` + `thinking_level`); the `/orchestrate`, `/studio-updates`, and `/skill-scout` commands; and the `playwright`, `chrome_devtools`, and `mobile` MCP servers. |
| `.agents/skills/*/SKILL.md` | 55 playbooks: 27 role skills, 7 core shared workflows, and 21 vendored, security-reviewed web/app craft skills (accessibility, Core Web Vitals, SEO, web perf, Node backends, Postgres, Stripe payments, PCI DSS, React Native, iOS design, UI craft, testing, Monid connectors). |
| `scripts/` | Zero-dependency Python CLIs (`grading_rubric.py`, `web_quality_pipeline.py`, `l10n_pipeline.py`, `studio_orchestrator.py`, `studio_curator.py`, `skill_scout.py`, `model_efficiency.py`, `wiki_sync.py`, `check_repository.py`) plus the Node 24 `comment_rules.ts` linter, with tests. |
| `tools/web-ecosystem/` | 13 pinned submodules ([`manifest.json`](tools/web-ecosystem/manifest.json)): skill sources, MCP servers, Lighthouse, axe-core, web-vitals, Monid connector platform. Never shipped in `product/`. |
| `product/` *(created at `M1`)* | Product code: `web/`, `api/`, `db/`, `workers/`, `mobile/`, `desktop/`, `packages/`, `locales/`, `content/`, `tests/`, `release/`, `infra/`. |

## Quick Start for a New Product

1. Fill in [PRODUCTION.md](PRODUCTION.md):
   - product type and owning head;
   - users and top journeys;
   - Autonomy Mode;
   - business model;
   - platforms and budgets;
   - risks and cut order;
   - the accounts and license checklist.
2. Start a session with **`production_orchestrator`** (`@production_orchestrator`, `/orchestrate`, or `python scripts/studio_orchestrator.py route --platform web|ios|android|desktop|cross-platform`). Alternatively, ask `@web_designer` or `@app_designer` to run Discovery (`M0`) on [studio/WORKBOARD.md](studio/WORKBOARD.md).
3. At `M1`, the engineers pick a stack with the `web-app-stack` skill and scaffold everything under `product/`.
4. Verify the studio at any time:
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
   python -m unittest discover -s scripts -p "test_*.py"
   node --test scripts/test_comment_rules.mjs scripts/test_design_taste_frontend.mjs scripts/test_unslop_anything.mjs
   ```
5. Verify the product with the deterministic quality oracles:
   ```bash
   python scripts/web_quality_pipeline.py audit-html product/web/dist
   python scripts/web_quality_pipeline.py audit-budget product/web/dist
   python scripts/web_quality_pipeline.py audit-contrast --tokens product/packages/design-tokens/tokens.json
   python scripts/web_quality_pipeline.py audit-manifest product/web/public/manifest.webmanifest
   python scripts/web_quality_pipeline.py audit-gate product/qa/gates/M3.json
   python scripts/l10n_pipeline.py audit-l10n product/locales/en.json product/locales/fr.json
   ```

## Keeping Agents, Skills & Linked Repos Updated (`studio_curator`)

```bash
python scripts/studio_curator.py check --online --format markdown
python scripts/studio_curator.py briefing --online
python scripts/skill_scout.py discover "react native offline sync"
```

`skill-scout` checks local coverage and linked ecosystem repositories (`skills.sh` and `surge.sh` are permanently disabled and blocked). It quarantine-inspects direct GitHub `owner/repo/skill` candidates (license, static safety, IOC checks, 7-day cooldown) and vendors them only with owner approval.

## Wiki & Documentation

- Browse [wiki/README.md](wiki/README.md) for the catalog of 27 agents, 55 skills, deterministic pipelines, MCP servers, model routing tiers, and CI gates.
- Regenerate the command/skill/agent tables after updating prompts or script flags: `python scripts/wiki_sync.py index`
- Sync `wiki/` to a GitHub Wiki (`Home.md`, `_Sidebar.md`, rewritten repo links) once initialized in the repository UI: `python scripts/wiki_sync.py publish-github --push --prune`

## Contributing, Security & Third-Party Notices

- [CONTRIBUTING.md](CONTRIBUTING.md) — setup, code-comment policy, local verification checklist, and PR asset/privacy disclosures
- [SECURITY.md](SECURITY.md) — vulnerability reporting and repository security boundaries
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) — community expectations
- [CHANGELOG.md](CHANGELOG.md) — release history
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — attributions, SPDX licenses, and shipping-boundary quarantines for vendored skills and `tools/web-ecosystem/` submodules

## License

Released under the [Apache License 2.0](LICENSE) (see [NOTICE](NOTICE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

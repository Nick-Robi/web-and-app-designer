# Model Efficiency, Adaptive Provider Routing & Token Optimization Guide

> **Policy Invariant (`studio/model_catalog.json` v2.0.0 — `gemini_first_adaptive`)**: Every studio agent profile declares adaptive `model: inherit`, a durable `capability_tier`, and a `thinking_level`. Routine work prefers available **Google/Gemini** models resolved dynamically at runtime. Head agents and orchestrators (`production_orchestrator`, `web_designer`, `app_designer`, `studio_curator`) may autonomously select cross-family models (**Anthropic Claude**, **OpenAI GPT/Codex**, **xAI Grok**) and adjust `thinking_level` at delegation boundaries whenever task effectiveness or independent cross-family grading warrants it — **no magic phrase required**. If a user prompt explicitly specifies `"gemini only"`, cross-family escalation is disabled for that run.

## 1. Canonical 5-Tier Capability Taxonomy

Decoupling role definitions from ephemeral model version IDs ensures CI never breaks when new models ship (`gemini-5-*`, `claude-*-6`, `gpt-7-*`) or when `studio/model_catalog.json` ages.

| `capability_tier` | Default `thinking_level` | Purpose | Current Advisory Gemini Examples | Advisory Cross-Family Examples | Studio Roles (27 total) |
|---|---:|---|---|---|---|
| `frontier_reasoning` | `high` (`xhigh` for M0/security/grading arbitration) | Multi-agent orchestration, web/app head direction, security threat modeling, policy/legal audits, QA sign-off, analytics, curation | `gemini-4-neon`, `gemini-4-carbon` | `claude-opus-5-5`, `claude-fable-5-2`, `gpt-6.2-astra`, `grok-4.7` | `production_orchestrator`, `web_designer`, `app_designer`, `studio_curator`, `security_engineer`, `policy_analyst`, `qa_lead`, `product_analyst` |
| `frontier_coding` | `high` | Production web frontends, APIs/Postgres, native/cross-platform apps, auth/billing, PCI commerce | `gemini-4-neon` | `claude-opus-5-5`, `gpt-6.2-sol`, `grok-4.7` | `frontend_engineer`, `backend_engineer`, `native_app_engineer`, `account_engineer`, `commerce_engineer` |
| `frontier_multimodal` | `medium` (`high` for hero UI/visual grading) | Brand identity, design systems/UI craft, interaction motion, UX writing/content design | `gemini-4-argon` | `claude-sonnet-5-5`, `gpt-5.4`, `grok-4.7` | `brand_designer`, `ui_designer`, `motion_designer`, `content_designer` |
| `balanced_workhorse` | `medium` | UX research ops, growth/SEO/ASO, pricing, Playwright/mobile E2E, release ops, CI/CD, adversarial & accessibility usability testing | `gemini-4-hydrogen`, `gemini-3.8-flash` | `claude-sonnet-5-5`, `gpt-5.3-codex`, `grok-4.20-multi-agent` | `ux_researcher`, `growth_strategist`, `monetization_designer`, `test_automation_engineer`, `release_engineer`, `ci_expert`, `usability_tester_chaos_breaker`, `usability_tester_accessibility` |
| `fast_throughput` | `low` | Bulk localization key/pseudo-L10n sweeps and blind first-run newcomer usability simulation | `gemini-3.5-flash-lite` | `claude-haiku-5-5`, `gpt-6-luna`, `grok-4.20` | `localization_lead`, `usability_tester_newcomer` |

### Deprecation Guard
- Deprecated model prefixes (`gemini-2.5-*`, `gemini-2.0-*`, `gemini-1.*`) and retired external IDs (`o3`, `o4-mini`, `grok-3`, `grok-code-fast-1`) are **hard-blocked** on agent profile pins and catalog defaults by `scripts/check_repository.py`, and emit explicit **warnings** in advisory catalog examples (`capability_tiers`, `gemini_fallback_order`, `swarm_alternative_providers`) via `scripts/model_efficiency.py audit` and `scripts/studio_curator.py check`.
- Opt-in pinned valid non-deprecated models (including future releases such as `gemini-6-*` or `claude-*-7`) are preserved by `scripts/model_efficiency.py sync-agents --check` as `explicit_pins` (not drift) whenever `capability_tier` and `thinking_level` match.

## 2. Automated Adaptive Routing & Zero-Maintenance CI

All automation lives in [`scripts/model_efficiency.py`](../scripts/model_efficiency.py) backed by [`studio/model_catalog.json`](../studio/model_catalog.json) and tested by [`scripts/test_model_efficiency.py`](../scripts/test_model_efficiency.py).

### 2.1 Resolving a Role's Model at Runtime

```bash
python scripts/model_efficiency.py resolve --role frontend_engineer
python scripts/model_efficiency.py resolve --role frontend_engineer --available-models gemini-4-neon,gemini-3.8-flash
python scripts/model_efficiency.py resolve --role qa_lead --provider claude
python scripts/model_efficiency.py resolve --role qa_lead --provider claude --prompt "gemini only review"
```

- **Default (`--provider gemini`)**: resolves `inherit` (runtime-selected) or the best available active Gemini model for the role's `capability_tier` when `--available-models` / `.gemini/available_models.json` is supplied.
- **Autonomous cross-family (`--provider claude|openai|xai`)**: succeeds immediately under `gemini_first_adaptive` (no magic phrase required), returning the advisory suggestion for that role's tier/profile.
- **Explicit Gemini restriction**: if `--prompt` contains `"gemini only"` (or similar explicit restriction), cross-family escalation is blocked and the resolver returns Gemini.

### 2.2 Syncing Agent Profiles & Live Google/Gemini Account Discovery

```bash
python scripts/model_efficiency.py sync-agents --check
python scripts/model_efficiency.py sync-agents --apply
python scripts/model_efficiency.py sync-agents --pin-models --apply
python scripts/model_efficiency.py sync-gemini
```

- Default `sync-agents` enforces canonical adaptive frontmatter (`model: inherit`, `capability_tier`, `thinking_level`) across all 27 `.gemini/agents/*.md` files. Pass `--pin-models` only if a deployment explicitly opts into pinned model IDs.
- `sync-gemini` queries `GET https://generativelanguage.googleapis.com/v1beta/models` via `GEMINI_API_KEY` (or `GOOGLE_API_KEY`), caches `.gemini/available_models.json`, and reports any newly released Gemini models informatively without failing CI.

### 2.3 Continuous Governance (Never Breaks on New Models or Calendar Age)

- **Every Push & PR** ([`.github/workflows/studio-ci.yml`](../.github/workflows/studio-ci.yml)) & **Weekly Schedule** ([`.github/workflows/model-efficiency-check.yml`](../.github/workflows/model-efficiency-check.yml)):
  ```bash
  python scripts/model_efficiency.py audit
  python scripts/model_efficiency.py sync-agents --check
  python scripts/model_efficiency.py token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200
  ```
- `studio/model_catalog.json` age beyond `advisory_refresh_days` (`90` days) and newly released unlisted models are strictly **non-blocking advisory warnings** — even if `--fail-on-stale` is passed.

## 3. Repository Token-Efficiency Architecture

1. **Progressive Disclosure**: Load only the target agent profile, its primary `SKILL.md`, and the specific `wiki/*.md` page needed.
2. **MCP Tool-Schema Pruning**: Only three headless/pinned MCP servers are configured (`playwright`, `chrome_devtools`, `mobile`), attached strictly to roles that use them; `token-report` verifies `mcp_browsers_headless: true`.
3. **Adaptive Frontmatter Slimming**: Storing `model: inherit` + `capability_tier` + `thinking_level` in `.gemini/agents/*.md` keeps every profile under the `800`-token budget and `GEMINI.md` under the `1,200`-token ceiling.
4. **Prefix-Cache Hygiene & Delegation-Boundary Routing**: Switch models or `thinking_level` only at sub-agent delegation boundaries, keeping static governance instructions ahead of dynamic state to preserve ~90% cached input token discounts.

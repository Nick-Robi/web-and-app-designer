# Web & App Production Studio

On any defect follow `tools/rehab/DEFECTS.md` immediately.

Websites, web apps, native/cross-platform apps (`ai_first_autonomous`, `hybrid_ai`, `human_only`). Scope/roles/state: [PRODUCTION.md](PRODUCTION.md), [studio/ROSTER.md](studio/ROSTER.md), [studio/WORKBOARD.md](studio/WORKBOARD.md).

## Direction, Delegation & Routing

- **Lead & Heads**: `production_orchestrator` ([production-orchestrator](.agents/skills/production-orchestrator/SKILL.md), `/orchestrate`, `scripts/studio_orchestrator.py`): `route-skill`/`route`/`capability-map`/`audit-pipelines`/`route-pipeline`, `build-brief --skills`, Default-FAIL. **`web_designer`** (web/PWA) & **`app_designer`** (native/desktop) own Design Razor, Cut Order, `M0->M6`. Route `planner` (`>=3` files), `gc-sweeper` (GC), `studio_curator`, `skill-scout`.
- **Locations & Disclosure**: `.gemini/agents/*.md`, `.agents/skills/*/SKILL.md`, `.gemini/commands/*.toml`, [.gemini/settings.json](.gemini/settings.json) (`playwright`, `chrome_devtools`, `mobile`), `.agents/plugins/*`, [studio/toolkit_catalog.json](studio/toolkit_catalog.json). Dynamic `route-skill` ownership spans `@role`, `invoke_subagent`, Claude `Agent`, OpenAI `spawn_agent`, `delegate_task`, `/swarm`, `/boost`, `run_workflow` (`cross_harness_tools`); load profile + `SKILL.md` + contract only.
- **Gemini-First (`gemini_first_adaptive`)**: Profiles use `model: inherit`, `capability_tier`, `thinking_level` ([studio/model_catalog.json](studio/model_catalog.json)). Default Gemini; heads pick `claude`/`openai`/`xai` + `thinking_level` (honor `"gemini only"`). Deprecated `gemini-2.5-*`/`2.0-*`/`1.*` pins fail (`scripts/model_efficiency.py`).
- **Single-Writer, Default-FAIL & Grading**: One writer per shared schema/token/config; separate reviewer. Default-FAIL JSON (`PASS|FAIL|HOLD`) + raw evidence (usability: `.agents/skills/qa-lead/resources/usability_report.schema.json`). Grade via `scripts/grading_rubric.py` (`10/10` anchors, `<3.0` cap, `<5.0 DISCARD` + `$deep-research`, no self-review); else keep acceptance open.

## Autonomy, Doc & Rehab Invariants

- **Mode & Provenance**: Lock mode at `M0` (`human_only` blocks gen-AI media). Log licenses in `product/brand/` & `THIRD_PARTY_NOTICES.md`; label AI media (EU AI Act Art. 50); run `policy_analyst` pre-launch.
- **Doc Policy**: `production_orchestrator`: `studio/WORKBOARD.md`/`handoff.md`; `web_designer`/`app_designer`: `PRODUCTION.md`, `studio/WORKBOARD.md`, `handoff.md`, `studio/ROSTER.md`, `GEMINI.md` (contracts); `policy_analyst`: owner-approved legal `.md`; `content_designer`: `product/content/**`/locale JSON/CMS; others: no new `.md`.
- **Product & Security**: Keep code/assets in `product/`. Hit WCAG 2.2 AA, CWV (`LCP<=2.5s`, `INP<=200ms`, `CLS<=0.1`), `web_quality_pipeline.py`, Apple HIG, Material 3. Consent-gated zero-PII, zero secrets, shared contracts (log device/OS/browser/build), `security_engineer` on auth/billing/uploads/webhooks; refer budget/rights/pricing/markets/launch to owner.
- **Rehab & Non-Destruction**: Run `tools/rehab/anti_slop_lint.py --repo . --changed-only --baseline .rehab-baseline.json` (ratchet only at commit time from Lead/human terminal); preserve dynamic imports/manifests, vendored licenses, `.gemini`/`.claude` parity, submodules, `product/web/`; quarantine dead files to `.archive/gc-quarantine/`. Exemplars: `scripts/claude_adapter.py:1-241`, `scripts/test_claude_adapter.py:1-134`, `scripts/test_wiki_sync.py:1-173`.

## Code Comments

Code says *what*; only single-line `WHY(<kind>):` comments (`spec`, `platform`, `perf`, `invariant`, `compat`) allowed. No block comments, no JSDoc, no docstrings. A comment that explains any ticket belongs in the commit, the issue, or the MR. Lint suppression comments are not an exemption: fix the finding instead. Removals need `WHY-Removed:`. Keep shebangs, type directives, narrative signals, banners, `.gitignore`, legal notices. Enforced by `scripts/comment_rules.ts` (`.agents/rules/code-comments.md`).

## Routing & Budget

| Need | Load / Run |
|---|---|
| Vision, mode, `M0 -> M6` | [PRODUCTION.md](PRODUCTION.md) · [handoff.md](handoff.md) |
| Roles, state, catalog | [studio/ROSTER.md](studio/ROSTER.md) · [studio/WORKBOARD.md](studio/WORKBOARD.md) · [wiki/AGENT_CATALOG.md](wiki/AGENT_CATALOG.md) |
| Skills, tools, CLIs | [wiki/README.md](wiki/README.md) · [wiki/COMMANDS_AND_SKILL_CALLS.md](wiki/COMMANDS_AND_SKILL_CALLS.md) · [studio/toolkit_catalog.json](studio/toolkit_catalog.json) |
| Routing & token audit | `scripts/studio_orchestrator.py` · `scripts/model_efficiency.py` |

- **Token ceiling**: `GEMINI.md <= 1200` tokens (`scripts/model_efficiency.py`); ask owner before raising.

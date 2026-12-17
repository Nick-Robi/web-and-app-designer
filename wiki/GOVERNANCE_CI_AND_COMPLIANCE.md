# Governance, CI/CD & Compliance

## 1. Authority model

| Decision | Owner | Reviewer |
|---|---|---|
| Routing, waves, handoff acceptance | `production_orchestrator` | `qa_lead` |
| Product vision, scope razor, cut order, `M0 -> M6` verdicts (web) | `web_designer` | `qa_lead` |
| Product vision, scope razor, cut order, `M0 -> M6` verdicts (native and cross-platform apps) | `app_designer` | `qa_lead` |
| Budget, pricing, markets, licenses, launch, legal sign-off | Project owner | `policy_analyst` advises |
| Studio tooling, skills, models, MCP, CI pins | `studio_curator` | `security_engineer`, `ci_expert` |

Every artifact has **one writer** (its `write_globs`) and a **different reviewer role**. Handoffs are Default-FAIL typed JSON validated by `python scripts/studio_orchestrator.py validate-handoff <file> --require-pass`.

## 2. Autonomy & AI-Content modes

The owner locks one mode in `PRODUCTION.md` at `M0` (`ai_first_autonomous`, `hybrid_ai`, `human_only`; see `GEMINI.md`). In every mode:
- each asset's source and license is recorded in `product/brand/licenses.json`;
- AI-generated media is labeled where law or a platform requires it (EU AI Act Art. 50);
- third-party code licenses are tracked in `THIRD_PARTY_NOTICES.md`.

## 3. Milestone gates (`M0 -> M6`)

| Gate | Name | Default-FAIL evidence |
|---|---|---|
| `M0` | Discovery | `PRODUCTION.md` filled; research plan; initial threat model; asset-license plan |
| `M1` | Definition | Stack decision (`web-app-stack`), data model and API contract (`app-data-architecture`), design tokens, tracking plan, IA/navigation |
| `M2` | Prototype | Clickable top journeys; first usability panel (`python scripts/web_quality_pipeline.py audit-usability`) |
| `M3` | Alpha | Core journeys end-to-end; CI green; E2E smoke; no critical accessibility issues |
| `M4` | Beta | Feature complete; budgets met (`python scripts/web_quality_pipeline.py audit-budget`, `audit-html`, `audit-contrast`); security and privacy review; full usability panel |
| `M5` | Launch | Production deploy or store approval; rollback drill; monitoring; legal pages; owner Go |
| `M6` | Operate | Metrics review against North Star and guardrails; error budget; next-cycle plan |

Gate verdicts are JSON files validated against `.agents/skills/test-automation-engineer/resources/milestone_gate.schema.json` with `python scripts/web_quality_pipeline.py audit-gate <gate.json>`. Independent market-calibrated grading reports (`0–10` scale anchored to Linear/Stripe/Apple `10/10`, hard caps `< 3.0` on severe defects, `< 5.0 DISCARD` + `deep-research` redesign) are evaluated via `python scripts/grading_rubric.py evaluate <grade.json>` and enforced when attached to handoffs or gate payloads.

## 4. Quality budgets (defaults; override in `PRODUCTION.md`)

- **Accessibility:** WCAG 2.2 AA.
  - Keyboard reachable, with visible focus.
  - Text contrast ≥ 4.5:1 (3:1 for large text and UI).
  - Touch targets ≥ 24×24 CSS px (44×44 pt on iOS, 48×48 dp on Android).
  - Reduced-motion fallbacks.
- **Performance:** at p75 in the field, LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1. Initial-route JS ≤ 170 KB gzip, CSS ≤ 50 KB, single image ≤ 200 KB.
- **SEO** (public web): unique `<title>` and meta description, canonical URL, `lang`, Open Graph tags, a crawlable sitemap, and structured data where relevant.
- **Mobile:** cold start ≤ 2 s on a mid-tier device; crash-free sessions ≥ 99.5 %; works offline for the core journey where promised.

## 5. Privacy, licensing & store compliance

- **Data protection:**
  - Data minimization; consent before non-essential cookies or analytics (ePrivacy/GDPR).
  - A record of processing.
  - Data export and deletion (GDPR Art. 15/17); in-app account deletion for iOS apps.
- **App stores:**
  - App Store privacy nutrition labels and Google Play Data Safety form, kept consistent with actual SDK behavior.
  - Store review notes and demo credentials prepared by `growth_strategist` and `policy_analyst`.
- **Licensing:** open-source licenses are tracked through lockfile SBOMs. Copyleft (GPL/AGPL) is blocked by default pending `policy_analyst` review.
- **PR/MR legal note:** every PR that adds third-party or AI-generated assets includes the asset/license table described in `studio/ASSETS.md`.

## 6. Slash commands & curator lanes

| Command | Acting agent | Purpose |
|---|---|---|
| `/orchestrate` | `production_orchestrator` | Triage, route, check waves, brief, and validate handoffs |
| `/studio-updates` | `studio_curator` | Freshness audit of agents, skills, models, MCP servers, CI pins, and submodules |
| `/skill-scout` | `studio_curator` | Discover and quarantine-inspect an external skill when no local skill fits |

Curator upgrade lanes:
- **A:** models and agents.
- **B:** vendored skills (with security re-hardening).
- **C:** submodules and the manifest (gitlink and manifest SHA bumped together).
- **D:** MCP servers and CI actions.

All lanes enforce a ≥ 7-day cooldown (0 days for verified CVEs) and an SPDX license-drift check.

## 7. CI/CD matrix

| Platform | File | Jobs |
|---|---|---|
| GitHub Actions | `.github/workflows/studio-ci.yml` | Ubuntu and Windows: repo integrity, wiki drift (`COMMANDS_AND_SKILL_CALLS.md` & `AGENT_CATALOG.md`), model audit (`<= 1200` `GEMINI.md`), roster audit, Python/Node tests, strict comment linter, and PR `--why-only` diff gate |
| GitHub Actions | `.github/workflows/model-efficiency-check.yml` | Weekly model catalog audit and token budgets |
| GitHub Actions | `.github/workflows/studio-curator-check.yml` | On-demand and weekly offline curator check |
| GitLab CI | `.gitlab-ci.yml` | The same gates; `PIPELINE_MODE=all` or `model-efficiency` |

Wiki publishing: `python scripts/wiki_sync.py publish-github --push` (or `publish-gitlab --push`) renders `wiki/` to the GitHub or GitLab project wiki; preview locally with `build-github --out <dir>` or `build-gitlab --out <dir>`.

## 8. Code comment rule

Code says *what*; only single-line `WHY(<kind>):` comments (`spec`, `platform`, `perf`, `invariant`, or backticked `compat`) anchored to an external web/app constraint are permitted (no excuses, hedging, ticket explanations, or lint suppressions). Removals require a `WHY-Removed:` commit trailer. Enforced by `node scripts/comment_rules.ts` across web and native app languages (`--why-only` in PR CI; see `GEMINI.md` and `.agents/rules/code-comments.md`).

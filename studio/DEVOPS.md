# Build, CI/CD, and release operations

## Directory map

| Path | Purpose | Owner |
|---|---|---|
| `product/web/` | Web client (site or web app) | `frontend_engineer` |
| `product/api/`, `product/db/`, `product/workers/` | API, schema/migrations, background jobs | `backend_engineer` |
| `product/mobile/`, `product/desktop/` | Native and cross-platform clients | `native_app_engineer` |
| `product/services/auth/`, `product/services/billing/` | Identity, sessions, billing, entitlements | `account_engineer` |
| `product/services/commerce/`, `product/packages/commerce/` | Catalog, cart, checkout, payments, tax, shipping, orders, refunds, payouts | `commerce_engineer` |
| `product/packages/ui/`, `product/packages/design-tokens/` | Shared components and W3C tokens | `ui_designer` |
| `product/packages/motion/` | Motion tokens and primitives | `motion_designer` |
| `product/packages/shared/` | Shared types, API client, validation schemas | `frontend_engineer` |
| `product/locales/`, `product/content/` | Locale catalogs; structured copy | `localization_lead`, `content_designer` |
| `product/tests/e2e/`, `product/tests/visual/`, `product/qa/` | E2E, visual regression, gate JSON | `test_automation_engineer` |
| `product/release/`, `product/infra/` | Deploy configs, IaC, store metadata pipelines | `release_engineer` |
| `.github/workflows/`, `.gitlab-ci.yml` | CI pipelines | `ci_expert` |
| `scripts/`, `.agents/`, `.gemini/`, `tools/`, `wiki/` | Studio tooling (never shipped) | `studio_curator` |

## Trunk-based development, pushes, and merges

- Use short-lived branches off `main` and merge through PR/MR with required checks and one independent reviewer role.
- Hide incomplete work behind feature flags, never on long-lived branches.
- Use Conventional Commits; release notes are generated from commit history.
- Do not force-push to `main`.

## CI governance and local replay

Run locally before pushing (CI runs the same commands):

```bash
python scripts/check_repository.py
python scripts/wiki_sync.py index --check
python scripts/model_efficiency.py audit
python scripts/model_efficiency.py sync-agents --check
python scripts/studio_orchestrator.py audit-roster
python scripts/studio_orchestrator.py audit-pipelines
python scripts/grading_rubric.py anchors --format json
python scripts/studio_curator.py check
python -m unittest discover -s scripts -p "test_*.py"
node scripts/comment_rules.ts --staged
```

Product pipelines, once `product/` exists:

- **Web:** typecheck, lint, unit tests, `build`, then:
  - `python scripts/web_quality_pipeline.py audit-budget product/web/dist`
  - `python scripts/web_quality_pipeline.py audit-html product/web/dist`
  - Playwright E2E plus axe, then Lighthouse CI.
- **API:** typecheck, unit tests, contract tests (OpenAPI diff), migration dry run against an ephemeral Postgres.
- **Mobile:** typecheck, unit tests, EAS or Gradle/Xcode builds, Maestro/Detox smoke on a simulator or emulator.
- **Gates:** each milestone writes gate JSON to `product/qa/`, verified by `python scripts/web_quality_pipeline.py audit-gate`.

Pin all third-party CI actions to full commit SHAs, use OIDC for cloud deploys, and grant least-privilege tokens.

## Immutable promotion tracks

`preview (per PR) → staging → production`, plus `internal → TestFlight / Play internal → beta → store` for apps.

- Build once and promote the same artifact (container digest, static bundle hash, signed binary).
- Run database migrations with expand/contract steps, separate from code deploys.
- Before every production deploy, have a verified rollback (instant redeploy of the previous artifact) and feature flags that can be turned off.
- Store submissions need screenshots, privacy nutrition labels / Data Safety form, and review notes, prepared by `growth_strategist` and `policy_analyst`.

## Per-project accounts & license gates

Credentials stay with the owner, in a secrets manager or CI secret store. Agents request access and never commit secrets. Check at `M0`:
- domain registrar and DNS;
- hosting and CDN;
- database;
- Apple Developer and Google Play;
- analytics, error tracking, email, and payments;
- code-signing certificates.

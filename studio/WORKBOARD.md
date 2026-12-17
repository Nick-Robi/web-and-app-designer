# Head designers' workboard

`web_designer` and `app_designer` own this board; `production_orchestrator` updates wave state. Keep cards short; link evidence (commands, CI runs, gate JSON) instead of pasting prose.

## Discovery wave (`M0`)

- [x] Owner brief captured in `PRODUCTION.md` (vision, users, mode, platforms, non-goals) — `web_designer` / `app_designer`
- [ ] Research plan and recruiting criteria — `ux_researcher`
- [ ] Competitive and SEO/ASO landscape scan — `growth_strategist`
- [ ] Privacy, consent, and store-policy constraints — `policy_analyst`
- [x] Initial threat model (STRIDE) for auth, billing, and data flows — `security_engineer` (review FAIL → findings fixed; independent re-review PASS)
- [ ] Brand inputs and asset-license plan — `brand_designer`

### Device & browser lab

| Class | Reference device / browser | Used for |
|---|---|---|
| Low-end mobile | *(e.g. Moto G-class Android, Chrome)* | INP/LCP budgets, cold start |
| High-end mobile | *(e.g. current iPhone, Safari)* | Visual QA, VoiceOver |
| Desktop | *(e.g. Windows Chrome/Edge, macOS Safari/Firefox)* | Layout, keyboard, NVDA |

## Definition and build queue (`M1 -> M4`)

- [x] Stack decision record (`web-app-stack`) — `frontend_engineer`, `backend_engineer`, `native_app_engineer`
- [x] Data model and API contract (`app-data-architecture`) — `backend_engineer` (`product/web/src/lib/schema.ts`)
- [x] Design tokens and component inventory — `ui_designer` (2026-12-03 professional redesign: violet/cyan tokens in `globals.css`, `audit-contrast` PASS on 22 pairs)
- [ ] Owner verifies seeded resume facts (HHS bullets, skills, job title) before launch — owner
- [ ] Tracking plan (`tracking_plan.schema.json`) — `product_analyst`
- [ ] E2E and accessibility gate in CI — `test_automation_engineer`, `ci_expert` (Playwright suite exists locally: 26 pass; CI wiring open; a11y review FAIL → 9 findings fixed; independent re-review PASS)

### Milestone gates (`M0 -> M6`)

| Gate | Status | Verdict JSON | Reviewer |
|---|---|---|---|
| `M0` Discovery | Open | — | `qa_lead` |
| `M1` Definition | Not started | — | `qa_lead` |
| `M2` Prototype | Not started | — | `qa_lead` |
| `M3` Alpha | Not started | — | `qa_lead` |
| `M4` Beta | Not started | — | `qa_lead` |
| `M5` Launch | Not started | — | `qa_lead` + owner |
| `M6` Operate | Not started | — | `qa_lead` |

## Card lifecycle

`Backlog → Ready (owner, acceptance criteria, write_globs) → In progress (one writer) → Review (different role, Default-FAIL JSON) → Done (evidence linked) | Hold (blocker + escalation target)`.

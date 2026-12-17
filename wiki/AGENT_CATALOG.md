# Studio Agents Catalog

Complete generated catalog of all local studio agents in [`.gemini/agents/`](../.gemini/agents/).
Every profile declares `model: inherit`, `capability_tier`, and `thinking_level` backed by advisory [`studio/model_catalog.json`](../studio/model_catalog.json) (`gemini_first_adaptive`).

> Load only the profile you need, plus its primary `SKILL.md`. Read-only roles never write files; they return Default-FAIL JSON verdicts. Keep tables current via `python scripts/wiki_sync.py index` (checked in CI by `wiki_sync.py index --check`).

## Head designers

| Head | Owns | Typical surfaces | Escalates to |
|---|---|---|---|
| `web_designer` | Websites, landing pages, content sites, SaaS and other web apps, PWAs | `product/web`, `product/api`, `product/packages` | Owner (budget, pricing, launch, legal) |
| `app_designer` | iOS, Android, desktop, and cross-platform apps (React Native/Expo, Flutter, SwiftUI, Compose, Tauri/Electron) | `product/mobile`, `product/desktop`, shared packages | Owner (budget, pricing, store launch, legal) |

Route via `python scripts/studio_orchestrator.py route --platform <web|ios|android|desktop|cross-platform>`.

## Usability panel

Three read-only personas (`usability_tester_newcomer`, `usability_tester_chaos_breaker`, `usability_tester_accessibility`) run via `playwright` / `mobile` MCPs and emit reports validated with `python scripts/web_quality_pipeline.py audit-usability`. Ask for a `"full usability panel"` to include all three plus `qa_lead`.

<!-- BEGIN GENERATED:agent-catalog -->
**27** studio agents in [`.gemini/agents/`](../.gemini/agents/).

## Pod 1 · Direction, Orchestration & Curation

| Role | Mode | Tier · Thinking | Advisory Gemini | Primary skill | Also loads | MCPs | Purpose |
|---|---|---|---|---|---|---|---|
| [`production_orchestrator`](../.gemini/agents/production_orchestrator.md) | writer | `frontier_reasoning` · `high` | `inherit` | `production-orchestrator` | `deep-research`, `skill-scout`, `planner`, `gc-sweeper` | - | Default first-call operational orchestrator that triages web/app requests, routes them to the web_designer or… |
| [`web_designer`](../.gemini/agents/web_designer.md) | writer | `frontier_reasoning` · `high` | `inherit` | `web-designer` | `deep-research`, `skill-creator`, `skill-scout`, `planner`, `design-taste-frontend`, `impeccable`, `web-quality-audit`, `seo` | `playwright`, `chrome_devtools` | Head web designer and gate authority for websites and browser-first web apps: product vision, information… |
| [`app_designer`](../.gemini/agents/app_designer.md) | writer | `frontier_reasoning` · `high` | `inherit` | `app-designer` | `deep-research`, `skill-creator`, `skill-scout`, `planner`, `unslop-anything`, `mobile-ios-design`, `impeccable`, `make-interfaces-feel-better` | `playwright`, `mobile` | Head app designer and gate authority for iOS, Android, desktop, and PWA apps: product vision, navigation and… |
| [`studio_curator`](../.gemini/agents/studio_curator.md) | writer | `frontier_reasoning` · `high` | `inherit` | `studio-curator` | `skill-creator`, `skill-scout`, `deep-research`, `mcp-builder`, `monid`, `planner`, `gc-sweeper` | - | Studio maintenance agent that keeps agents, skills, model routing, MCP bridges, CI pins, and linked web/app… |

## Pod 2 · Product Engineering & Data

| Role | Mode | Tier · Thinking | Advisory Gemini | Primary skill | Also loads | MCPs | Purpose |
|---|---|---|---|---|---|---|---|
| [`frontend_engineer`](../.gemini/agents/frontend_engineer.md) | writer | `frontier_coding` · `high` | `gemini-4-neon` | `frontend-engineer` | `deep-research`, `web-app-stack`, `app-data-architecture`, `web-perf`, `core-web-vitals`, `webapp-testing`, `gemini-frontend-design` | `playwright`, `chrome_devtools` | Frontend engineer for production web apps and sites: React/Next.js/Vite/Astro/SvelteKit, TypeScript, routing… |
| [`backend_engineer`](../.gemini/agents/backend_engineer.md) | writer | `frontier_coding` · `high` | `gemini-4-neon` | `backend-engineer` | `app-data-architecture`, `nodejs-backend-patterns`, `supabase-postgres-best-practices`, `mcp-builder`, `monid`, `deep-research` | - | Backend engineer for APIs, data models, background jobs, caching, realtime, and integrations… |
| [`native_app_engineer`](../.gemini/agents/native_app_engineer.md) | writer | `frontier_coding` · `high` | `gemini-4-neon` | `native-app-engineer` | `react-native-architecture`, `mobile-ios-design`, `unslop-anything`, `app-data-architecture`, `deep-research` | `mobile` | Native and cross-platform app engineer for iOS, Android, and desktop: Swift/SwiftUI, Kotlin/Jetpack Compose… |
| [`account_engineer`](../.gemini/agents/account_engineer.md) | writer | `frontier_coding` · `high` | `gemini-4-neon` | `account-engineer` | `deep-research`, `app-data-architecture`, `supabase-postgres-best-practices`, `nodejs-backend-patterns` | - | Identity, auth, billing, and entitlement engineer: sign-in (passkeys, OAuth 2.1/OIDC), sessions, roles… |
| [`commerce_engineer`](../.gemini/agents/commerce_engineer.md) | writer | `frontier_coding` · `high` | `gemini-4-neon` | `commerce-engineer` | `deep-research`, `stripe-best-practices`, `pci-compliance`, `app-data-architecture`, `supabase-postgres-best-practices` | `playwright` | Commerce and payments engineer for shopfronts and checkouts: catalog, cart, checkout, Stripe/Adyen/PayPal… |
| [`product_analyst`](../.gemini/agents/product_analyst.md) | writer | `frontier_reasoning` · `high` | `inherit` | `product-analyst` | `app-data-architecture`, `monid`, `deep-research` | - | Product analytics and experimentation analyst: tracking plans, privacy-safe event instrumentation, funnels… |

## Pod 3 · Product Design, Brand & Content

| Role | Mode | Tier · Thinking | Advisory Gemini | Primary skill | Also loads | MCPs | Purpose |
|---|---|---|---|---|---|---|---|
| [`ux_researcher`](../.gemini/agents/ux_researcher.md) | read-only | `balanced_workhorse` · `medium` | `inherit` | `ux-researcher` | `accessibility`, `deep-research`, `monid`, `webapp-testing` | `playwright` | UX researcher for discovery interviews, usability studies, journey mapping, information architecture testing… |
| [`ui_designer`](../.gemini/agents/ui_designer.md) | writer | `frontier_multimodal` · `medium` | `inherit` | `ui-designer` | `gemini-frontend-design`, `design-taste-frontend`, `unslop-anything`, `impeccable`, `emil-design-eng`, `web-design-guidelines`, `make-interfaces-feel-better`, `accessibility`, `deep-research`, `webapp-testing` | `playwright` | UI and design-system designer: W3C design tokens, component library, typography and color scales, responsive… |
| [`brand_designer`](../.gemini/agents/brand_designer.md) | writer | `frontier_multimodal` · `medium` | `inherit` | `brand-designer` | `design-taste-frontend`, `impeccable`, `deep-research` | - | Brand and visual designer: identity, logo usage, color and type systems, imagery and illustration direction… |
| [`content_designer`](../.gemini/agents/content_designer.md) | writer | `frontier_multimodal` · `medium` | `inherit` | `content-designer` | `deep-research`, `design-taste-frontend`, `seo` | - | Content and UX writing designer: voice and tone, microcopy, onboarding, empty/error states, notifications… |
| [`motion_designer`](../.gemini/agents/motion_designer.md) | writer | `frontier_multimodal` · `medium` | `inherit` | `motion-designer` | `deep-research`, `emil-design-eng`, `make-interfaces-feel-better`, `design-taste-frontend` | `playwright` | Motion and interaction designer: transitions, micro-interactions, gestures, loading choreography, and… |
| [`monetization_designer`](../.gemini/agents/monetization_designer.md) | writer | `balanced_workhorse` · `medium` | `inherit` | `monetization-designer` | `deep-research` | - | Pricing and monetization designer: plans and packaging, pricing pages, trials, paywalls, checkout flows, and… |
| [`localization_lead`](../.gemini/agents/localization_lead.md) | writer | `fast_throughput` · `low` | `inherit` | `localization-lead` | `deep-research` | - | Localization and internationalization lead: ICU MessageFormat catalogs, pseudo-localization, RTL, locale… |

## Pod 4 · Security, Quality, Growth & Release

| Role | Mode | Tier · Thinking | Advisory Gemini | Primary skill | Also loads | MCPs | Purpose |
|---|---|---|---|---|---|---|---|
| [`security_engineer`](../.gemini/agents/security_engineer.md) | read-only | `frontier_reasoning` · `high` | `inherit` | `security-engineer` | `deep-research`, `pci-compliance` | - | Application security engineer: STRIDE threat models, OWASP ASVS/Top 10 and MASVS reviews, auth/session… |
| [`policy_analyst`](../.gemini/agents/policy_analyst.md) | read-only | `frontier_reasoning` · `high` | `inherit` | `policy-analyst` | `deep-research`, `accessibility` | - | Privacy, legal, and platform-policy analyst: GDPR/CCPA, cookie consent, accessibility law (ADA, EAA), App… |
| [`growth_strategist`](../.gemini/agents/growth_strategist.md) | writer | `balanced_workhorse` · `medium` | `inherit` | `growth-strategist` | `seo`, `web-quality-audit`, `monid`, `deep-research` | `playwright` | Growth and launch strategist: positioning, SEO and content strategy, App Store Optimization, launch plans… |
| [`test_automation_engineer`](../.gemini/agents/test_automation_engineer.md) | writer | `balanced_workhorse` · `medium` | `inherit` | `test-automation-engineer` | `deep-research`, `webapp-testing`, `accessibility`, `web-perf` | `playwright`, `mobile` | Test automation engineer: Playwright/Cypress E2E, Maestro/Detox/XCUITest mobile flows, visual regression… |
| [`qa_lead`](../.gemini/agents/qa_lead.md) | read-only | `frontier_reasoning` · `high` | `inherit` | `qa-lead` | `deep-research`, `web-quality-audit`, `webapp-testing`, `accessibility` | `playwright` | QA lead and independent reviewer: test strategy, risk-based coverage, release readiness, bug triage, and… |
| [`release_engineer`](../.gemini/agents/release_engineer.md) | writer | `balanced_workhorse` · `medium` | `inherit` | `release-engineer` | `web-perf`, `deep-research` | - | Release engineer: environments, preview deploys, web hosting/CDN, mobile store builds and signing, feature… |
| [`ci_expert`](../.gemini/agents/ci_expert.md) | writer | `balanced_workhorse` · `medium` | `inherit` | `ci-expert` | `deep-research` | - | CI/CD expert for GitHub Actions and GitLab CI: pipelines, caching, preview deployments, test sharding, OIDC… |
| [`usability_tester_newcomer`](../.gemini/agents/usability_tester_newcomer.md) | read-only | `fast_throughput` · `low` | `inherit` | `usability-tester-newcomer` | `webapp-testing` | `playwright` | Blind first-run usability tester persona: completes onboarding and core tasks with no prior knowledge… |
| [`usability_tester_chaos_breaker`](../.gemini/agents/usability_tester_chaos_breaker.md) | read-only | `balanced_workhorse` · `medium` | `inherit` | `usability-tester-chaos-breaker` | `webapp-testing` | `playwright`, `mobile` | Adversarial usability tester persona: hunts broken states, race conditions, bad input, back-button and… |
| [`usability_tester_accessibility`](../.gemini/agents/usability_tester_accessibility.md) | read-only | `balanced_workhorse` · `medium` | `inherit` | `usability-tester-accessibility` | `accessibility`, `webapp-testing`, `deep-research` | `playwright`, `mobile` | Accessibility usability tester persona: completes tasks keyboard-only, with screen readers, 200% zoom… |
<!-- END GENERATED:agent-catalog -->

# Commands & Skill Calls Index

One-page lookup for **every way to invoke the studio**: Gemini CLI slash commands, `@agent` calls, skill loads, deterministic `scripts/` CLI subcommands, Node tooling, and CI entry points, each with its intended purpose.

<!-- BEGIN GENERATED:counts -->
**3** slash commands · **27** agent calls · **46** CLI commands · **55** skills
<!-- END GENERATED:counts -->

> **Keep it current:** the tables marked *generated* are rebuilt from `.gemini/commands/*.toml`, `.gemini/agents/*.md` frontmatter, `.agents/skills/*/SKILL.md` frontmatter, every script's argparse `help=` text, and the CI files by `python scripts/wiki_sync.py index`. CI fails on drift (`python scripts/wiki_sync.py index --check`), so edit the sources, not the generated rows. The hand-written sections (*Quick Intent Lookup*, *How Calls Work*, *Node Tooling*) are edited here directly.

## Quick Intent Lookup

| I want to… | Call | Why this one |
|---|---|---|
| Start any request or find out who owns it | `/orchestrate` · `python scripts/studio_orchestrator.py route --prompt "<task>" --platform web --format markdown` | First-call triage: effort tier, head designer, owning specialists, waves, and tripwires. |
| Decide scope, IA, or a milestone Go/Hold/Kill for a website or web app | `@web_designer` | Head designer for the web. |
| Decide scope, navigation, or a milestone Go/Hold/Kill for a mobile or desktop app | `@app_designer` | Head designer for native and cross-platform apps. |
| Choose a framework and scaffold `product/` | `@frontend_engineer` / `@native_app_engineer` with the `web-app-stack` skill | Decision record, then scaffold. |
| Design the data model, API, or migrations | `@backend_engineer` with `app-data-architecture` | Postgres, RLS, expand/contract, offline sync. |
| Add login, passkeys, subscriptions, or billing | `@account_engineer` + `@security_engineer` | Auth and billing with an independent security review. |
| Build a shopfront, cart, checkout, or marketplace payouts | `@commerce_engineer` + `@security_engineer` + `@policy_analyst` | Loads `stripe-best-practices` and `pci-compliance`; PCI scope, tax, and withdrawal rules are reviewed independently. |
| Check HTML semantics, SEO, and accessibility of a build | `python scripts/web_quality_pipeline.py audit-html <dist-or-files>` | Zero-dependency static audit. |
| Check color contrast of design tokens | `python scripts/web_quality_pipeline.py audit-contrast --tokens <tokens.json>` | WCAG 2.2 contrast ratios. |
| Enforce JS/CSS/image bundle budgets | `python scripts/web_quality_pipeline.py audit-budget <dist>` | Gzip-size budgets per asset class. |
| Validate a PWA web app manifest | `python scripts/web_quality_pipeline.py audit-manifest <manifest.webmanifest>` | Installability fields and icon sizes. |
| Run the usability panel | Ask for a "full usability panel" · `@usability_tester_newcomer`, `@usability_tester_chaos_breaker`, `@usability_tester_accessibility` | Read-only personas; validate reports with `python scripts/web_quality_pipeline.py audit-usability <report.json>`. |
| Pass or fail a milestone | `python scripts/web_quality_pipeline.py audit-gate <gate.json>` | Default-FAIL gate JSON. |
| Check translations and pseudo-localize | `python scripts/l10n_pipeline.py audit-l10n <base.json> <locales...>` · `pseudo-l10n` | ICU/MF2 parity, CLDR plurals, BiDi isolation. |
| Do something no existing skill covers | `/skill-scout` · `python scripts/skill_scout.py discover "<keywords>"` | Checks local coverage first, then searches skills.sh with registry audits. |
| Vet an external skill before reading or importing it | `python scripts/skill_scout.py inspect <owner/repo/skill>` | Quarantined fetch with license, static-safety, audit, and cooldown gates. |
| Import a vetted external skill permanently | `python scripts/skill_scout.py vendor <owner/repo/skill> --commit <sha>` then `--apply` | Pinned copy with `NOTICE.md`; dry run by default; owner approval required. |
| Check agents, skills, models, MCPs, CI pins, and submodules for updates | `/studio-updates` · `python scripts/studio_curator.py check --online --format markdown` | Read-first freshness audit with P0–P3 triage. |
| Run several agents in parallel without write collisions | `python scripts/studio_orchestrator.py check-wave --roles <r1,r2,...>` | Detects overlapping `write_globs` and computes conflict-free waves. |
| Write a delegation prompt for a specialist | `python scripts/studio_orchestrator.py build-brief --role <role_id> --objective "<goal>"` | 7-part brief with model, constraints, and reviewer. |
| Inspect live agents, skills, MCPs, scripts, and global toolkits | `python scripts/studio_orchestrator.py capability-map --format markdown` | Dynamic capability map with specialist affinity. |
| Resolve skill slug or query to owning agent across Gemini/Claude/OpenAI | `python scripts/studio_orchestrator.py route-skill --skill <slug>` | Maps local/custom/cataloged skills to owning `.gemini/agents/*.md` and dispatch channels. |
| Get the canonical non-redundant stage pipeline | `python scripts/studio_orchestrator.py route-pipeline --pipeline <web-marketing\|web-app\|native-app\|commerce-account\|content-l10n\|security-release\|studio-maintenance> --format markdown` | Enforces stage boundaries and eliminates overlapping skills. |
| Audit skill/MCP wiring and overlap clusters | `python scripts/studio_orchestrator.py audit-pipelines --format json` | Detects unmapped skills, unused MCPs, and missing reviewers. |
| Grade a deliverable against commercial 10/10 anchors | `python scripts/grading_rubric.py evaluate <grade.json>` | Programmatic hard defect caps (`< 3.0`), anti-inflation check, and `< 5.0 DISCARD`. |
| Accept or reject a specialist's handoff | `python scripts/studio_orchestrator.py validate-handoff <handoff.json> --require-pass` | Default-FAIL JSON handoff and optional `grading_report` validation. |
| See which model or capability tier a role resolves to | `python scripts/model_efficiency.py resolve --role <role_id>` | Adaptive Gemini-first routing with autonomous cross-family escalation. |
| Keep prompts lean | `python scripts/model_efficiency.py token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200` | Token budgets for `GEMINI.md` (`<= 1200`), profiles (`<= 800`), thin pointers, and rules. |
| Validate the repository before committing | `python scripts/check_repository.py` | Structural governance gate. |
| Enforce the 13-rule `WHY(<kind>):` code-comment policy | `node scripts/comment_rules.ts --staged` | Checks staged web and app files and enforces `WHY-Removed:` commit trailers in CI (`--why-only`). |
| Refresh this index | `python scripts/wiki_sync.py index` | Regenerates every *generated* table below. |
| Publish the wiki to the GitHub project wiki | `python scripts/wiki_sync.py publish-github --push` | Renders `wiki/` (`Home.md`, `_Sidebar.md`, repo links); omit `--push` for a dry run. |
| Publish the wiki to the GitLab project wiki | `python scripts/wiki_sync.py publish-gitlab --push` | Renders `wiki/` (`home.md`, `_sidebar.md`, repo links); omit `--push` for a dry run. |

## How Calls Work

| Call style | Syntax | What happens |
|---|---|---|
| **Slash command** | `/<command> [args]` in Gemini CLI | Loads the prompt in `.gemini/commands/<command>.toml`, which names the acting agent and the skills it loads. |
| **Agent call** | `@<role_id>`, `invoke_subagent`, or `delegate_task` | Loads `.gemini/agents/<role_id>.md` (`model: inherit`, `capability_tier`, `thinking_level`, tools, `write_globs`) plus its primary skill. |
| **Skill load** | Declared in an agent's YAML `skills:` list | Progressive disclosure: the agent reads `.agents/skills/<skill>/SKILL.md` only when the task needs it. Skills are never invoked standalone; call an agent or slash command that loads them. |
| **Deterministic CLI** | `python scripts/<script>.py <subcommand> [flags]` | Zero-dependency Python 3.12+ tools that produce raw evidence for handoffs. Run any with `--help` for flags. |
| **Adaptive routing** | Default `gemini_first_adaptive` policy | Routine work prefers available Google/Gemini models; head agents and orchestrators autonomously invoke Claude/OpenAI/xAI at delegation boundaries without magic phrases (say `"gemini only"` to restrict a run strictly to Gemini). |

## Slash Commands *(generated)*

<!-- BEGIN GENERATED:slash-commands -->
| Command | Acts as | Loads | Purpose |
|---|---|---|---|
| [`/orchestrate`](../.gemini/commands/orchestrate.toml) | `@production_orchestrator` | `deep-research`, `production-orchestrator` | Invoke production_orchestrator as the first-call studio orchestrator to triage a prompt, route tasks across all studio agents, check write-glob locks, calibrate delegation prompts via deep-research, and manage independent review. |
| [`/skill-scout`](../.gemini/commands/skill-scout.toml) | `@studio_curator` | `skill-scout` | Find, audit, and quarantine-inspect an external agent skill from skills.sh when no existing studio skill covers a task. |
| [`/studio-updates`](../.gemini/commands/studio-updates.toml) | `@studio_curator` | `studio-curator` | Invoke studio_curator to check all studio agents, skills, model catalogs, MCP bridges, CI pins, and linked repositories for updates. |
<!-- END GENERATED:slash-commands -->

## Agent Calls *(generated)*

<!-- BEGIN GENERATED:agent-calls -->
| Call | Default model | Mode | Primary skill | Also loads | Purpose |
|---|---|---|---|---|---|
| [`@account_engineer`](../.gemini/agents/account_engineer.md) | `inherit` | writer | `account-engineer` | `deep-research`, `app-data-architecture`, `supabase-postgres-best-practices`, `nodejs-backend-patterns` | Identity, auth, billing, and entitlement engineer: sign-in (passkeys, OAuth 2.1/OIDC), sessions, roles, subscriptions, receipts, webhooks, and account deletion/export. |
| [`@app_designer`](../.gemini/agents/app_designer.md) | `inherit` | writer | `app-designer` | `deep-research`, `skill-creator`, `skill-scout`, `planner`, `unslop-anything`, `mobile-ios-design`, `impeccable`, `make-interfaces-feel-better` | Head app designer and gate authority for iOS, Android, desktop, and PWA apps: product vision, navigation and flow architecture, platform conventions, Design Razor, Cut Order, and M0-M6 milestone verdicts. |
| [`@backend_engineer`](../.gemini/agents/backend_engineer.md) | `inherit` | writer | `backend-engineer` | `app-data-architecture`, `nodejs-backend-patterns`, `supabase-postgres-best-practices`, `mcp-builder`, `monid`, `deep-research` | Backend engineer for APIs, data models, background jobs, caching, realtime, and integrations (Node.js/TypeScript, Python, Go, Postgres, Redis, queues, webhooks). |
| [`@brand_designer`](../.gemini/agents/brand_designer.md) | `inherit` | writer | `brand-designer` | `design-taste-frontend`, `impeccable`, `deep-research` | Brand and visual designer: identity, logo usage, color and type systems, imagery and illustration direction, icons, app icons, and social/OG images. |
| [`@ci_expert`](../.gemini/agents/ci_expert.md) | `inherit` | writer | `ci-expert` | `deep-research` | CI/CD expert for GitHub Actions and GitLab CI: pipelines, caching, preview deployments, test sharding, OIDC credentials, and pinned actions. |
| [`@commerce_engineer`](../.gemini/agents/commerce_engineer.md) | `inherit` | writer | `commerce-engineer` | `deep-research`, `stripe-best-practices`, `pci-compliance`, `app-data-architecture`, `supabase-postgres-best-practices` | Commerce and payments engineer for shopfronts and checkouts: catalog, cart, checkout, Stripe/Adyen/PayPal payments, tax, shipping, orders, inventory, refunds and disputes, marketplace payouts, headless Shopify/Medusa/Saleor, and PCI DSS… |
| [`@content_designer`](../.gemini/agents/content_designer.md) | `inherit` | writer | `content-designer` | `deep-research`, `design-taste-frontend`, `seo` | Content and UX writing designer: voice and tone, microcopy, onboarding, empty/error states, notifications, help content, and CMS content models. |
| [`@frontend_engineer`](../.gemini/agents/frontend_engineer.md) | `inherit` | writer | `frontend-engineer` | `deep-research`, `web-app-stack`, `app-data-architecture`, `web-perf`, `core-web-vitals`, `webapp-testing`, `gemini-frontend-design` | Frontend engineer for production web apps and sites: React/Next.js/Vite/Astro/SvelteKit, TypeScript, routing, data fetching, state, forms, rendering strategy, and performance budgets. |
| [`@growth_strategist`](../.gemini/agents/growth_strategist.md) | `inherit` | writer | `growth-strategist` | `seo`, `web-quality-audit`, `monid`, `deep-research` | Growth and launch strategist: positioning, SEO and content strategy, App Store Optimization, launch plans, landing-page conversion, and lifecycle messaging. |
| [`@localization_lead`](../.gemini/agents/localization_lead.md) | `inherit` | writer | `localization-lead` | `deep-research` | Localization and internationalization lead: ICU MessageFormat catalogs, pseudo-localization, RTL, locale formatting, and translation workflow. |
| [`@monetization_designer`](../.gemini/agents/monetization_designer.md) | `inherit` | writer | `monetization-designer` | `deep-research` | Pricing and monetization designer: plans and packaging, pricing pages, trials, paywalls, checkout flows, and transparent, consumer-law-compliant offers. |
| [`@motion_designer`](../.gemini/agents/motion_designer.md) | `inherit` | writer | `motion-designer` | `deep-research`, `emil-design-eng`, `make-interfaces-feel-better`, `design-taste-frontend` | Motion and interaction designer: transitions, micro-interactions, gestures, loading choreography, and reduced-motion alternatives for web and native apps. |
| [`@native_app_engineer`](../.gemini/agents/native_app_engineer.md) | `inherit` | writer | `native-app-engineer` | `react-native-architecture`, `mobile-ios-design`, `unslop-anything`, `app-data-architecture`, `deep-research` | Native and cross-platform app engineer for iOS, Android, and desktop: Swift/SwiftUI, Kotlin/Jetpack Compose, React Native/Expo, Flutter, Tauri/Electron, offline sync, push, and store builds. |
| [`@policy_analyst`](../.gemini/agents/policy_analyst.md) | `inherit` | read-only | `policy-analyst` | `deep-research`, `accessibility` | Privacy, legal, and platform-policy analyst: GDPR/CCPA, cookie consent, accessibility law (ADA, EAA), App Store and Google Play review rules, and open-source license compliance. |
| [`@product_analyst`](../.gemini/agents/product_analyst.md) | `inherit` | writer | `product-analyst` | `app-data-architecture`, `monid`, `deep-research` | Product analytics and experimentation analyst: tracking plans, privacy-safe event instrumentation, funnels, retention cohorts, A/B tests, and guardrail metrics. |
| [`@production_orchestrator`](../.gemini/agents/production_orchestrator.md) | `inherit` | writer | `production-orchestrator` | `deep-research`, `skill-scout`, `planner`, `gc-sweeper` | Default first-call operational orchestrator that triages web/app requests, routes them to the web_designer or app_designer head, schedules conflict-free specialist waves, and verifies Default-FAIL handoffs. |
| [`@qa_lead`](../.gemini/agents/qa_lead.md) | `inherit` | read-only | `qa-lead` | `deep-research`, `web-quality-audit`, `webapp-testing`, `accessibility` | QA lead and independent reviewer: test strategy, risk-based coverage, release readiness, bug triage, and evidence-based sign-off for web and app milestones. |
| [`@release_engineer`](../.gemini/agents/release_engineer.md) | `inherit` | writer | `release-engineer` | `web-perf`, `deep-research` | Release engineer: environments, preview deploys, web hosting/CDN, mobile store builds and signing, feature flags, staged rollouts, monitoring, and rollbacks. |
| [`@security_engineer`](../.gemini/agents/security_engineer.md) | `inherit` | read-only | `security-engineer` | `deep-research`, `pci-compliance` | Application security engineer: STRIDE threat models, OWASP ASVS/Top 10 and MASVS reviews, auth/session hardening, secrets, dependency and supply-chain risk. |
| [`@studio_curator`](../.gemini/agents/studio_curator.md) | `inherit` | writer | `studio-curator` | `skill-creator`, `skill-scout`, `deep-research`, `mcp-builder`, `monid`, `planner`, `gc-sweeper` | Studio maintenance agent that keeps agents, skills, model routing, MCP bridges, CI pins, and linked web/app tooling repos current and supply-chain safe. |
| [`@test_automation_engineer`](../.gemini/agents/test_automation_engineer.md) | `inherit` | writer | `test-automation-engineer` | `deep-research`, `webapp-testing`, `accessibility`, `web-perf` | Test automation engineer: Playwright/Cypress E2E, Maestro/Detox/XCUITest mobile flows, visual regression, accessibility scans, and flaky-test triage. |
| [`@ui_designer`](../.gemini/agents/ui_designer.md) | `inherit` | writer | `ui-designer` | `gemini-frontend-design`, `design-taste-frontend`, `unslop-anything`, `impeccable`, `emil-design-eng`, `web-design-guidelines`, `make-interfaces-feel-better`, `accessibility`, `deep-research`, `webapp-testing` | UI and design-system designer: W3C design tokens, component library, typography and color scales, responsive layouts, states, and accessible interaction patterns for web and apps. |
| [`@usability_tester_accessibility`](../.gemini/agents/usability_tester_accessibility.md) | `inherit` | read-only | `usability-tester-accessibility` | `accessibility`, `webapp-testing`, `deep-research` | Accessibility usability tester persona: completes tasks keyboard-only, with screen readers, 200% zoom, reduced motion, high contrast, and color-vision filters. |
| [`@usability_tester_chaos_breaker`](../.gemini/agents/usability_tester_chaos_breaker.md) | `inherit` | read-only | `usability-tester-chaos-breaker` | `webapp-testing` | Adversarial usability tester persona: hunts broken states, race conditions, bad input, back-button and refresh traps, offline drops, and permission edge cases. |
| [`@usability_tester_newcomer`](../.gemini/agents/usability_tester_newcomer.md) | `inherit` | read-only | `usability-tester-newcomer` | `webapp-testing` | Blind first-run usability tester persona: completes onboarding and core tasks with no prior knowledge, reporting confusion, jargon, and drop-off points. |
| [`@ux_researcher`](../.gemini/agents/ux_researcher.md) | `inherit` | read-only | `ux-researcher` | `accessibility`, `deep-research`, `monid`, `webapp-testing` | UX researcher for discovery interviews, usability studies, journey mapping, information architecture testing, and accessibility-informed design decisions. |
| [`@web_designer`](../.gemini/agents/web_designer.md) | `inherit` | writer | `web-designer` | `deep-research`, `skill-creator`, `skill-scout`, `planner`, `design-taste-frontend`, `impeccable`, `web-quality-audit`, `seo` | Head web designer and gate authority for websites and browser-first web apps: product vision, information architecture, design direction, Design Razor, Cut Order, and M0-M6 milestone verdicts. |
<!-- END GENERATED:agent-calls -->

## Skill Calls *(generated)*

*Call via* is the fastest way to bring the skill into context: the owning `@agent` for role playbooks, a slash command when one loads it, or the first agent that declares it in `skills:`. *Loaded by* lists every agent that can load it.

<!-- BEGIN GENERATED:skill-calls -->
#### Role Discipline Playbooks (27)

| Skill | Call via | Loaded by | Purpose |
|---|---|---|---|
| [`account-engineer`](../.agents/skills/account-engineer/SKILL.md) | `@account_engineer` | `account_engineer` | Owns identity, authentication, authorization, billing, subscriptions, and entitlements: passkeys, OAuth 2.1/OIDC, sessions, roles, Stripe/RevenueCat/StoreKit/Play Billing, webhooks, and account export/deletion. |
| [`app-designer`](../.agents/skills/app-designer/SKILL.md) | `@app_designer` | `app_designer` | Head app designer for iOS, Android, desktop, and PWA apps: product vision, activation and retention loops, navigation architecture, platform conventions (Apple HIG, Material 3, desktop), offline and notification strategy, Design Razor and… |
| [`backend-engineer`](../.agents/skills/backend-engineer/SKILL.md) | `@backend_engineer` | `backend_engineer` | Builds APIs and services for web and mobile apps: contract-first REST/GraphQL/RPC, Postgres data models and migrations, caching, queues and background jobs, webhooks, realtime, observability, and scalability. |
| [`brand-designer`](../.agents/skills/brand-designer/SKILL.md) | `@brand_designer` | `brand_designer` | Owns brand identity and visual direction for web and apps: logo usage, color and type systems, imagery and illustration style, iconography, app icons, favicons, and social/OG images, with licensed assets only. |
| [`ci-expert`](../.agents/skills/ci-expert/SKILL.md) | `@ci_expert` | `ci_expert` | Owns CI/CD pipelines on GitHub Actions and GitLab CI for web and apps: lint/type/test/build stages, caching, sharding, preview deployments, mobile build jobs, OIDC credentials, pinned actions, and governance checks. |
| [`commerce-engineer`](../.agents/skills/commerce-engineer/SKILL.md) | `@commerce_engineer` | `commerce_engineer` | Owns shopfronts and payments for selling goods and services: catalog and variants, cart, checkout, Stripe/Adyen/PayPal payments, wallets, tax, shipping, order lifecycle, inventory reservations, refunds and disputes, marketplace payouts… |
| [`content-designer`](../.agents/skills/content-designer/SKILL.md) | `@content_designer` | `content_designer` | Owns UX writing and content design for web and apps: voice and tone, microcopy, onboarding, empty and error states, notifications, help content, SEO-aware page copy, and structured content models ready for localization. |
| [`frontend-engineer`](../.agents/skills/frontend-engineer/SKILL.md) | `@frontend_engineer` | `frontend_engineer` | Builds production web frontends: React/Next.js, Vite, Astro, SvelteKit, Vue; TypeScript; routing and rendering strategy (SSR/SSG/ISR/CSR); data fetching and caching; forms; state; and Core Web Vitals budgets. |
| [`growth-strategist`](../.agents/skills/growth-strategist/SKILL.md) | `@growth_strategist` | `growth_strategist` | Owns positioning, acquisition, and launch for web and apps: SEO and content strategy, App Store Optimization, landing-page conversion, launch plans, referral and lifecycle messaging, and channel experiments. |
| [`localization-lead`](../.agents/skills/localization-lead/SKILL.md) | `@localization_lead` | `localization_lead` | Owns internationalization and localization for web and apps: externalized ICU MessageFormat strings, locale formatting, pseudo-localization, RTL layouts, CJK line breaking, font coverage, and translation workflow. |
| [`monetization-designer`](../.agents/skills/monetization-designer/SKILL.md) | `@monetization_designer` | `monetization_designer` | Designs pricing and monetization for web and apps: plans and packaging, value metrics, pricing pages, free trials, paywalls, checkout and upgrade flows, cancellation paths, and transparent, consumer-law-compliant offers. |
| [`motion-designer`](../.agents/skills/motion-designer/SKILL.md) | `@motion_designer` | `motion_designer` | Designs interaction motion for web and apps: transitions, micro-interactions, gestures, loading choreography, motion tokens, and reduced-motion alternatives, built on compositor-friendly properties. |
| [`native-app-engineer`](../.agents/skills/native-app-engineer/SKILL.md) | `@native_app_engineer` | `native_app_engineer` | Builds iOS, Android, and desktop apps: Swift/SwiftUI, Kotlin/Jetpack Compose, React Native/Expo, Flutter, Tauri/Electron; |
| [`policy-analyst`](../.agents/skills/policy-analyst/SKILL.md) | `@policy_analyst` | `policy_analyst` | Privacy, legal, and platform-policy analysis for web and apps: GDPR/UK GDPR/CCPA, cookie consent and ePrivacy, COPPA, accessibility law (ADA, EAA), App Store and Google Play rules, store privacy labels, and open-source license compliance. |
| [`product-analyst`](../.agents/skills/product-analyst/SKILL.md) | `@product_analyst` | `product_analyst` | Owns product analytics and experimentation: tracking plans, consent-gated privacy-safe instrumentation, funnels, activation and retention cohorts, A/B test design and analysis, and guardrail metrics for web and apps. |
| [`production-orchestrator`](../.agents/skills/production-orchestrator/SKILL.md) | `@production_orchestrator` · `/orchestrate` | `production_orchestrator` | Default first-call operational orchestrator for the web & app studio: prompt triage, head routing (web_designer vs app_designer), 4-pod wave scheduling, write-glob lock serialization, delegation briefs, and Default-FAIL handoff… |
| [`qa-lead`](../.agents/skills/qa-lead/SKILL.md) | `@qa_lead` | `qa_lead` | Independent QA authority for web and apps: risk-based test strategy, release checklists, defect triage, usability panel coordination, and evidence-based milestone sign-off. |
| [`release-engineer`](../.agents/skills/release-engineer/SKILL.md) | `@release_engineer` | `release_engineer` | Owns environments, deployments, and releases for web and apps: preview deploys, hosting and CDN, infrastructure as code, mobile signing and store submission, feature flags, staged rollouts, monitoring, and rollback. |
| [`security-engineer`](../.agents/skills/security-engineer/SKILL.md) | `@security_engineer` | `security_engineer` | Application security for web and apps: STRIDE threat modeling, OWASP ASVS/Top 10 and MASVS reviews, auth and session hardening, CSP and headers, secrets management, dependency and supply-chain risk, and incident readiness. |
| [`studio-curator`](../.agents/skills/studio-curator/SKILL.md) | `@studio_curator` · `/studio-updates` | `studio_curator` | Keeps the web & app studio's agents, skills, model routing, MCP bridges, CI pins, and linked tooling repos current, license-clean, and supply-chain safe, outside `product/`. |
| [`test-automation-engineer`](../.agents/skills/test-automation-engineer/SKILL.md) | `@test_automation_engineer` | `test_automation_engineer` | Builds automated quality gates for web and apps: Playwright/Cypress E2E, Maestro/Detox/XCUITest/Espresso mobile flows, visual regression, axe-core accessibility checks, performance smoke tests, and flaky-test management. |
| [`ui-designer`](../.agents/skills/ui-designer/SKILL.md) | `@ui_designer` | `ui_designer` | Designs and builds the UI system for web and apps: W3C design tokens, component library, typography and color scales, layout grids, every component state, responsive and platform variants, and accessible interaction patterns. |
| [`usability-tester-accessibility`](../.agents/skills/usability-tester-accessibility/SKILL.md) | `@usability_tester_accessibility` | `usability_tester_accessibility` | Accessibility usability tester persona for websites and apps: completes tasks keyboard-only, with screen readers (VoiceOver, NVDA, TalkBack), 200-400% zoom, reduced motion, high contrast, and color-vision filters. |
| [`usability-tester-chaos-breaker`](../.agents/skills/usability-tester-chaos-breaker/SKILL.md) | `@usability_tester_chaos_breaker` | `usability_tester_chaos_breaker` | Adversarial usability tester persona for websites and apps: hunts broken states, race conditions, hostile input, navigation traps, offline and permission edge cases, and data-loss bugs. |
| [`usability-tester-newcomer`](../.agents/skills/usability-tester-newcomer/SKILL.md) | `@usability_tester_newcomer` | `usability_tester_newcomer` | Blind first-run usability tester persona for websites and apps: attempts onboarding and core tasks with no prior knowledge and reports confusion, jargon, missing feedback, and drop-off points. |
| [`ux-researcher`](../.agents/skills/ux-researcher/SKILL.md) | `@ux_researcher` | `ux_researcher` | Plans and runs UX research for web and apps: discovery interviews, usability testing, card sorting and tree testing, journey mapping, surveys, and accessibility-informed recommendations. |
| [`web-designer`](../.agents/skills/web-designer/SKILL.md) | `@web_designer` | `web_designer` | Head web designer for websites and browser-first web apps: product vision, audience and jobs-to-be-done, information architecture, design direction, Design Razor and Cut Order, web performance/accessibility/SEO budgets, and evidence-based… |

#### Core Shared Studio Workflows (7)

| Skill | Call via | Loaded by | Purpose |
|---|---|---|---|
| [`app-data-architecture`](../.agents/skills/app-data-architecture/SKILL.md) | `@account_engineer` | `account_engineer`, `backend_engineer`, `commerce_engineer`, `frontend_engineer`, `native_app_engineer`, `product_analyst` | Shared data architecture workflow for web and mobile apps covering schema contracts, Postgres modeling and migrations, API data shapes, client caching and offline sync, local persistence, entitlement ledgers, analytics event schemas, and… |
| [`deep-research`](../.agents/skills/deep-research/SKILL.md) | `/orchestrate` · `@account_engineer` | `account_engineer`, `app_designer`, `backend_engineer`, `brand_designer`, `ci_expert`, `commerce_engineer` (+19) | Conduct deep, multi-agent research on complex topics by spawning parallel subagents that independently search, analyze, and synthesize information. Use for broad surveys, multi-angle investigations, or exhaustive comparisons. |
| [`gc-sweeper`](../.agents/skills/gc-sweeper/SKILL.md) | `@production_orchestrator` | `production_orchestrator`, `studio_curator` | Bounded, non-destructive post-milestone garbage collection, anti-slop cleanup, deduplication, baseline ratcheting, and doc-gardening pass on a dedicated gc branch. |
| [`gemini-frontend-design`](../.agents/skills/gemini-frontend-design/SKILL.md) | `@frontend_engineer` | `frontend_engineer`, `ui_designer` | Design and build polished websites and web apps tailored to the brief. Use when creating or redesigning web interfaces, covering layout, color, typography, custom imagery, and motion. |
| [`planner`](../.agents/skills/planner/SKILL.md) | `@app_designer` | `app_designer`, `production_orchestrator`, `studio_curator`, `web_designer` | Create a self-contained, file-disjoint, mutation-verified plan.md after intent alignment, reviewed cold by a fresh sub-agent before a fresh lead takes over. |
| [`skill-scout`](../.agents/skills/skill-scout/SKILL.md) | `/skill-scout` · `@app_designer` | `app_designer`, `production_orchestrator`, `studio_curator`, `web_designer` | Capability-gap workflow for when a task is not covered by any existing studio skill. |
| [`web-app-stack`](../.agents/skills/web-app-stack/SKILL.md) | `@frontend_engineer` | `frontend_engineer` | Shared workflow for choosing and scaffolding the right web or app stack (static site, content site, SaaS web app, PWA, Expo/React Native, Flutter, native, Tauri/Electron) with TypeScript, linting, testing, CI, and quality budgets wired in… |

#### Vendored Third-Party Skills (21)

| Skill | Call via | Loaded by | Purpose |
|---|---|---|---|
| [`accessibility`](../.agents/skills/accessibility/SKILL.md) | `@policy_analyst` | `policy_analyst`, `qa_lead`, `test_automation_engineer`, `ui_designer`, `usability_tester_accessibility`, `ux_researcher` | Audit and improve web accessibility following WCAG 2.2 guidelines. Use when asked to "improve accessibility", "a11y audit", "WCAG compliance", "screen reader support", "keyboard navigation", or "make accessible". |
| [`core-web-vitals`](../.agents/skills/core-web-vitals/SKILL.md) | `@frontend_engineer` | `frontend_engineer` | Optimize Core Web Vitals (LCP, INP, CLS) for better page experience using field and lab evidence. Use when asked to "improve Core Web Vitals", "fix LCP", "reduce CLS", "optimize INP", "page experience optimization", or "fix layout shifts". |
| [`design-taste-frontend`](../.agents/skills/design-taste-frontend/SKILL.md) | `@brand_designer` | `brand_designer`, `content_designer`, `motion_designer`, `ui_designer`, `web_designer` | Anti-slop art direction, palette/type dealing, copy-slop linting, and real-browser visual consistency verification for websites, web apps, and app marketing surfaces (vendored & security-hardened from Leonxlnx/taste-skill v2.5.1). |
| [`emil-design-eng`](../.agents/skills/emil-design-eng/SKILL.md) | `@motion_designer` | `motion_designer`, `ui_designer` | Emil Kowalski's design-engineering craft for tactile UI polish, interruptible motion physics, animation auditing, worst-case UI stress testing (break-ui), and taste distillation into DESIGN.md rules. |
| [`impeccable`](../.agents/skills/impeccable/SKILL.md) | `@app_designer` | `app_designer`, `brand_designer`, `ui_designer`, `web_designer` | Out-of-distribution UI design vocabulary and critique playbooks (critique, audit, polish, bolder, quieter, distill, harden, onboard, animate, colorize, typeset, layout, delight, overdrive, clarify, adapt, optimize) in pure markdown without… |
| [`make-interfaces-feel-better`](../.agents/skills/make-interfaces-feel-better/SKILL.md) | `@app_designer` | `app_designer`, `motion_designer`, `ui_designer` | Practical micro-craft checklist for making interfaces feel tactile and cohesive — concentric border radii, optical alignment, layered transparent shadows vs structural borders, interruptible transitions, contextual icon animations, and… |
| [`mcp-builder`](../.agents/skills/mcp-builder/SKILL.md) | `@backend_engineer` | `backend_engineer`, `studio_curator` | Guide for creating high-quality MCP (Model Context Protocol) servers that enable LLMs to interact with external services through well-designed tools. |
| [`mobile-ios-design`](../.agents/skills/mobile-ios-design/SKILL.md) | `@app_designer` | `app_designer`, `native_app_engineer` | Master iOS Human Interface Guidelines and SwiftUI patterns for building native iOS apps. Use when designing iOS interfaces, implementing SwiftUI views, or ensuring apps follow Apple's design principles. |
| [`monid`](../.agents/skills/monid/SKILL.md) | `@backend_engineer` | `backend_engineer`, `growth_strategist`, `product_analyst`, `studio_curator`, `ux_researcher` | Work with the pinned Monid open-source connector layer (`tools/web-ecosystem/monid`: declarative TypeScript `defineProvider`/`defineEndpoint` schemas, compiler, and fixture-replayed sealed-unit engine across 38+ external providers) and… |
| [`nodejs-backend-patterns`](../.agents/skills/nodejs-backend-patterns/SKILL.md) | `@account_engineer` | `account_engineer`, `backend_engineer` | Build production-ready Node.js backend services with Express/Fastify, implementing middleware patterns, error handling, authentication, database integration, and API design best practices. |
| [`pci-compliance`](../.agents/skills/pci-compliance/SKILL.md) | `@commerce_engineer` | `commerce_engineer`, `security_engineer` | Implement PCI DSS compliance requirements for secure handling of payment card data and payment systems. Use when securing payment processing, achieving PCI compliance, or implementing payment card security measures. |
| [`react-native-architecture`](../.agents/skills/react-native-architecture/SKILL.md) | `@native_app_engineer` | `native_app_engineer` | Build production React Native apps with Expo, navigation, native modules, offline sync, and cross-platform patterns. Use when developing mobile apps, implementing native integrations, or architecting React Native projects. |
| [`seo`](../.agents/skills/seo/SKILL.md) | `@content_designer` | `content_designer`, `growth_strategist`, `web_designer` | Optimize for search engine visibility and ranking. Use when asked to "improve SEO", "optimize for search", "fix meta tags", "add structured data", "sitemap optimization", or "search engine optimization". |
| [`skill-creator`](../.agents/skills/skill-creator/SKILL.md) | `@app_designer` | `app_designer`, `studio_curator`, `web_designer` | Create new skills, modify and improve existing skills, and measure skill performance. |
| [`stripe-best-practices`](../.agents/skills/stripe-best-practices/SKILL.md) | `@commerce_engineer` | `commerce_engineer` | Guides Stripe integration decisions across development and test environment planning (separate sandboxes vs the shared test mode sandbox), API selection (Checkout Sessions vs PaymentIntents), Connect platform setup (Accounts v2, controller… |
| [`supabase-postgres-best-practices`](../.agents/skills/supabase-postgres-best-practices/SKILL.md) | `@account_engineer` | `account_engineer`, `backend_engineer`, `commerce_engineer` | Postgres best practices maintained by Supabase, for Postgres running anywhere. Load this skill BEFORE writing or changing anything that lives in a Postgres database: creating or altering tables and columns (including choosing column… |
| [`unslop-anything`](../.agents/skills/unslop-anything/SKILL.md) | `@app_designer` | `app_designer`, `native_app_engineer`, `ui_designer` | Find and fix AI-generated, vibe-coded, or template-looking UI and UX across mobile apps (SwiftUI, UIKit, Jetpack Compose, Android XML, React Native, Expo, Flutter, Ionic, Capacitor, NativeScript) and web apps/sites (React, Next.js, Vue… |
| [`web-design-guidelines`](../.agents/skills/web-design-guidelines/SKILL.md) | `@ui_designer` | `ui_designer` | Review UI code for Vercel Web Interface Guidelines compliance covering accessibility, focus states, forms, animation, typography, content handling, touch, safe areas, dark mode, i18n, and anti-patterns. |
| [`web-perf`](../.agents/skills/web-perf/SKILL.md) | `@frontend_engineer` | `frontend_engineer`, `release_engineer`, `test_automation_engineer` | Audit, diagnose, or optimize website loading and interaction performance, Core Web Vitals, and Lighthouse performance scores. |
| [`web-quality-audit`](../.agents/skills/web-quality-audit/SKILL.md) | `@growth_strategist` | `growth_strategist`, `qa_lead`, `web_designer` | Run an evidence-led web quality audit covering performance, accessibility, SEO, best practices, and agentic browsing. |
| [`webapp-testing`](../.agents/skills/webapp-testing/SKILL.md) | `@frontend_engineer` | `frontend_engineer`, `qa_lead`, `test_automation_engineer`, `ui_designer`, `usability_tester_accessibility`, `usability_tester_chaos_breaker` (+2) | Toolkit for interacting with and testing local web applications using Playwright. Supports verifying frontend functionality, debugging UI behavior, capturing browser screenshots, and viewing browser logs. |
<!-- END GENERATED:skill-calls -->

## Script CLI Commands *(generated)*

Flags for each subcommand are listed in [Scripts & Functions](SCRIPTS_AND_FUNCTIONS.md).

<!-- BEGIN GENERATED:cli-commands -->
| Command | Purpose |
|---|---|
| `python scripts/check_repository.py` | Validate repository structure, agent/skill/roster parity, wiki indexes, CLI references, and studio governance invariants. |
| `python scripts/ci_local.py` |  |
| `python scripts/claude_adapter.py sync` | Write .claude/agents, .claude/commands, and .mcp.json from .gemini sources. |
| `python scripts/claude_adapter.py check` | Exit 1 when the generated Claude Code adapter is out of date. |
| `python scripts/grading_rubric.py evaluate` | Evaluate and clamp a JSON grading report. |
| `python scripts/grading_rubric.py anchors` | Print market-calibrated domain anchors and hard caps. |
| `python scripts/grading_rubric.py scaffold` | Generate a strict grading report JSON template. |
| `python scripts/grading_rubric.py audit-qa-json` | Audit a Blender qa_check.py JSON output for hard caps. |
| `python scripts/l10n_pipeline.py audit-l10n` | Audit localized JSON catalogs against base en-US catalog. |
| `python scripts/l10n_pipeline.py audit-font-rfn` | Parse SFNT 'name' table (IDs 1,3,4,6,16,21) to ensure OFL-1.1-RFN removal. |
| `python scripts/l10n_pipeline.py audit-kinsoku` | Audit standalone text or subtitle JSON for UAX #14 CJK Kinsoku Shori & <= 10 CPS. |
| `python scripts/l10n_pipeline.py pseudo-l10n` | Generate en-XA (+40%) or ar-XB (RTL BiDi) pseudo-locale JSON. |
| `python scripts/model_efficiency.py audit` | Validate model_catalog.json policy, advisory freshness, and agent profiles |
| `python scripts/model_efficiency.py resolve` | Resolve the effective model for a role under adaptive Gemini-first routing |
| `python scripts/model_efficiency.py sync-gemini` | Check live Google/Gemini API model availability against the advisory catalog |
| `python scripts/model_efficiency.py sync-agents` | Check or apply adaptive capability-tier routing (or --pin-models) onto .gemini/agents profiles |
| `python scripts/model_efficiency.py token-report` | Report estimated token budgets for GEMINI.md, agent profiles, skills, and wiki |
| `python scripts/skill_scout.py discover` | Check local skill coverage for a task, then search skills.sh for candidates |
| `python scripts/skill_scout.py audit` | Fetch skills.sh security audits (Gen, Socket, Snyk, Runlayer, ZeroLeaks) for one skill |
| `python scripts/skill_scout.py inspect` | Shallow-fetch a skill into an out-of-repo quarantine and run license, static-safety, audit, and cooldown gates |
| `python scripts/skill_scout.py vendor` | Re-inspect a pinned commit and copy a passing skill into .agents/skills/ with NOTICE.md (dry run unless --apply) |
| `python scripts/studio_curator.py check` | Run full or scoped update & freshness audit across studio ecosystem |
| `python scripts/studio_curator.py check-agents` | Audit agent profiles, ROSTER.md, model_catalog.json, token budgets, and live Gemini models |
| `python scripts/studio_curator.py check-skills` | Audit all skills and vendored upstream provenance/updates |
| `python scripts/studio_curator.py check-repos` | Audit all linked repos in tools/*/manifest.json and .gitmodules |
| `python scripts/studio_curator.py briefing` | Generate a ready-to-invoke @studio_curator dispatch packet with raw audit evidence |
| `python scripts/studio_orchestrator.py route` | Route a user prompt to owning studio specialists, effort tier, waves, and tripwires. |
| `python scripts/studio_orchestrator.py check-wave` | Check write_globs overlaps and compute conflict-free execution waves. |
| `python scripts/studio_orchestrator.py build-brief` | Generate a 7-part empirical delegation brief for a target studio role. |
| `python scripts/studio_orchestrator.py validate-handoff` | Validate a Default-FAIL typed JSON handoff payload and cross-family grading_report. |
| `python scripts/studio_orchestrator.py audit-roster` | Audit all studio roles for pod coverage, model resolution, reviewer pairing, and shared write_globs. |
| `python scripts/studio_orchestrator.py capability-map` | Dynamically inspect live agents, skills, MCP servers, CLI scripts, specialist affinity, and global toolkits. |
| `python scripts/studio_orchestrator.py audit-pipelines` | Audit skill mappings, MCP references, overlap clusters, reviewer pairings, and head-agent deep-research wiring. |
| `python scripts/studio_orchestrator.py route-pipeline` | Emit the canonical non-redundant stage sequence for a web/app production pipeline. |
| `python scripts/studio_orchestrator.py route-skill` | Resolve requested or matched skill slugs to owning specialist roles and multi-provider dispatch channels. |
| `python scripts/web_quality_pipeline.py audit-html` | Static WCAG 2.2 / SEO audit of built HTML files or directories. |
| `python scripts/web_quality_pipeline.py audit-contrast` | WCAG 2.x contrast ratios for hex/rgb/oklch token pairs. |
| `python scripts/web_quality_pipeline.py audit-budget` | Gzip-weighted JS/CSS/image budget audit of a build output directory. |
| `python scripts/web_quality_pipeline.py audit-manifest` | Validate a PWA web app manifest. |
| `python scripts/web_quality_pipeline.py audit-usability` | Validate a usability tester session or panel report. |
| `python scripts/web_quality_pipeline.py audit-gate` | Validate a Default-FAIL milestone gate payload and mandatory grading_report. |
| `python scripts/wiki_sync.py index` | Regenerate the generated blocks of wiki/COMMANDS_AND_SKILL_CALLS.md and wiki/AGENT_CATALOG.md (or --check for drift) |
| `python scripts/wiki_sync.py build-gitlab` | Render wiki/ into GitLab wiki pages (home.md, _sidebar.md, rewritten links) in an output directory |
| `python scripts/wiki_sync.py build-github` | Render wiki/ into GitHub wiki pages (Home.md, _Sidebar.md, rewritten links) in an output directory |
| `python scripts/wiki_sync.py publish-gitlab` | Clone the GitLab project wiki, sync rendered pages, and push only with --push |
| `python scripts/wiki_sync.py publish-github` | Clone the GitHub project wiki, sync rendered pages, and push only with --push |
<!-- END GENERATED:cli-commands -->

## Node Tooling

| Command | Purpose |
|---|---|
| `node scripts/comment_rules.ts <paths...>` | Lint files against the studio no-comments rule (`WHY:` comments allowed). |
| `node scripts/comment_rules.ts --strict <paths...>` | CI mode: also rejects `WHY:` comments. |
| `node scripts/comment_rules.ts --staged` | Lint only staged files before committing. |
| `node scripts/comment_rules.ts --diff origin/main --json` | Lint files changed against a base ref, machine-readable. |
| `node --test scripts/test_comment_rules.mjs scripts/test_design_taste_frontend.mjs scripts/test_unslop_anything.mjs` | Run the Node 24 test suites. |

## CI Entry Points *(generated)*

GitLab pipelines can be started from **Build → Pipelines → Run pipeline** with `PIPELINE_MODE=all` (default) or `model-efficiency`. GitHub workflows with `workflow_dispatch` run from the **Actions** tab.

<!-- BEGIN GENERATED:ci-entry-points -->
| System | Entry point | Trigger | File |
|---|---|---|---|
| GitHub Actions | `Model Efficiency & Gemini Availability Check` | schedule, workflow_dispatch | [`.github/workflows/model-efficiency-check.yml`](../.github/workflows/model-efficiency-check.yml) |
| GitHub Actions | `Studio Governance & Pipelines CI` | push, pull_request, workflow_dispatch | [`.github/workflows/studio-ci.yml`](../.github/workflows/studio-ci.yml) |
| GitHub Actions | `Studio Curator Update & Freshness Check` | schedule, workflow_dispatch | [`.github/workflows/studio-curator-check.yml`](../.github/workflows/studio-curator-check.yml) |
| GitHub Actions | `Verify changes` | push, pull_request | [`.github/workflows/verify-changes.yml`](../.github/workflows/verify-changes.yml) |
<!-- END GENERATED:ci-entry-points -->

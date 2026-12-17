# Product Production Plan

Fill this in at `M0` (Discovery). The owning head designer keeps it current:
- `web_designer` for websites and web apps.
- `app_designer` for native and cross-platform apps.

Agents treat every unanswered field as `HOLD` for the decisions it gates.

## Product vision

- **Product name / working title:** Nicholas Robichaud — personal site
- **Product type:** content site with a private admin web app (`product/web`)
- **Owning head:** `web_designer`
- **One-sentence promise (job to be done):** When someone looks me up, I want one place that shows my resume, projects, writing, and links, so hiring managers in AI & data governance, change management, and L&D across North America and Asia-Pacific, including Hong Kong, see a credible, current professional profile.
- **Primary users and context:** recruiters and hiring managers in AI & data governance, change management, and L&D across North America and Asia-Pacific; collaborators (desktop, often from a resume link), peers arriving from social bios (mobile); the owner as sole admin.
- **Success metric (North Star) and guardrails:** contact/resume clicks per visit; guardrails: CWV budgets below, WCAG 2.2 AA, content edit-to-live under 1 minute.
- **Non-goals:** comments, multi-user accounts, analytics/tracking cookies, file uploads (media is linked by URL), direct music widgets, game-themed copy (music and gaming are style inputs only).
- **Autonomy & AI-Content Mode:** `hybrid_ai` (AI-built code and sample copy; owner supplies real content; no generated imagery shipped)
- **Product brief / creative seed (revised 2026-12-03):** professional, editorial positioning for AI & data governance, change management, and learning design. Copy is plain and specific, with no gaming jargon. The EDM influence is a dark-first violet–cyan glow and one waveform divider. The gaming influence is a faint strategy-map grid, HUD corner brackets on cards, and numbered mono section labels. Type is Instrument Serif for display, Geist for body, and Geist Mono for labels. The hidden Konami rave mode is kept.

## User experience

- **Top 3 user journeys** (each with an entry point, a success state, and a time-to-value target):
  1. Recruiter: resume link → `/resume` → print/PDF or email in < 30 s.
  2. Peer from a social bio: `/links` → chosen profile in one tap.
  3. Owner: `/admin` → edit a project or post → live on the public site immediately.
- **Information architecture / navigation model:** Home · Projects (`/projects/[slug]`) · Writing (`/writing/[slug]`, `/feed.xml`) · Resume · Now (`/shelf` 308 → `/now`) · Links; private `/admin` (profile + 6 collections).
- **Onboarding and empty states:** first start seeds labelled sample content; every list has a plain-language empty state; `npm run setup` sets the admin password.
- **Accessibility target:** WCAG 2.2 AA minimum; platform screen readers (VoiceOver, TalkBack, NVDA).
- **Localization:** launch locales, RTL support, currency and date formats.

## Business model & pricing

- **Model:** free · freemium · subscription · one-time purchase · usage-based · ads · B2B contract
- **Plans and entitlements:** *(owner approves all prices)*
- **Billing providers:** Stripe · App Store · Google Play · Paddle · none
- **Commerce platform:** none · Stripe Checkout/Payment Links · Shopify (Storefront API/Hydrogen) · Medusa · Saleor · custom on Stripe
- **Commerce scope:** physical goods · digital goods · services · marketplace payouts; markets and currencies; tax registrations; PCI SAQ target (A, A-EP, or D)
- **Fairness rules:** clear pricing, no dark patterns, cancellation as easy as sign-up (FTC click-to-cancel), regional tax display.

## Target platforms & technical budgets

| Surface | Stack (decided at `M1` via `web-app-stack`) | Budgets |
|---|---|---|
| Web (`product/web`) | **Decided:** Next.js 16.5 App Router + React 19 server actions, TypeScript strict, `node:sqlite` (zero native deps), marked + sanitize-html. Rejected: Astro (weaker admin/server-action story), Vite SPA (no SSR/SEO), hosted CMS/Postgres (extra accounts and cost for one admin). Measured: ~134 KB gz initial JS (module browsers). | p75 LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1; JS ≤ 170 KB gz initial route; Lighthouse a11y ≥ 95 |
| API (`product/api`) | e.g. Node (Hono/Fastify/Nest), Postgres, Redis, queue | p95 latency ≤ 300 ms; error rate ≤ 0.1 %; zero-downtime migrations |
| Mobile (`product/mobile`) | e.g. Expo / React Native, Flutter, SwiftUI + Compose | cold start ≤ 2 s on a mid-tier device; crash-free sessions ≥ 99.5 %; offline core journey |
| Desktop (`product/desktop`) | e.g. Tauri, Electron | installer ≤ 15 MB (Tauri); idle memory ≤ 150 MB; signed and notarized builds |

Support matrix: last 2 versions of evergreen browsers plus Safari iOS 17+; iOS 17+; Android 10+ (API 29); Windows 10+, macOS 13+.

## Risk register & cut order

| Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|
| Single-host SQLite data loss | Low | High | Persistent volume; back up `data/site.db` | owner |
| Admin password brute force | Medium | High | scrypt hash, global + per-client rate limit, revocable sessions | `security_engineer` |
| Seeded resume facts inaccurate (titles, bullets, skills) | Medium | High | Seed drawn from owner's LinkedIn drafts and career plan; owner verifies before launch | owner |

**Cut order** (first to go when time or budget is short): rave mode → now page → RSS → print stylesheet → project covers.

## Per-project tooling, accounts & license gates (check at `M0`)

- Domain, DNS, hosting, and CDN accounts (owner-held credentials only; agents never store secrets in the repo).
- Apple Developer Program and Google Play Console accounts for app releases.
- Analytics, error tracking, email, and payment providers with signed DPAs where personal data flows.
- Font, icon, stock, and illustration licenses recorded in `product/brand/`, with notices in `THIRD_PARTY_NOTICES.md`.
- Privacy policy, terms, cookie consent, and accessibility statement drafted by `policy_analyst` and approved by the owner.

## From discovery to operate (`M0 -> M6`)

| Gate | Name | Exit criteria (Default-FAIL; verified by `python scripts/web_quality_pipeline.py audit-gate`) |
|---|---|---|
| `M0` | Discovery | Vision, users, journeys, mode, platforms, non-goals, and risks recorded; research plan approved. |
| `M1` | Definition | IA/navigation, stack decision, data model, API contract, design tokens, tracking plan, and threat model approved. |
| `M2` | Prototype | Clickable prototype of the top journeys; first usability panel run; at most 2 severity-1 issues outstanding. |
| `M3` | Alpha | Core journeys built end-to-end behind auth; CI green; E2E smoke tests; accessibility audit has no critical issues. |
| `M4` | Beta | Feature complete for v1; budgets met on reference devices; full usability panel; security and privacy review passed; staging soak. |
| `M5` | Launch | Production deploy or store approval; monitoring, alerts, and rollback drill verified; legal pages live; owner Go. |
| `M6` | Operate | Post-launch metrics review; error budget respected; prioritized backlog and next-cycle plan. |

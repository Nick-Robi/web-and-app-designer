---
name: web-app-stack
description: Shared workflow for choosing and scaffolding the right web or app stack (static site, content site, SaaS web app, PWA, Expo/React Native, Flutter, native, Tauri/Electron) with TypeScript, linting, testing, CI, and quality budgets wired in from the first commit.
---

# Web & App Stack Selection and Scaffolding

## Scope
- Shared studio workflow used by `web_designer`, `app_designer`, `frontend_engineer`, `native_app_engineer`, `backend_engineer`, and `ci_expert` at M0-M1.
- Decide the stack from product needs, scaffold it under `product/`, and wire quality gates before feature work starts.

## Raw Starting Material
- `PRODUCTION.md`: product type, platforms, audience devices and networks, SEO needs, offline needs, team skills, hosting constraints, and budgets.
- Existing code, APIs, or design systems that must be reused; never pick a stack from trend alone.

## Core Frameworks & Mental Models
- **Match rendering to content**:
  - Mostly static marketing or docs site: Astro or Next.js static export, with a headless CMS if non-developers edit content.
  - SEO-critical dynamic site or storefront: Next.js (App Router) or Remix/React Router, SvelteKit, or Nuxt with SSR/ISR.
  - Authenticated SaaS dashboard: Vite + React or Next.js with mostly client rendering behind auth, plus TanStack Query.
- **Match app delivery to reach and device APIs**:
  - Installable web app with modest device needs: PWA (web app manifest, service worker, offline shell).
  - iOS and Android from one codebase: Expo/React Native (New Architecture) or Flutter.
  - Deep platform integration, widgets, or peak performance: native Swift/SwiftUI and Kotlin/Jetpack Compose.
  - Desktop: Tauri (small binaries, Rust core) or Electron (mature ecosystem, larger footprint).
- **Monorepo for shared code**: `product/` with `web/`, `mobile/`, `desktop/`, `api/`, and `packages/` (`ui`, `design-tokens`, `shared`) managed by pnpm workspaces and Turborepo or Nx.
- **Boring, well-supported defaults** beat novelty: TypeScript strict mode, ESLint or Biome, Prettier, Vitest, Playwright, and a hosted Postgres.

## Unprompted Expert Practices
- Turn on TypeScript `strict`, lint, format, and test checks in CI on the first commit.
- Add `python scripts/web_quality_pipeline.py audit-html` and `audit-budget` to CI as soon as a production build exists.
- Write down the stack decision and the rejected alternatives in `PRODUCTION.md`, not in a new document.
- Pin Node and package manager versions (`.nvmrc`, `packageManager` field) and commit lockfiles.

## Workflow & Processes
1. **Decide**: score candidate stacks against SEO, offline, device APIs, team skills, hosting, and cost; the head approves.
2. **Scaffold**: create the workspace under `product/` with the official generator (`npm create vite@latest`, `npx create-next-app@latest`, `npm create astro@latest`, `npx create-expo-app@latest`, `flutter create`, `npm create tauri-app@latest`).
3. **Wire quality**: strict TypeScript, lint/format, unit and E2E test runners, CI jobs, budgets, and preview deploys.
4. **Hand off**: share commands (`dev`, `build`, `test`, `lint`) and budget results with the team.

## Industry Tools & Standards
- Next.js, Astro, Vite, React, SvelteKit, Nuxt, Remix/React Router, Expo/EAS, React Native, Flutter, SwiftUI, Jetpack Compose, Tauri, Electron, pnpm, Turborepo, Nx, Tailwind CSS, shadcn/ui, Vitest, Playwright, Maestro, Vercel, Netlify, Cloudflare.
- Web App Manifest, Service Workers, Core Web Vitals, WCAG 2.2 AA, semantic versioning.

## Verify
- **External Ground-Truth Oracles**: the scaffold's `build`, `lint`, `typecheck`, and `test` commands all exit `0` in CI on a clean checkout; `python scripts/web_quality_pipeline.py audit-html` and `audit-budget` PASS on the first production build; and `python scripts/web_quality_pipeline.py audit-manifest` PASS for PWAs.
- `ci_expert` confirms pipeline wiring; the owning head approves the stack decision.

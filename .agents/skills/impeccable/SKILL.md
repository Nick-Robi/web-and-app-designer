---
name: impeccable
description: Out-of-distribution UI design vocabulary and critique playbooks (critique, audit, polish, bolder, quieter, distill, harden, onboard, animate, colorize, typeset, layout, delight, overdrive, clarify, adapt, optimize) in pure markdown without external binary downloaders.
license: Apache-2.0
metadata:
  author: Paul Bakaus (pbakaus)
  upstream: https://github.com/pbakaus/impeccable
  version: "4.12.0"
---

# Impeccable (Standalone Markdown Studio Edition)

Modified from `pbakaus/impeccable` v4.12.0 (Apache-2.0 §4(b); retain `LICENSE` and `NOTICE.md`), with the upstream binary launcher (`scripts/impeccable*`) and local live-browser server intentionally omitted for zero-binary supply-chain security. Also absorbs the standalone finish-gate evidence discipline popularized by `uizze/anti-ui-slop`.

> **Studio Document Policy & Craft Framing:**
> - **Studio `Docs: forbidden` Reconciliation (`GEMINI.md`):** Inside studio production, `PRODUCTION.md` is the canonical product truth (do not create `PRODUCT.md`), and non-head roles (`brand_designer`, `ui_designer`) must **not** create `DESIGN.md` or `.impeccable/*.md` prose files unless explicitly authorized by `web_designer`/`app_designer`/owner — persist extracted design systems as W3C `2025.10` `.tokens.json`, stylesheet/theme tokens, and concise chat critique handoffs to the owning head.
> - **Raw Starting Material:** Start from `PRODUCTION.md`, `brand_designer`'s brand system, live W3C `.tokens.json` / incumbent stylesheets, actual rendered viewport captures (`1440×900`, `768×1024`, `390×844`), and real domain copy/state data (`default`, `hover`, `focus-visible`, `active`, `loading`, `disabled`, `empty`, `error`) — never invented brand facts or placeholder chrome.
> - **Unprompted Expert Practices:** Load [reference/craft-floor.md](reference/craft-floor.md) and the exact surface mode (`mode-persuade.md` / `mode-operate.md` / `mode-read.md`) before every edit; run an unprompted `critique` + `audit` + `harden` pass (`+40%` i18n expansion, RTL, empty/error states, custom-control drag-vs-scroll conflict) before signing off; always separate static code inspection from rendered capture evidence.
> - **Exact Methods & Tools:** Phase-routed markdown playbooks below (Stage 1 `shape`/`operate`/`craft-floor` on SaaS/workspace web apps; Stage 4 refinement verbs `bolder`/`quieter`/`distill`/`harden`/`clarify`/`adapt` strictly on-demand for targeted defects), zero-binary studio verification via `.agents/skills/unslop-anything/scripts/detect.js` + `.agents/skills/design-taste-frontend/scripts/{shoot,consistency,perf,copy-lint}.mjs`, `python scripts/web_quality_pipeline.py audit-contrast`, `python scripts/web_quality_pipeline.py audit-html`, and `python scripts/grading_rubric.py evaluate`.
> - **External Ground-Truth Oracles:** Real rendered multi-viewport captures (`1440×900`, `768×1024`, `390×844`) audited via `.agents/skills/unslop-anything/scripts/detect.js` + `.agents/skills/design-taste-frontend/scripts/{shoot,consistency,perf,copy-lint}.mjs`, `python scripts/web_quality_pipeline.py audit-contrast` (WCAG 2.2 AA), `axe-core` / keyboard-only focus traversal, independent Market-Calibrated Grading (`python scripts/grading_rubric.py evaluate`: Linear/Stripe/Apple `10/10` anchor, `<= 2.9/10` hard cap on any P0/0-dim/unverified render, `< 5.0/10 DISCARD` + `$deep-research`), and physical touch/Safari gesture verification (explicitly logged as open when only Chromium emulation ran).

## Core Principles

- **Finish the job.** Deliver complete, production-grade UI states (`default`, `hover`, `focus-visible`, `active`, `loading`, `disabled`, `empty`, `error`) without placeholder chrome or shortcuts.
- **Scale ambition to the surface's mode.** Read the matching mode reference before designing:
  - **Persuade / Marketing / Storefront** -> [reference/mode-persuade.md](reference/mode-persuade.md)
  - **Operate / Dashboards / HUDs / Menus** -> [reference/mode-operate.md](reference/mode-operate.md)
  - **Read / Docs / Codex / Lore** -> [reference/mode-read.md](reference/mode-read.md)
- **Read the Craft Floor before every UI edit.** Before touching UI code, load [reference/craft-floor.md](reference/craft-floor.md) — it holds the non-negotiable quality floor, absolute AI-slop bans, and visual reflexes automated linters miss.
- **Standalone Context & Rendered Verification (Zero Binary CLI).**
  1. Read existing project context directly from `PRODUCTION.md`, `DESIGN.md` (if present and owner-authorized), W3C `.tokens.json`, `brand_designer`'s brand system, and incumbent UI source files — never invent missing brand facts.
  2. Ignore any `[omitted upstream impeccable CLI]` or `scripts/impeccable` mentions inside upstream reference files — they are superseded by `node .agents/skills/unslop-anything/scripts/detect.js <dir> --json --fail-on noticeable` + `.agents/skills/design-taste-frontend/scripts/shoot.mjs` + `.agents/skills/design-taste-frontend/scripts/consistency.mjs` + `.agents/skills/design-taste-frontend/scripts/perf.mjs` and `python scripts/web_quality_pipeline.py audit-contrast`.
  3. **Evidence Distinction & Bounded Finish Gate:** Never claim visual verification without inspecting actual rendered captures at representative desktop (`1440x900`), tablet (`768x1024`), and mobile (`390x844`) viewports. Distinguish static code audit from rendered visual checks; batch material fixes and re-inspect once rather than looping blindly.

## Design Vocabulary & Playbooks

Load only the playbook(s) matching the requested task:

| Command / Intent | Phase | Purpose | Playbook |
|---|---|---|---|
| `new-work` | Create | New interface, major redesign, or replacement visual world | [reference/new-work.md](reference/new-work.md) · [reference/new-work-world.md](reference/new-work-world.md) · [reference/new-work-comp.md](reference/new-work-comp.md) |
| `shape` | Plan | Task discovery and surface framing before coding | [reference/shape.md](reference/shape.md) |
| `operate` | Create | Product, workspace, settings, inventory, or dashboard UI | [reference/operate.md](reference/operate.md) |
| `critique` | Review | Design-director critique across hierarchy, taste, and UX | [reference/critique.md](reference/critique.md) · [reference/critique-rubric.md](reference/critique-rubric.md) |
| `audit` | Review | Technical quality, accessibility, theming, and responsive audit | [reference/audit.md](reference/audit.md) · native: [reference/audit.native.md](reference/audit.native.md) |
| `component-review` | Review | Isolated component state, token, and affordance audit | [reference/component-review.md](reference/component-review.md) |
| `polish` | Refine | Final alignment, spacing, contrast, and micro-detail pass | [reference/polish.md](reference/polish.md) |
| `bolder` | Refine | Amplify safe, timid, or generic AI-looking designs | [reference/bolder.md](reference/bolder.md) |
| `quieter` | Refine | Tone down loud, cluttered, or overstimulating screens | [reference/quieter.md](reference/quieter.md) |
| `distill` | Refine | Strip chrome to essence and maximize signal-to-noise | [reference/distill.md](reference/distill.md) |
| `harden` | Refine | Error states, i18n expansion, RTL, overflow, and edge cases | [reference/harden.md](reference/harden.md) |
| `onboard` | Refine | First-run FTUE flows, empty states, and progressive activation | [reference/onboard.md](reference/onboard.md) |
| `animate` | Enhance | Purposeful state choreography and motion | [reference/animate.md](reference/animate.md) |
| `colorize` | Enhance | Strategic perceptual color on monochrome or flat UIs | [reference/colorize.md](reference/colorize.md) |
| `typeset` | Enhance | Type scale, pairing, hierarchy, and rhythm | [reference/typeset.md](reference/typeset.md) |
| `layout` | Enhance | Spacing grids, visual rhythm, and spatial hierarchy | [reference/layout.md](reference/layout.md) |
| `delight` | Enhance | Memorable tactile touches without slowing high-frequency actions | [reference/delight.md](reference/delight.md) |
| `overdrive` | Enhance | Opt-in signature interaction craft (only after direction is settled) | [reference/overdrive.md](reference/overdrive.md) |
| `clarify` | Fix | Crisp UX copy, labels, empty states, and error recovery | [reference/clarify.md](reference/clarify.md) |
| `adapt` | Fix | Multi-viewport desktop, handheld, mobile, and native adaptation | [reference/adapt.md](reference/adapt.md) · native: [reference/adapt.native.md](reference/adapt.native.md) |
| `optimize` | Fix | Rendering, layout thrash, and interaction latency fixes | [reference/optimize.md](reference/optimize.md) |
| `extract` / `document` | System | Extract reusable W3C tokens/patterns (or `DESIGN.md` only if owner-authorized outside `Docs: forbidden`) | [reference/extract.md](reference/extract.md) · [reference/document.md](reference/document.md) |
| `visualize` | Data | Charts, tables, and quantitative HUD/telemetry visualization | [reference/visualize.md](reference/visualize.md) |
| `ios` / `android` | Native | Mobile HIG & Material 3 platform conventions | [reference/ios.md](reference/ios.md) · [reference/android.md](reference/android.md) |
| `routing` | Guide | Context-aware workflow selection | [reference/routing.md](reference/routing.md) |

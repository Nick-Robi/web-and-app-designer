# Third-Party Notices & License Boundary Register

This repository contains vendored agent skill packages under `.agents/skills/` and pinned Git submodules under `tools/web-ecosystem/` (declared in [`tools/web-ecosystem/manifest.json`](tools/web-ecosystem/manifest.json)).

> **Shipping boundary (`never_ship_in_product: true`):** every submodule under `tools/` lives strictly outside `product/`. Never copy submodule directories into `product/`. Runtime libraries enter `product/` only through a package manager with a lockfile, an SBOM entry, and a notice here. Product asset licenses are recorded in `product/brand/licenses.json` (see `studio/ASSETS.md`).

---

## 1. Vendored agent skills (`.agents/skills/`)

Each vendored skill keeps its upstream `LICENSE` / `NOTICE` files. A `NOTICE.md` records the upstream repository, subpath, pinned commit, and studio modifications. A "Studio Craft Framing" blockquote is added to each `SKILL.md`, marked as a modification per Apache-2.0 §4(b) where applicable.

| Upstream repository (pinned) | Local skill path(s) | License | Attribution & studio modifications |
|---|---|---|---|
| `addyosmani/web-quality-skills` (`afa8da942115`) | `accessibility`, `core-web-vitals`, `seo`, `web-quality-audit` | `MIT` | Copyright (c) Addy Osmani. Relative links to non-vendored upstream skills rewritten to pinned GitHub URLs or `web-perf`. `web-quality-audit/scripts/analyze.sh` is read-only. |
| `cloudflare/skills` (`ff191de7d903`) | `web-perf` | `Apache-2.0` | Copyright Cloudflare, Inc. Framing header marked per Apache-2.0 §4(b). |
| `vercel-labs/agent-skills` & `vercel-labs/web-interface-guidelines` | `web-design-guidelines` | `MIT` | Copyright (c) 2025 Vercel Labs (`LICENSE` preserved). Offline-pinned guidelines snapshot. |
| `stripe/ai` (`cfaab55a397f`) | `stripe-best-practices` | `MIT` | Copyright (c) Stripe, Inc. Framing header added; Stripe AI toolkit and MCP code not vendored. |
| `supabase/agent-skills` (`c9be0e931b79`) | `supabase-postgres-best-practices` | `MIT` | Copyright (c) Supabase. Framing header added. |
| `wshobson/agents` (`c96b5f6552db`) | `mobile-ios-design`, `nodejs-backend-patterns`, `pci-compliance`, `react-native-architecture` | `MIT` | Copyright (c) Seth Hobson. Framing header added. |
| `anthropics/skills` (`e4bb5d960d87`) | `mcp-builder`, `skill-creator`, `webapp-testing` | `Apache-2.0` *(selective)* | Only Apache-2.0 skill folders are vendored (`LICENSE.txt` and `NOTICE.md` preserved). Source-available document skills are excluded. |
| `pbakaus/impeccable` (`v4.12.0`) | `impeccable` | `Apache-2.0` | `LICENSE` and `NOTICE.md` preserved, including the MIT attribution to `ehmo/platform-design-skills`. Upstream binary CLI and browser extension omitted. Adapted files carry §4(b) notices. |
| `Leonxlnx/taste-skill` (`v2.5.1`) | `design-taste-frontend` | `MIT` | Copyright (c) 2026 Leonxlnx. Local servers hardened; the `Stop` hook, external scrapers, and demo rasters are stripped. |
| `emilkowalski/skills` | `emil-design-eng` | `MIT` | Copyright (c) 2026 Emil Kowalski. Framing header added. |
| `jakubkrehel/make-interfaces-feel-better` | `make-interfaces-feel-better` | `MIT` | Copyright (c) 2026 Jakub Krehel. Framing header added. |
| `erkamyaman/unslop-anything` (`v3.3.1`) | `unslop-anything` | `MIT` | Copyright (c) 2026 Erkam Yaman. Interactive installer, demo rasters, and scrapers omitted. |
| `monid-ai/monid` (`210ad135e6ca`) | `monid` | `MIT` | Copyright (c) 2026 Monid Inc. Hardened studio playbook; removed self-overwrite skill install and gated paid API/MCP execution on owner budget and Autonomy Mode. |
| Google Gemini (`gemini-original`) | `deep-research`, `gemini-frontend-design` | `Apache-2.0` | `LICENSE` (Apache-2.0) included in each skill directory. |
| Studio-original | `web-app-stack`, `app-data-architecture`, `skill-scout`, `planner`, `gc-sweeper`, and the 27 role skills | Repository license | Authored for this studio. |

---

## 2. Pinned Git submodules (`tools/web-ecosystem/`)

Initialize with `git -c core.longpaths=true submodule update --init --depth 1`. Full license conditions are listed per entry in the manifest.

| Manifest id | Upstream | License | Shipping boundary |
|---|---|---|---|
| `web-quality-skills` | addyosmani/web-quality-skills | MIT | Authoring / agent instructions only |
| `anthropics-skills` | anthropics/skills | Apache-2.0 | Authoring / agent instructions only |
| `supabase-agent-skills` | supabase/agent-skills | MIT | Authoring / agent instructions only |
| `wshobson-agents` | wshobson/agents | MIT | Authoring / agent instructions only |
| `cloudflare-skills` | cloudflare/skills | Apache-2.0 | Authoring / agent instructions only |
| `stripe-ai` | stripe/ai | MIT | Authoring / agent instructions only |
| `playwright-mcp` | microsoft/playwright-mcp | Apache-2.0 | Authoring / internal QA only |
| `chrome-devtools-mcp` | ChromeDevTools/chrome-devtools-mcp | Apache-2.0 | Authoring / internal QA only |
| `mobile-mcp` | mobile-next/mobile-mcp | Apache-2.0 | Authoring / internal QA only |
| `lighthouse` | GoogleChrome/lighthouse | Apache-2.0 | Dev dependency via package manager |
| `axe-core` | dequelabs/axe-core | MPL-2.0 | Dev dependency via package manager (unmodified) |
| `web-vitals` | GoogleChrome/web-vitals | Apache-2.0 | Runtime via package manager, with notice |
| `monid` | monid-ai/monid | MIT | Authoring / agent tooling only |

---

## 3. Shipping a commercial product from this template

1. Keep `tools/`, `.agents/`, `.gemini/`, `scripts/`, and `wiki/` out of release artifacts. Only `product/` builds ship.
2. Generate an SBOM (CycloneDX or SPDX) from lockfiles for every release, and keep this file and in-app "Open-source licenses" screens current.
3. Have `policy_analyst` review any GPL, AGPL, LGPL, MPL-modified, or `NOASSERTION` dependency before release.
4. Record fonts, icons, imagery, and AI-generated media in `product/brand/licenses.json` according to `studio/ASSETS.md`.

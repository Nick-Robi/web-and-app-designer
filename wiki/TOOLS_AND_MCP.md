# Tools & MCP Bridges

## Local MCP servers ([`.gemini/settings.json`](../.gemini/settings.json))

Cross-platform Gemini CLI MCP bridge definitions (retains bare `npx` and exact server keys `playwright`, `chrome_devtools`, `mobile`):

| Server | Command | Purpose | Used by |
|---|---|---|---|
| `playwright` | `npx -y @playwright/mcp@0.0.86 --headless` | Microsoft Playwright MCP (Apache-2.0; pinned at tools/web-ecosystem/playwright-mcp) for browser automation, accessibility snapshots, E2E flows, and usability sessions. | `app_designer`, `commerce_engineer`, `frontend_engineer`, `growth_strategist`, `motion_designer`, `qa_lead`, `test_automation_engineer`, `ui_designer`, `usability_tester_accessibility`, `usability_tester_chaos_breaker`, `usability_tester_newcomer`, `ux_researcher`, `web_designer` |
| `chrome_devtools` | `npx -y chrome-devtools-mcp@1.14.0 --headless --isolated` | Chrome DevTools MCP (Apache-2.0; pinned at tools/web-ecosystem/chrome-devtools-mcp) for performance traces, Core Web Vitals, network, and console inspection. | `frontend_engineer`, `web_designer` |
| `mobile` | `npx -y @mobilenext/mobile-mcp@1.0.20` | Mobile MCP (Apache-2.0; pinned at tools/web-ecosystem/mobile-mcp) for driving iOS simulators and Android emulators/devices. | `app_designer`, `native_app_engineer`, `test_automation_engineer`, `usability_tester_accessibility`, `usability_tester_chaos_breaker` |

MCP servers are authoring and QA tooling only. They run locally over stdio, never receive production secrets, and are reviewed by `security_engineer` before they are added. Build new ones with the `mcp-builder` skill.

## Antigravity MCP plugins (`.agents/plugins/`)

Antigravity discovers project-scoped MCP bundles under `.agents/plugins/*/plugin.json` and `.agents/plugins/*/mcp_config.json`. On Windows, Node `spawn(shell: false)` fails with `ENOENT` or blocked `npx.ps1` when `"command": "npx"` is used, and fails with `EINVAL` when `"command": "npx.cmd"` is spawned directly. Both Antigravity plugins therefore wrap `npx` with `"command": "cmd"` and `"args": ["/c", "npx", "-y", ...]`, while `.gemini/settings.json` stays unchanged for cross-platform Gemini CLI usage.

| Plugin | Default state | Servers | Manifest & Config | Command |
|---|---|---|---|---|
| `web-qa-mcp` | Enabled by default | `playwright`, `chrome_devtools` | [`plugin.json`](../.agents/plugins/web-qa-mcp/plugin.json), [`mcp_config.json`](../.agents/plugins/web-qa-mcp/mcp_config.json) | `cmd /c npx -y @playwright/mcp@0.0.86 --headless` and `cmd /c npx -y chrome-devtools-mcp@1.14.0 --headless --isolated` |
| `mobile-mcp` | Opt-in (`"disabled": true`) | `mobile` | [`plugin.json`](../.agents/plugins/mobile-mcp/plugin.json), [`mcp_config.json`](../.agents/plugins/mobile-mcp/mcp_config.json) | `cmd /c npx -y @mobilenext/mobile-mcp@1.0.20` |

### Enabling opt-in plugins

`mobile-mcp` ships with `"disabled": true` so web-only sessions do not stall waiting for an iOS Simulator/Android Emulator or spend context tokens on unused mobile tools. When a simulator, emulator, or device is active, enable it via Antigravity Settings > Plugins or run:

```bash
agy plugin enable mobile-mcp
```

Disable it again when mobile QA is complete (`agy plugin disable mobile-mcp`).

## Machine-readable toolkit catalog & machine-global skills ([`studio/toolkit_catalog.json`](../studio/toolkit_catalog.json))

[`studio/toolkit_catalog.json`](../studio/toolkit_catalog.json) indexes the entire studio toolkit with `when_to_use`, `why_useful`, `roles[]`, and `relative_path` on every entry (55 workspace skills, 13 `tools/web-ecosystem/*` submodules, 2 Antigravity MCP plugins, and 4 machine-global toolkits). `scripts/studio_orchestrator.py` loads this catalog gracefully and injects role-scoped `toolkit_on_demand` guidance into `route` assignments and `build-brief` specialist briefs.

Machine-global Antigravity skills and CLIs are referenced strictly by logical IDs (zero personal workstation paths):

| Global entry | Logical path | When to use |
|---|---|---|
| `demolab` | `global:plugins/demolab` | Global `deep-research` and `gemini-frontend-design` plugin; workspace copies under `.agents/skills/` take priority when present. |
| `meshoptimizer` (`gltfpack` CLI v1.3 on `PATH`) | `global:skills/meshoptimizer` | WebGL, Three.js, React Three Fiber, interactive 3D web heroes, and 3D product configurators needing compact `.glb` assets, GPU vertex-cache optimization, and `-r report.json` telemetry. Use `gltfpack -i in.glb -o out.glb -cc -kn -km -ke -tc color -tu normal,attrib -tl 2048 -r report.json` (KTX2 BasisU) or `-tw` (WebP) with `GLTFLoader.setMeshoptDecoder(MeshoptDecoder)` + `KTX2Loader`. |
| `blender-*` (28 Blender 5.3 skills + `image-to-sculpt`) | `global:skills/blender-*` | Authoring, lookdev, QA (`blender-asset-qa`), node cloth/hair draping (`blender-simulation`, `blender-clothing`, `blender-hair-grooming`: Blender 5.2+ XPBD `Cloth Dynamics (Experimental)` / `Hair Dynamics` nodes, NVIDIA Newton/NeDO `ac9_cloth_sim` & `newton-blender`, ZOZO `ppf-contact-solver` with separate garment meshes/skeletons), and baked GLB export (`blender-export-pipelines` + `gltfpack -cc -kn -km -ke`) for bespoke 3D web hero assets, apparel configurators, or interactive turntables without polluting `.agents/skills/` or shipping GPL authoring add-ons into `product/`. |
| `studio-global-toolkit` | `global:plugins/studio-global-toolkit` | Global cross-workspace toolkit awareness rules and session utilities (`compact-window`). |

## Pinned web ecosystem ([`tools/web-ecosystem/manifest.json`](../tools/web-ecosystem/manifest.json))

Boundary: `never_ship_in_product: true`.

### Submodule initialization (Windows-safe & cross-platform)

Initialize all 13 submodules at their exact pinned commits using shallow checkout with long paths enabled and Git LFS smudge disabled (prevents Windows `MAX_PATH` failures in deep fixture trees and avoids LFS smudge stalls):

```powershell
$env:GIT_LFS_SKIP_SMUDGE='1'
git -c core.longpaths=true submodule update --init --checkout --depth 1 --jobs 8
```

On POSIX shells:

```bash
GIT_LFS_SKIP_SMUDGE=1 git -c core.longpaths=true submodule update --init --checkout --depth 1 --jobs 8
```

### Linked Git worktree submodule caveats

- **Never pass `--recursive` during submodule init**: Nested submodules inside upstream repositories (such as `chrome-devtools-mcp/third_party/devtools-frontend`) pull multi-GB upstream trees including `llvm-project` and can leave nested submodules dirty; always run top-level `--init --checkout --depth 1` only.
- **Private worktree module storage**: Initializing submodules inside a linked `git worktree` stores each submodule's git directory privately under `.git/worktrees/<worktree-name>/modules/` rather than sharing the main checkout's `.git/modules/`.
- **`git worktree move` restriction**: Git refuses to run `git worktree move` on a linked worktree once it has initialized submodules.
- **`git worktree remove` requirement**: Removing a linked worktree with initialized submodules requires `git worktree remove --force` (or `--force --force` if submodule trees are dirty).
- **Targeted worktree init option**: In lightweight worktrees that only need specific reference repos, initialize only the needed paths instead of all 13 submodules:
  ```powershell
  $env:GIT_LFS_SKIP_SMUDGE='1'
  git -c core.longpaths=true submodule update --init --checkout --depth 1 -- tools/web-ecosystem/<repo-id>
  ```

| Id | Category | Upstream | License | Boundary | Skills | Agents | Purpose |
|---|---|---|---|---|---|---|---|
| `web-quality-skills` | agent_skills | https://github.com/addyosmani/web-quality-skills | `MIT` | authoring_and_agent_instructions_only | `accessibility`, `core-web-vitals`, `seo`, `web-quality-audit` | `frontend_engineer`, `ui_designer`, `growth_strategist`, `usability_tester_accessibility`, `qa_lead` | Lighthouse-aligned web quality skills (performance, Core Web Vitals, accessibility, SEO, best practices); four are vendored into .agents/skills/ with NOTICE.md. |
| `anthropics-skills` | agent_skills | https://github.com/anthropics/skills | `Apache-2.0` | authoring_and_agent_instructions_only | `mcp-builder`, `skill-creator`, `webapp-testing` | `studio_curator`, `test_automation_engineer` | Anthropic reference skills for MCP servers, skill authoring, and Playwright web app testing. |
| `supabase-agent-skills` | agent_skills | https://github.com/supabase/agent-skills | `MIT` | authoring_and_agent_instructions_only | `supabase-postgres-best-practices` | `backend_engineer`, `account_engineer`, `security_engineer` | Postgres schema, RLS, indexing, and connection guidance. |
| `wshobson-agents` | agent_skills | https://github.com/wshobson/agents | `MIT` | authoring_and_agent_instructions_only | `mobile-ios-design`, `nodejs-backend-patterns`, `pci-compliance`, `react-native-architecture` | `native_app_engineer`, `app_designer`, `backend_engineer`, `commerce_engineer` | Large agent/skill catalog; mobile, Node.js backend, and PCI compliance skills are vendored. |
| `cloudflare-skills` | agent_skills | https://github.com/cloudflare/skills | `Apache-2.0` | authoring_and_agent_instructions_only | `web-perf` | `frontend_engineer`, `release_engineer` | Cloudflare web performance and edge deployment skills. |
| `stripe-ai` | agent_skills | https://github.com/stripe/ai | `MIT` | authoring_and_agent_instructions_only | `stripe-best-practices` | `commerce_engineer` | Stripe's official agent skills and MCP tooling; stripe-best-practices is vendored for payments, Connect, Billing, and Tax guidance. |
| `playwright-mcp` | mcp_server | https://github.com/microsoft/playwright-mcp | `Apache-2.0` | authoring_and_internal_qa_only | — | `test_automation_engineer`, `frontend_engineer`, `usability_tester_newcomer`, `usability_tester_chaos_breaker`, `usability_tester_accessibility`, `web_designer` | Playwright MCP bridge for browser automation, accessibility snapshots, and usability sessions. |
| `chrome-devtools-mcp` | mcp_server | https://github.com/ChromeDevTools/chrome-devtools-mcp | `Apache-2.0` | authoring_and_internal_qa_only | — | `frontend_engineer`, `web_designer` | Chrome DevTools MCP for performance traces, network inspection, and console capture. |
| `mobile-mcp` | mcp_server | https://github.com/mobile-next/mobile-mcp | `Apache-2.0` | authoring_and_internal_qa_only | — | `native_app_engineer`, `app_designer`, `test_automation_engineer`, `usability_tester_chaos_breaker`, `usability_tester_accessibility` | Mobile MCP for driving iOS simulators and Android emulators/devices. |
| `lighthouse` | quality_oracle | https://github.com/GoogleChrome/lighthouse | `Apache-2.0` | dev_dependency_via_package_manager | — | `frontend_engineer`, `growth_strategist`, `qa_lead`, `ci_expert` | Lighthouse performance, accessibility, SEO, and best-practice audits (lab oracle). |
| `axe-core` | quality_oracle | https://github.com/dequelabs/axe-core | `MPL-2.0` | dev_dependency_via_package_manager | — | `test_automation_engineer`, `usability_tester_accessibility`, `ui_designer` | axe-core WCAG 2.2 accessibility rules engine used via @axe-core/playwright. |
| `web-vitals` | runtime_library | https://github.com/GoogleChrome/web-vitals | `Apache-2.0` | runtime_via_package_manager_with_notice | — | `frontend_engineer`, `product_analyst` | web-vitals RUM library for LCP, INP, and CLS field collection. |
| `monid` | agent_tools | https://github.com/monid-ai/monid | `MIT` | authoring_and_agent_tooling_only | `monid` | `backend_engineer`, `growth_strategist`, `product_analyst`, `studio_curator`, `ux_researcher` | Monid open connector layer, compiler, and sealed-unit execution engine (38+ provider connectors for search, scraping, enrichment, SEO, reviews, and media); hardened monid skill is vendored into .agents/skills/monid/. |

## Product toolchain (installed per project, never vendored)

| Need | Recommended tools |
|---|---|
| Web frameworks | Next.js, Astro, SvelteKit, Nuxt, Remix/React Router, Vite |
| Native & cross-platform | Expo / React Native, Flutter, SwiftUI, Jetpack Compose, Tauri, Electron |
| Backend & data | Node (Hono, Fastify, NestJS), Postgres (Supabase, Neon), Drizzle/Prisma, Redis, BullMQ |
| Testing | Vitest/Jest, Playwright, `@axe-core/playwright`, Detox, Maestro, Lighthouse CI |
| Observability | OpenTelemetry, Sentry, `web-vitals` RUM |
| Delivery | Vercel, Netlify, Cloudflare Pages/Workers, Fly.io, Docker, EAS Build/Submit, Fastlane |

## Per-project manual setup gates

- Apple Developer Program and Google Play Console enrollment.
- Domain and DNS.
- Hosting and database accounts.
- Payment provider.
- Signing certificates.
- Monid hosted API / Streamable HTTP MCP (`https://mcp.monid.ai/v1`) and `@monid-ai/cli` are opt-in owner-budget-gated external tools (not pre-wired in `.gemini/settings.json`); local `deno task` execution inside `tools/web-ecosystem/monid` requires Deno.

The owner holds all credentials. Agents request access and never commit secrets (see `studio/DEVOPS.md`).

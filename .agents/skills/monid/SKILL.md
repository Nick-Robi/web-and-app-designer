---
name: monid
description: >-
  Work with the pinned Monid open-source connector layer (`tools/web-ecosystem/monid`: declarative TypeScript `defineProvider`/`defineEndpoint` schemas, compiler, and fixture-replayed sealed-unit engine across 38+ external providers) and Monid's owner-budget-gated `discover`/`inspect`/`run` workflow for web search, scraping, SEO, enrichment, reviews, and media APIs.
license: MIT (see LICENSE)
metadata:
  author: Monid Inc
  upstream: https://github.com/monid-ai/monid
  commit: "210ad135e6cad93174aa8c0f1a0ba847f72a3dbc"
---

> **Studio Adaptation & Security Hardening (`MIT`, `GEMINI.md` compliant):** Wraps `https://github.com/monid-ai/monid` pinned at `210ad135e6cad93174aa8c0f1a0ba847f72a3dbc` under `tools/web-ecosystem/monid` (see `NOTICE.md` and `LICENSE`). Upstream self-modifying skill overwrite (`monid skill get -o ...`) and unprompted global `npm install -g` commands are stripped; paid hosted `run` calls, live vendor keys, and remote MCP (`https://mcp.monid.ai/v1`) require explicit owner approval.
>
> **Studio Craft Framing (`GEMINI.md` compliant):**
> - **Raw Starting Material:** Pinned connector definitions and fixtures in `tools/web-ecosystem/monid/connectors/`, vendor API documentation, `PRODUCTION.md` Autonomy Mode, and explicit owner budget authorization.
> - **Unprompted Expert Practices:** Separate free/offline operations (schema inspection, `deno task check`, fixture-replayed `deno task test`, Monid `discover`/`inspect`) from billed `run` calls; preserve closed-term pure hooks, RFC-8785 deterministic compilation, and raw-envelope usage settlement; prefer existing owner vendor keys when already configured; never copy submodule code into `product/`.
> - **Exact Methods & Tools:** `tools/web-ecosystem/monid` (`defineProvider`, `defineEndpoint`, `deno task check`, `deno task test`, `deno task catalog`, `deno task compiler:compile`, `deno task version:check`, `deno task engine:run`), opt-in `@monid-ai/cli`, and opt-in remote Streamable HTTP MCP (`https://mcp.monid.ai/v1`).
> - **External Ground-Truth Oracles:** `deno task check && deno task test` (zero-network fixture replay, when Deno is installed), byte-identical double `deno task compiler:compile`, `deno task version:check`, and `python scripts/check_repository.py` + `python scripts/studio_curator.py check` exiting `0`.

# Monid Connector Layer & External Tooling

Monid provides a declarative TypeScript connector framework (`defineProvider`, `defineEndpoint`, zod input/output schemas, pure hooks, and a sealed-unit engine) plus a hosted tool gateway (`discover` -> `inspect` -> `run`) spanning **38+ provider connectors** across web search and scraping (`exa`, `firecrawl`, `tinyfish`, `search1api`, `apify`, `litescrape`, `mrscraper`, `octen`), SEO and market data (`ahrefs`, `dataforseo`, `alibaba`, `channel3`, `opoint`, `orbit`), enrichment and verification (`apollo`, `clay`, `contactout`, `hunterio`, `outbound-dev`, `pdl`, `fundable`), and media/AI (`heygen`, `kling`, `minimax`, `bytedance`, `magic-hour`, `openai`).

## Two Operating Modes

1. **Local open-source connector layer (`tools/web-ecosystem/monid`):**
   - Inspect provider rate cards, input/output contracts, auth patterns, and fixtures offline without keys or network.
   - Author or modify connectors and verify deterministically using `deno task` inside `tools/web-ecosystem/monid` (requires Deno installed locally).
   - Execute single endpoints locally with the owner's existing vendor credentials (`<PROVIDER>_CREDENTIALS_<FIELD>`) via `deno task engine:run`.
2. **Opt-in hosted gateway (`discover` -> `inspect` -> `run`):**
   - **Discover:** Match job intent to ranked endpoints, prices, and observed health/latency (free).
   - **Inspect:** Read input schema, pricing model, and usage notes before execution (free).
   - **Run:** Execute an endpoint and receive structured JSON billed per call to the owner's workspace wallet or x402 (paid — owner approval required).

## Security, Budget & Autonomy Gates

- **Shipping boundary (`never_ship_in_product`):** Keep `tools/web-ecosystem/monid` strictly outside `product/`. Never copy submodule TypeScript files into `product/`. If a product requires an external API integration, implement a clean product client/adapter in `product/api/` or `product/workers/` with owner-approved dependencies.
- **No self-modifying skills or silent installs:** Never run `monid skill get -o ...` or install global npm packages (`npm install -g @monid-ai/cli`) without explicit owner confirmation.
- **Owner budget gate:** `discover` and `inspect` are free, whereas any paid `run` call (via `@monid-ai/cli`, `https://mcp.monid.ai/v1`, or metered vendor keys via `deno task engine:run` / `deno task test:live`) requires explicit owner budget approval first. If the owner already holds a direct vendor key for a provider, use the owner's configured path.
- **Autonomy Mode enforcement (`PRODUCTION.md`):** Check the locked Autonomy Mode at `M0` before calling generative media connectors (`heygen`, `kling`, `minimax`, `bytedance`, `magic-hour`, `openai` image generation). `human_only` blocks gen-AI media connectors; permitted AI-generated assets must be logged in `product/brand/` and labeled per EU AI Act Art. 50.
- **Credential & fixture hygiene:** Vendor keys belong strictly in environment variables (`<PROVIDER>_CREDENTIALS_<FIELD>`) or owner-authorized OAuth sessions. Strip sensitive headers and secrets before saving any recorded fixture.

## Local Submodule Commands (`tools/web-ecosystem/monid`)

Initialize the submodule if not checked out yet, then run Deno verification tasks from inside `tools/web-ecosystem/monid` (when Deno is installed on the workstation):

```bash
GIT_LFS_SKIP_SMUDGE=1 git -c core.longpaths=true submodule update --init --checkout --depth 1 -- tools/web-ecosystem/monid
cd tools/web-ecosystem/monid

deno task check && deno task test                 # Typecheck + zero-network fixture replay tests
deno task catalog providers                       # List available provider definitions
deno task catalog inspect exa#search              # Inspect compiled endpoint contract & rate card
deno task compiler:compile                        # Deterministic RFC-8785 bundle build
deno task version:check                           # Semver/ABI contract surface gate
deno task engine:run 'exa#search' --body '{"query":"web accessibility"}'  # Needs EXA_CREDENTIALS_API_KEY
```

When authoring or editing connectors in `tools/web-ecosystem/monid`, read `README.md` plus the repository's internal guide and `openspec/` design docs inside the submodule, keep hook functions closed-term (no external imports or closures), and verify double `deno task compiler:compile` produces byte-identical output.

## Opt-In Hosted MCP & CLI Setup

`https://mcp.monid.ai/v1` is a remote Streamable HTTP MCP server requiring interactive browser OAuth and paid workspace billing, so it is **not** pre-wired in `.gemini/settings.json`, `.mcp.json`, or `.agents/plugins/`. When the owner explicitly approves hosted Monid usage, connect manually in the target client or run the CLI on demand:

```bash
# Owner-approved Streamable HTTP MCP registration (OAuth in browser)
claude mcp add --transport http monid https://mcp.monid.ai/v1
codex mcp add monid --url https://mcp.monid.ai/v1

# Owner-approved CLI invocation without global install overwrite
npx @monid-ai/cli discover "seo backlink audit"
```

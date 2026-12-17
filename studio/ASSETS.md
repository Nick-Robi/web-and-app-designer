# Asset, Font & Content Licensing Guide (`brand_designer` & `policy_analyst`)

Every image, icon, font, illustration, video, sound, dataset, and code snippet that ships in `product/` needs a recorded source and license. "Free to download" does not mean "free to ship". When in doubt, mark the asset `HOLD` and escalate to `policy_analyst`.

## 1. License policy matrix

| License | Ship in product | Modify | Attribution | Notes |
|---|---|---|---|---|
| CC0 / Public Domain / Unlicense | Yes | Yes | Not required (record anyway) | Verify the uploader actually owned the rights. |
| MIT / Apache-2.0 / BSD / ISC | Yes | Yes | Keep notice in `THIRD_PARTY_NOTICES.md` | Apache-2.0 also requires NOTICE file contents. |
| SIL OFL 1.1 (fonts) | Yes | Yes, but rename if Reserved Font Names exist | Keep license text | Verify RFN removal with `python scripts/l10n_pipeline.py audit-font-rfn`. |
| CC BY 4.0 | Yes | Yes | Visible credit required | Record the exact credit line. |
| CC BY-SA 4.0 | Content only, with care | Yes | Credit plus share-alike | Never in proprietary code; escalate. |
| MPL-2.0 | Yes (unmodified via package manager) | File-level copyleft | Notice | Modified files must stay MPL. |
| GPL / AGPL / LGPL | Escalate | — | — | AGPL network clause applies to SaaS; default `HOLD`. |
| CC BY-NC / ND, "personal use", editorial-only stock | **No** | — | — | Blocked for commercial products. |
| Unknown / no license | **No** | — | — | Treat as all rights reserved. |

## 2. Recommended sources

- **Icons:** Lucide (ISC), Heroicons (MIT), Phosphor (MIT), Material Symbols (Apache-2.0), Tabler (MIT).
- **Fonts:** Google Fonts (OFL/Apache), Fontsource (self-hosted, same licenses), platform system fonts (SF Pro, Roboto, Segoe UI) only through platform APIs.
- **Illustration & photography:** Unsplash and Pexels (custom licenses: no resale of unmodified assets, no implied endorsement), Openverse (filter to commercial plus modification), owner-supplied shoots, and `generate_image` when the `PRODUCTION.md` mode allows it.
- **UI kits & components:** shadcn/ui (MIT), Radix (MIT), Headless UI (MIT), React Aria (Apache-2.0).
- **Data & content:** only first-party data or datasets whose license explicitly permits commercial use.

## 3. Legal & IP guardrails

- Trademarks and logos of other companies appear only under their brand guidelines (e.g. "Sign in with Apple" and Google buttons).
- Do not imitate a competitor's distinctive trade dress or copy their marketing copy.
- People in photos need model releases for commercial use; avoid identifiable people in AI-generated imagery.
- Under EU AI Act Art. 50, AI-generated or AI-manipulated media that could be mistaken for real content is labeled. Platform rules (App Store, Google Play, ad networks) may add disclosure requirements.
- Fonts embedded in apps or PDFs need a license that covers app or embedding use, not just web use.

## 4. Provenance record

Record each asset in `product/brand/licenses.json` (owned by `brand_designer`):

```json
{
  "id": "hero-illustration-01",
  "path": "product/web/public/images/hero.webp",
  "source_url": "https://example.com/original",
  "author": "Name or tool",
  "license": "CC0-1.0",
  "ai_generated": false,
  "modifications": "cropped, recolored to brand palette",
  "retrieved": "2026-12-01",
  "approved_by": "policy_analyst"
}
```

## 5. Asset optimization

- **Raster images:** serve AVIF/WebP with a JPEG fallback, `srcset`/`sizes`, explicit `width`/`height` to prevent CLS, `loading="lazy"` below the fold, and `fetchpriority="high"` for the LCP image.
- **SVG:** run SVGO, keep `viewBox` and `title`/`aria-hidden` semantics, and avoid inline scripts.
- **Fonts:** subset to the launch locales, `font-display: swap`, preload at most 2 critical files, and match fallback metrics with `size-adjust`.
- **Video:** use a `poster` image and `preload="none"` for non-hero media; provide captions (WCAG 1.2.2).
- **Budgets:** enforced by `python scripts/web_quality_pipeline.py audit-budget` (`--image-kb`).

## 6. Pull-request legal note

Any PR that adds a third-party or AI-generated asset includes:
- a table of the assets, sources, and licenses;
- the updated `product/brand/licenses.json` and `THIRD_PARTY_NOTICES.md`;
- a `policy_analyst` review request.

## 7. Escalate to `policy_analyst` / counsel

- Copyleft code in client bundles.
- Stock imagery used in ads or trademarks.
- Logos and app icons, which must be original or bought outright.
- Datasets containing personal data.
- Any license that is jurisdiction-dependent or that the uploader may not own.

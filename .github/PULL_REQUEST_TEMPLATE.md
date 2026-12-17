## Summary

- What changed and why:
- Surfaces affected: web · api · mobile · desktop · packages · studio tooling
- Verification commands run (paste exit codes):

## Quality gates

- [ ] `python scripts/check_repository.py` and `python -m unittest discover -s scripts -p "test_*.py"` pass.
- [ ] `node scripts/comment_rules.ts --staged` passes (no code comments).
- [ ] UI changes: keyboard and screen-reader checked; `python scripts/web_quality_pipeline.py audit-html` / `audit-contrast` pass; screenshots attached (light/dark, mobile/desktop).
- [ ] Performance budgets hold (`python scripts/web_quality_pipeline.py audit-budget`); no new render-blocking third-party scripts.
- [ ] Auth, billing, uploads, webhooks, permissions, or new SDKs: independent `security_engineer` review requested.
- [ ] Personal data or analytics changes: tracking plan updated, consent-gated, no PII; `policy_analyst` notified.
- [ ] Database changes are expand/contract and reversible.

## Third-Party & AI Asset Disclosure (`brand_designer` + `policy_analyst`)

> Required whenever third-party or AI-generated images, icons, fonts, illustrations, video, audio, datasets, or code are added to `product/`.

- [ ] No third-party or AI-generated assets were added or modified *(skip the checklist below if checked)*.
- [ ] Each asset is listed below with its source, author, license (SPDX id or vendor license), and whether it was AI-generated.
- [ ] `product/brand/licenses.json` and `THIRD_PARTY_NOTICES.md` are updated.
- [ ] License obligations are stated (attribution text, no resale, font embedding scope, share-alike or copyleft limits).
- [ ] AI-generated media is labeled where law or a platform requires it (EU AI Act Art. 50, app store policies).
- [ ] `policy_analyst` review logged for any CC BY-SA, copyleft, editorial-only, trademark, or people-depicting asset.

| Asset path | Source URL | Author / tool | License | AI-generated | Obligations |
|---|---|---|---|---|---|
| | | | | | |

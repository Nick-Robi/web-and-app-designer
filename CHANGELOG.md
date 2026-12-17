# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-16

### Added

- **27-role multi-agent studio roster** (`studio/ROSTER.md`, `.gemini/agents/*.md`, `.gemini/commands/*.toml`) across 4 pods supporting `ai_first_autonomous`, `hybrid_ai`, and `human_only` workflows for websites, web apps, PWAs, and native/cross-platform apps (`M0 -> M6`).
- **55 discipline & craft skills** (`.agents/skills/*/SKILL.md`: `27` role skills, `7` core shared workflows, and `21` vendored web/app skills covering WCAG/accessibility, Core Web Vitals, SEO, Cloudflare Workers, Postgres, Stripe, PCI DSS, React Native, iOS HIG, UI craft, and Monid connectors).
- **Zero-dependency Python & Node tooling** (`scripts/check_repository.py`, `studio_orchestrator.py`, `web_quality_pipeline.py`, `l10n_pipeline.py`, `grading_rubric.py`, `model_efficiency.py`, `studio_curator.py`, `skill_scout.py`, `claude_adapter.py`, `wiki_sync.py`, and Node 24 `comment_rules.ts`).
- **GitHub & GitLab wiki sync** (`scripts/wiki_sync.py` supporting `index`, `build-github`, `publish-github`, `build-gitlab`, and `publish-gitlab`).
- **13 pinned companion submodules** strictly outside `product/` under `tools/web-ecosystem/` with full attributions in `THIRD_PARTY_NOTICES.md`.
- **Open-source governance & templates**: Apache License 2.0 (`LICENSE`), `NOTICE`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `.github/ISSUE_TEMPLATE/` forms, and dual GitHub Actions / GitLab CI workflows.

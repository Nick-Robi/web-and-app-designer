from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import check_repository as cr
from scripts import grading_rubric as gr
from scripts import model_efficiency as me
from scripts import skill_routing as sr

SCHEMA_VERSION = "2.0.0"
TOOLKIT_CATALOG_REL = "studio/toolkit_catalog.json"
CODE_WRITING_ROLES = frozenset({
    "frontend_engineer",
    "backend_engineer",
    "native_app_engineer",
    "account_engineer",
    "commerce_engineer",
    "ui_designer",
    "motion_designer",
    "test_automation_engineer",
    "release_engineer",
    "ci_expert",
    "studio_curator",
})


def _is_code_writing_role(role_id: str, rec: Any, oracles: list[str]) -> bool:
    if rec.read_only:
        return False
    return role_id in CODE_WRITING_ROLES or any("comment_rules.ts" in cmd for cmd in oracles)

GIT_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
VALID_VERDICTS = frozenset({"PASS", "FAIL", "HOLD"})
VALID_EFFORT_TIERS = ("Tier 0", "Tier 1", "Tier 2", "Tier 3")

POD_DEFINITIONS: dict[str, dict[str, Any]] = {
    "direction": {
        "label": "Pod 1 · Direction, Orchestration & Curation",
        "roles": (
            "production_orchestrator",
            "web_designer",
            "app_designer",
            "studio_curator",
        ),
    },
    "engineering": {
        "label": "Pod 2 · Product Engineering & Data",
        "roles": (
            "frontend_engineer",
            "backend_engineer",
            "native_app_engineer",
            "account_engineer",
            "commerce_engineer",
            "product_analyst",
        ),
    },
    "design": {
        "label": "Pod 3 · Product Design, Brand & Content",
        "roles": (
            "ux_researcher",
            "ui_designer",
            "brand_designer",
            "content_designer",
            "motion_designer",
            "monetization_designer",
            "localization_lead",
        ),
    },
    "quality_release": {
        "label": "Pod 4 · Security, Quality, Growth & Release",
        "roles": (
            "security_engineer",
            "policy_analyst",
            "growth_strategist",
            "test_automation_engineer",
            "qa_lead",
            "release_engineer",
            "ci_expert",
            "usability_tester_newcomer",
            "usability_tester_chaos_breaker",
            "usability_tester_accessibility",
        ),
    },
}

USABILITY_TESTER_ROLES: tuple[str, ...] = (
    "usability_tester_newcomer",
    "usability_tester_chaos_breaker",
    "usability_tester_accessibility",
)

HEAD_ROLES: tuple[str, ...] = ("web_designer", "app_designer")
ORCHESTRATOR_HEAD_ROLES: tuple[str, ...] = (
    "production_orchestrator",
    "web_designer",
    "app_designer",
    "studio_curator",
)
CROSS_FAMILY_HIGH_STAKES_ROLES = frozenset(
    {
        "qa_lead",
        "security_engineer",
        "policy_analyst",
        "web_designer",
        "app_designer",
        "ui_designer",
        "brand_designer",
        "account_engineer",
        "commerce_engineer",
    }
)
APP_PLATFORMS = frozenset({"ios", "android", "desktop", "cross-platform"})
APP_SIGNALS = (
    "ios",
    "android",
    "mobile app",
    "native app",
    "desktop app",
    "app store",
    "play store",
    "react native",
    "expo",
    "flutter",
    "swiftui",
    "jetpack compose",
    "tauri",
    "electron",
    "testflight",
    "push notification",
)

ROLE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "production_orchestrator": ("orchestrate", "delegate", "route", "wave", "handoff", "coordinate", "multi-agent", "parallel"),
    "web_designer": ("website", "landing page", "marketing site", "web app", "information architecture", "sitemap", "scope", "milestone", "greenlight", "product vision", "m0"),
    "app_designer": ("mobile app", "native app", "desktop app", "ios", "android", "app flow", "onboarding flow", "tab bar", "navigation pattern", "app scope", "app store"),
    "studio_curator": ("skill", "submodule", "model catalog", "curator", "studio update", "refresh skills"),
    "frontend_engineer": ("frontend", "react", "next.js", "vue", "svelte", "astro", "vite", "typescript", "component", "hydration", "bundle", "core web vitals", "lcp", "inp", "cls", "pwa", "service worker", "css", "landing page", "pricing page", "web app", "storefront", "product page", "hydrogen"),
    "backend_engineer": ("backend", "api", "rest", "graphql", "trpc", "database", "postgres", "migration", "queue", "worker", "webhook", "cache", "rate limit", "server", "monid"),
    "native_app_engineer": ("react native", "expo", "flutter", "swift", "swiftui", "kotlin", "jetpack compose", "tauri", "electron", "offline", "deep link", "push notification", "simulator", "emulator"),
    "account_engineer": ("auth", "login", "sign-in", "signup", "passkey", "oauth", "oidc", "session", "billing", "subscription", "stripe", "entitlement", "account deletion"),
    "commerce_engineer": ("e-commerce", "ecommerce", "online store", "online shop", "webshop", "shopfront", "storefront", "shop", "cart", "checkout", "payment", "payments", "shopify", "hydrogen", "medusa", "saleor", "woocommerce", "inventory", "sku", "shipping", "fulfillment", "order", "orders", "refund", "returns", "sales tax", "vat", "marketplace", "stripe connect", "payout", "pci", "apple pay", "google pay", "product catalog"),
    "product_analyst": ("analytics", "tracking plan", "event", "funnel", "retention", "cohort", "a/b test", "experiment", "metric", "dashboard", "kpi"),
    "ux_researcher": ("user research", "interview", "usability study", "persona", "journey map", "task analysis", "heuristic", "survey", "jobs to be done"),
    "ui_designer": ("ui", "design system", "design tokens", "typography", "layout", "component library", "dark mode", "responsive", "grid", "spacing", "figma"),
    "brand_designer": ("brand", "logo", "visual identity", "color palette", "art direction", "illustration", "iconography", "imagery"),
    "content_designer": ("copy", "microcopy", "content strategy", "tone of voice", "ux writing", "error message", "empty state", "cms", "documentation"),
    "motion_designer": ("animation", "motion", "transition", "micro-interaction", "easing", "spring", "prefers-reduced-motion", "lottie", "view transition"),
    "monetization_designer": ("pricing", "paywall", "plan tiers", "free trial", "freemium", "checkout", "upgrade flow", "in-app purchase", "subscription price", "digital goods", "digital downloads"),
    "localization_lead": ("localization", "l10n", "i18n", "translation", "locale", "icu", "rtl", "pseudo-localization", "plural"),
    "security_engineer": ("security", "threat model", "stride", "owasp", "csp", "xss", "csrf", "secret", "pentest", "dependency audit", "supply chain"),
    "policy_analyst": ("privacy", "gdpr", "ccpa", "cookie consent", "terms of service", "app store review", "license", "compliance", "ada", "coppa", "data retention"),
    "growth_strategist": ("seo", "growth", "launch", "app store optimization", "aso", "marketing", "acquisition", "referral", "social preview", "open graph"),
    "test_automation_engineer": ("e2e", "end-to-end", "playwright", "visual regression", "test automation", "flaky", "detox", "maestro", "milestone gate"),
    "qa_lead": ("qa", "bug triage", "test plan", "regression", "release readiness", "severity", "usability report", "acceptance"),
    "release_engineer": ("deploy", "release", "hosting", "vercel", "netlify", "cloudflare", "docker", "infrastructure", "rollback", "feature flag", "app signing", "code signing", "notarization", "auto-update", "store submission", "testflight", "play console"),
    "ci_expert": ("ci", "pipeline", "github actions", "gitlab ci", "build cache", "lint", "workflow"),
    "usability_tester_newcomer": ("usability test", "first-run", "newcomer", "onboarding", "first 5 minutes", "jargon", "confusing"),
    "usability_tester_chaos_breaker": ("usability test", "edge case", "break", "double submit", "back button", "offline mode", "chaos", "exploit"),
    "usability_tester_accessibility": ("usability test", "accessibility", "screen reader", "keyboard only", "voiceover", "talkback", "contrast", "zoom", "wcag"),
}

ROLE_DEFAULT_ORACLES: dict[str, tuple[str, ...]] = {
    "production_orchestrator": ("python scripts/studio_orchestrator.py audit-roster", "python scripts/studio_orchestrator.py audit-pipelines", "python scripts/check_repository.py"),
    "web_designer": ("python scripts/check_repository.py", "python scripts/web_quality_pipeline.py audit-gate", "python scripts/grading_rubric.py anchors --domain web_app_ui"),
    "app_designer": ("python scripts/check_repository.py", "python scripts/web_quality_pipeline.py audit-gate", "python scripts/grading_rubric.py anchors --domain web_app_ui"),
    "studio_curator": ("python scripts/studio_curator.py check", "python scripts/check_repository.py"),
    "frontend_engineer": ("python scripts/web_quality_pipeline.py audit-budget", "python scripts/web_quality_pipeline.py audit-html", "node scripts/comment_rules.ts --staged"),
    "backend_engineer": ("python scripts/check_repository.py", "node scripts/comment_rules.ts --staged"),
    "native_app_engineer": ("python scripts/check_repository.py", "node scripts/comment_rules.ts --staged"),
    "account_engineer": ("python scripts/check_repository.py", "node scripts/comment_rules.ts --staged"),
    "commerce_engineer": ("python scripts/web_quality_pipeline.py audit-html", "node scripts/comment_rules.ts --staged"),
    "product_analyst": ("python scripts/check_repository.py",),
    "ux_researcher": ("python scripts/web_quality_pipeline.py audit-usability",),
    "ui_designer": ("python scripts/web_quality_pipeline.py audit-contrast", "python scripts/web_quality_pipeline.py audit-html"),
    "brand_designer": ("python scripts/web_quality_pipeline.py audit-contrast",),
    "content_designer": ("python scripts/l10n_pipeline.py audit-l10n", "python scripts/web_quality_pipeline.py audit-html"),
    "motion_designer": ("python scripts/web_quality_pipeline.py audit-budget",),
    "monetization_designer": ("python scripts/check_repository.py",),
    "localization_lead": ("python scripts/l10n_pipeline.py audit-l10n", "python scripts/l10n_pipeline.py pseudo-l10n"),
    "security_engineer": ("python scripts/check_repository.py", "python scripts/studio_curator.py check"),
    "policy_analyst": ("python scripts/check_repository.py",),
    "growth_strategist": ("python scripts/web_quality_pipeline.py audit-html", "python scripts/web_quality_pipeline.py audit-manifest"),
    "test_automation_engineer": ("python scripts/web_quality_pipeline.py audit-gate", "python scripts/web_quality_pipeline.py audit-html"),
    "qa_lead": ("python scripts/web_quality_pipeline.py audit-usability", "python scripts/grading_rubric.py anchors", "python scripts/check_repository.py"),
    "release_engineer": ("python scripts/web_quality_pipeline.py audit-budget", "python scripts/web_quality_pipeline.py audit-manifest"),
    "ci_expert": ("python scripts/check_repository.py", "python scripts/studio_curator.py check"),
    "usability_tester_newcomer": ("python scripts/web_quality_pipeline.py audit-usability",),
    "usability_tester_chaos_breaker": ("python scripts/web_quality_pipeline.py audit-usability",),
    "usability_tester_accessibility": ("python scripts/web_quality_pipeline.py audit-usability", "python scripts/web_quality_pipeline.py audit-contrast"),
}

ROLE_GRADING_DOMAIN: dict[str, str] = {
    "web_designer": "web_app_ui",
    "app_designer": "web_app_ui",
    "ui_designer": "web_app_ui",
    "brand_designer": "web_app_ui",
    "motion_designer": "web_app_ui",
    "frontend_engineer": "web_app_ui",
    "native_app_engineer": "web_app_ui",
    "ux_researcher": "web_app_ui",
    "usability_tester_newcomer": "web_app_ui",
    "usability_tester_chaos_breaker": "web_app_ui",
    "usability_tester_accessibility": "web_app_ui",
    "content_designer": "writing_narrative_spec",
    "localization_lead": "writing_narrative_spec",
    "policy_analyst": "writing_narrative_spec",
    "growth_strategist": "writing_narrative_spec",
    "monetization_designer": "writing_narrative_spec",
}

GRADING_REQUIRED_ROLES = frozenset(
    {
        "web_designer",
        "app_designer",
        "ui_designer",
        "brand_designer",
        "motion_designer",
        "frontend_engineer",
        "native_app_engineer",
    }
)

WEB_UI_ARTIFACT_EXTENSIONS = frozenset(
    {
        ".tsx",
        ".jsx",
        ".vue",
        ".svelte",
        ".astro",
        ".html",
        ".css",
        ".scss",
        ".svg",
    }
)

EXCLUDED_HARNESS_GLOBAL_SKILLS = frozenset(
    {
        "swarm",
        "swarm_monitor",
        "swarm_pane",
        "swarm_narrator",
        "conversations",
        "migrate-workflows",
        "plugin",
        "run-workflow",
        "ui-plugin-navigation",
        "agy-customizations",
        "antigravity-guide",
        "compact-window",
    }
)

PERSONAL_PATH_SCRUB_RE = re.compile(
    r"(?:[A-Za-z]:\\(?:Users|T3Projects|T3Worktrees)[^\s\"'`]+|/(?:Users|home)/[^\s\"'`]+)"
)

LOCAL_PRECEDENCE_RULE = "Local .agents/skills/<name> always overrides same-named global skills"

GAME_CORE_GLOBAL_SKILLS = frozenset({
    "image-to-sculpt",
    "meshoptimizer",
    "geometry-script",
    "gamedev-pipeline-router",
    "deep-research",
    "gemini-frontend-design",
})

PRIORITY_GLOBAL_SKILLS = frozenset({
    "blender-asset-qa",
    "blender-workflow-recipes",
    "blender-character-rigging",
    "blender-retopology-uv",
    "blender-texture-baking",
    "blender-export-pipelines",
    "blender-hardsurface-modeling",
    "blender-sculpting",
    "blender-pbr-materials",
    "blender-texturing",
    "blender-game-optimization",
    "blender-stylized-npr",
    "blender-geometry-nodes",
    "image-to-sculpt",
    "meshoptimizer",
    "geometry-script",
    "gamedev-pipeline-router",
    "deep-research",
    "gemini-frontend-design",
})

WEB_EXCLUDED_GLOBAL_PREFIXES = (
    "blender-",
    "scenario-",
    "godot-",
    "unity-",
    "unreal-",
    "roblox-",
    "threejs-",
    "phaser-",
    "pixijs-",
    "gamefactory-",
    "gamedev-",
    "awesome-gamedev",
    "playtester-",
)

WEB_EXCLUDED_GLOBAL_NAMES = frozenset({
    "scenario",
    "image-to-sculpt",
    "meshoptimizer",
    "geometry-script",
    "bevy-ecs",
    "defold-core",
    "ebitengine-game",
    "love2d-core",
    "pygame-core",
    "shader-programming",
    "glsl-shader-toolkit",
    "audio-design",
    "camera-systems",
    "card-game",
    "create-game-assets",
    "create-vfx-effects",
    "dialogue-systems",
    "fps-shooter",
    "game-ai",
    "game-cg-director",
    "game-data-architecture",
    "game-design",
    "game-docs",
    "game-feel",
    "game-jam",
    "game-ui-ux",
    "input-systems",
    "itch-publish",
    "level-design",
    "performance-optimization",
    "physics-tuning",
    "platformer",
    "procedural-gen",
    "prototype-fast",
    "puzzle",
    "roguelike",
    "rpg",
    "save-systems",
    "steam-publish",
    "survival-crafting",
    "tower-defense",
    "visual-novel",
    "web-threejs-vite-game",
    "ai-behavior-trees-utility-ai",
    "2d-art-animation-specialist",
    "3d-model-design",
    "3d-rigging-animation",
    "account-engineer",
    "ai-pipeline-artist",
    "art-director",
    "asset-scraper",
    "audio-director",
    "autonomous-qa-engineer",
    "character-artist",
    "ci-expert",
    "cinematics-trailer-director",
    "economy-designer",
    "engine-harness-engineer",
    "environment-artist",
    "game-director",
    "game-programmer",
    "gameplay-ai-pcg-engineer",
    "gameplay-animator",
    "hunyuan3d-specialist",
    "level-designer",
    "localization-lead",
    "narrative-designer",
    "netcode-backend-engineer",
    "policy-analyst",
    "production-orchestrator",
    "publishing-strategist",
    "qa-lead",
    "release-engineer",
    "security-engineer",
    "studio-curator",
    "systems-designer",
    "technical-animator",
    "technical-artist",
    "telemetry-analyst",
    "ui-designer",
    "ux-researcher",
    "vfx-artist",
    "voice-director",
    "vork-specialist",
})

ADVISORY_GLOBAL_TOOLKITS: tuple[dict[str, Any], ...] = (
    {"name": "blender-asset-qa", "category": "global_3d_qa", "description": "Mandatory Blender 5.3 geometry, normal, z-fighting, floating-part, UV, skinning, and multi-angle review sheet QA gate with Market-Calibrated Grading.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "blender-workflow-recipes", "category": "global_3d_workflow", "description": "End-to-end Blender 5.3 playbooks chaining modeling, retopo, baking, rigging, and QA gates.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "blender-character-rigging", "category": "global_3d_rigging", "description": "Blender 5.3 Rigify metarig fit/generate, skinning, deformation stress poses, and game export skeletons.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "blender-retopology-uv", "category": "global_3d_retopo_uv", "description": "Blender 5.3 quad retopology, seam unwrapping, pixel-margin UV packing, and texel density calibration.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "blender-texture-baking", "category": "global_3d_baking", "description": "Blender 5.3 Cycles high-to-low normal, AO, curvature, base color, roughness, and ORM channel baking.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "blender-export-pipelines", "category": "global_3d_export", "description": "Verified Blender 5.3 GLB/FBX/USD export presets for Godot 4, Unity 6, Unreal Engine 5, and Web Three.js.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "blender-hardsurface-modeling", "category": "global_3d_modeling", "description": "Blender 5.3 hard-surface and prop modeling with non-destructive modifier stacks and weighted normals.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "blender-sculpting", "category": "global_3d_sculpt", "description": "Blender 5.3 organic sculpting, voxel remesh, multires, and sculpt-to-game handoff.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "blender-pbr-materials", "category": "global_3d_materials", "description": "Blender 5.3 PBR metal/roughness materials, ORM channel packing, and AgX/Khronos color management.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "blender-texturing", "category": "global_3d_materials", "description": "Blender 5.3 smart-material wear/grime layers, decals, trim sheets, and game texture baking.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "blender-game-optimization", "category": "global_3d_optimization", "description": "Real-time triangle/material/bone budgets, LOD chains, atlasing, and collision proxies in Blender 5.3.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "blender-stylized-npr", "category": "global_3d_materials", "description": "Blender 5.3 cel/toon shading, custom anime face normals, and inverted-hull outlines.", "domains": ["stylized_3d_character"]},
    {"name": "blender-geometry-nodes", "category": "global_3d_procedural", "description": "Blender 5.3 Geometry Nodes fields, scattering, procedural assets, and modifier tools.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "image-to-sculpt", "category": "global_3d_sculpt", "description": "Single-image watertight 3D sculpt reconstruction measured against normals, depth, and silhouettes with Blender replay.", "domains": ["realistic_3d_humanoid", "stylized_3d_character"]},
    {"name": "meshoptimizer", "category": "global_3d_optimization", "description": "Native gltfpack CLI mesh simplification, vertex cache optimization, quantization, and KTX2/WebP compression.", "domains": ["realistic_3d_humanoid", "stylized_3d_character", "engineering_code"]},
    {"name": "deep-research", "category": "global_research", "description": "Evidence-backed primary-source research gate for validating novel pipelines and redesigning <5.0/10 DISCARD methods.", "domains": ["realistic_3d_humanoid", "stylized_3d_character", "web_app_ui", "engineering_code", "writing_narrative_spec"]},
    {"name": "gemini-frontend-design", "category": "global_ui_design", "description": "Custom SaaS/workspace web UI design system and typography craft.", "domains": ["web_app_ui"]},
    {"name": "gamedev-pipeline-router", "category": "global_gamedev_routing", "description": "Cross-engine game development skill routing across Godot, Unity, Unreal, Three.js, and Blender pipelines.", "domains": ["realistic_3d_humanoid", "stylized_3d_character", "engineering_code"]},
)
PORTABLE_GLOBAL_TOOLKITS = ADVISORY_GLOBAL_TOOLKITS

ASSET_LEGAL_TRIGGERS = ("stock photo", "font license", "icon set", "third-party", "open source license", "scrape", "ai image", "generated image", "illustration license", "trademark")
SECURITY_TRIGGERS = ("auth", "login", "account", "password", "passkey", "payment", "billing", "webhook", "api key", "secret", "access token", "refresh token", "auth token", "jwt", "mcp", "pii", "upload", "server", "checkout", "cart", "refund", "refunds", "payout", "payouts", "pci", "card data", "apple pay", "google pay", "stripe", "storefront", "shopfront", "online store", "marketplace")
OWNER_ESCALATION_TRIGGERS = ("budget", "pricing", "monetization", "public launch", "store submission", "app store release", "commercial license", "enterprise license", "contract", "legal sign-off", "target market", "cut order", "domain purchase")
DEEP_RESEARCH_TRIGGERS = ("orchestration prompt", "best prompt", "research", "benchmark", "new framework", "compare", "evaluate", "calibrate", "novel", "architecture", "state of the art", "2026")
STUDIO_META_TRIGGERS = ("studio-updates", "update studio", "refresh skills", "submodule", "model catalog", "curator", ".gemini/", ".agents/skills", "wiki/")
COMMERCE_POLICY_TRIGGERS = ("e-commerce", "ecommerce", "online store", "online shop", "webshop", "shopfront", "storefront", "checkout", "cart", "refund", "refunds", "returns", "withdrawal", "sales tax", "vat", "marketplace", "payout", "payouts", "digital goods", "digital downloads", "shipping")
USABILITY_PANEL_TRIGGERS = ("full usability", "usability panel", "all usability testers", "all testers", "3 usability testers", "three usability testers", "usability test the app", "usability test the site")

OVERLAP_CLUSTER_SPECS: tuple[dict[str, Any], ...] = (
    {
        "cluster_id": "frontend_direction_overlap",
        "skills": ("design-taste-frontend", "gemini-frontend-design", "impeccable"),
        "canonical_precedence": "Stage 1 surface split: marketing/persuade/storefront -> design-taste-frontend; SaaS/workspace/custom app -> gemini-frontend-design + impeccable (shape/operate/craft-floor only). NEVER run both design-taste-frontend and gemini-frontend-design on the same screen.",
    },
    {
        "cluster_id": "motion_microcraft_overlap",
        "skills": ("emil-design-eng", "make-interfaces-feel-better"),
        "canonical_precedence": "Stage 3 non-overlapping split: emil-design-eng owns motion physics, frequency matrix, springs, and break-ui; make-interfaces-feel-better owns static surface micro-craft (concentric radii, optical alignment, layered shadows, tabular-nums). Standardize button :active press scale to scale(0.96) (acceptable band 0.96-0.97).",
    },
    {
        "cluster_id": "web_critique_overlap",
        "skills": ("unslop-anything", "web-design-guidelines", "impeccable"),
        "canonical_precedence": "Stage 4 anti-slop & code guidelines: unslop-anything (scripts/detect.js --json --fail-on noticeable) is the single static anti-slop detector; web-design-guidelines handles 17-category HTML/CSS/form/focus/i18n checks; impeccable refinement verbs fire only on-demand for targeted defects. Stage 6 grading is owned by scripts/grading_rubric.py.",
    },
    {
        "cluster_id": "web_perf_overlap",
        "skills": ("web-quality-audit", "web-perf", "core-web-vitals", "accessibility", "seo"),
        "canonical_precedence": "Stage 5 automated quality oracles: web-quality-audit + scripts/web_quality_pipeline.py is the single umbrella audit; load web-perf, core-web-vitals, accessibility, or seo strictly on-demand to remediate failing pillars (skip seo on authenticated apps).",
    },
)

def _motion_stage(deep_research_gate_triggers: list[str]) -> dict[str, Any]:
    return {
        "stage_id": "stage_3_motion_and_tactile_craft",
        "owner_role": "motion_designer",
        "primary_skills": ["motion-designer", "emil-design-eng", "make-interfaces-feel-better"],
        "on_demand_skills": ["ui-designer"],
        "excluded_redundant_skills": ["design-taste-frontend", "gemini-frontend-design"],
        "mcp_servers": ["playwright"],
        "oracle_commands": ["python scripts/web_quality_pipeline.py audit-budget <dist>"],
        "independent_reviewer": "frontend_engineer",
        "grading_domain": "web_app_ui",
        "hard_cap_defects": ["layout_overflow_or_clipping", "cwv_budget_fail"],
        "deep_research_gate_triggers": deep_research_gate_triggers,
    }


PIPELINE_DEFINITIONS: dict[str, dict[str, Any]] = {
    "web-marketing": {
        "description": "6-stage non-redundant pipeline for public marketing websites, landing pages, and storefronts.",
        "head_role": "web_designer",
        "stages": [
            {
                "stage_id": "stage_1_direction_and_ia",
                "owner_role": "web_designer",
                "primary_skills": ["web-designer", "design-taste-frontend", "brand-designer", "ui-designer"],
                "on_demand_skills": ["deep-research"],
                "excluded_redundant_skills": ["gemini-frontend-design", "mobile-ios-design", "react-native-architecture"],
                "mcp_servers": ["playwright"],
                "oracle_commands": ["python scripts/web_quality_pipeline.py audit-contrast --tokens <tokens.json>"],
                "independent_reviewer": "qa_lead",
                "grading_domain": "web_app_ui",
                "hard_cap_defects": ["generic_ai_slop_template", "a11y_blocker_wcag_fail"],
                "deep_research_gate_triggers": ["Novel design system or stack choice", "Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_2_engineering_build",
                "owner_role": "frontend_engineer",
                "primary_skills": ["frontend-engineer", "web-app-stack"],
                "on_demand_skills": ["nodejs-backend-patterns", "supabase-postgres-best-practices", "app-data-architecture"],
                "excluded_redundant_skills": ["impeccable", "unslop-anything"],
                "mcp_servers": ["playwright"],
                "oracle_commands": ["node scripts/comment_rules.ts --staged"],
                "independent_reviewer": "ui_designer",
                "grading_domain": "engineering_code",
                "hard_cap_defects": ["broken_build_or_tests", "tautological_or_fake_tests"],
                "deep_research_gate_triggers": ["Framework migration or novel SSR/edge architecture", "Score < 5.0/10 DISCARD"],
            },
            _motion_stage(["Novel View Transitions or WebGL interaction", "Score < 5.0/10 DISCARD"]),
            {
                "stage_id": "stage_4_anti_slop_and_code_guidelines",
                "owner_role": "ui_designer",
                "primary_skills": ["unslop-anything", "web-design-guidelines", "content-designer"],
                "on_demand_skills": ["impeccable"],
                "excluded_redundant_skills": ["gemini-frontend-design"],
                "mcp_servers": ["playwright"],
                "oracle_commands": ["node .agents/skills/unslop-anything/scripts/detect.js <dir> --json --fail-on noticeable"],
                "independent_reviewer": "usability_tester_accessibility",
                "grading_domain": "web_app_ui",
                "hard_cap_defects": ["generic_ai_slop_template", "layout_overflow_or_clipping"],
                "deep_research_gate_triggers": ["Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_5_automated_quality_oracles",
                "owner_role": "test_automation_engineer",
                "primary_skills": ["web-quality-audit", "webapp-testing"],
                "on_demand_skills": ["web-perf", "core-web-vitals", "accessibility", "seo"],
                "excluded_redundant_skills": [],
                "mcp_servers": ["playwright", "chrome_devtools"],
                "oracle_commands": [
                    "python scripts/web_quality_pipeline.py audit-html <dist>",
                    "python scripts/web_quality_pipeline.py audit-budget <dist>",
                    "python scripts/web_quality_pipeline.py audit-manifest <manifest.json>",
                ],
                "independent_reviewer": "qa_lead",
                "grading_domain": "web_app_ui",
                "hard_cap_defects": ["a11y_blocker_wcag_fail", "broken_responsive_viewport", "cwv_budget_fail", "unverified_render"],
                "deep_research_gate_triggers": ["Persistent CWV/Lighthouse failures", "Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_6_independent_adversarial_grading",
                "owner_role": "qa_lead",
                "primary_skills": ["qa-lead"],
                "on_demand_skills": ["usability-tester-newcomer", "usability-tester-chaos-breaker", "usability-tester-accessibility"],
                "excluded_redundant_skills": [],
                "mcp_servers": ["playwright"],
                "oracle_commands": [
                    "python scripts/web_quality_pipeline.py audit-usability <report.json> --require-grading --pass-threshold 8.5",
                    "python scripts/web_quality_pipeline.py audit-gate <gate.json> --pass-threshold 8.5",
                    "python scripts/studio_orchestrator.py validate-handoff <handoff.json> --require-pass --require-grading --pass-threshold 8.5",
                    "python scripts/grading_rubric.py evaluate <grade.json> --pass-threshold 8.5 --require-cross-family",
                ],
                "independent_reviewer": "web_designer",
                "grading_domain": "web_app_ui",
                "hard_cap_defects": ["layout_overflow_or_clipping", "broken_responsive_viewport", "broken_core_user_flow", "a11y_blocker_wcag_fail", "unverified_render", "generic_ai_slop_template"],
                "deep_research_gate_triggers": ["Mandatory on any < 5.0/10 DISCARD verdict"],
            },
        ],
    },
    "web-app": {
        "description": "6-stage non-redundant pipeline for authenticated SaaS, workspaces, dashboards, and custom web apps.",
        "head_role": "web_designer",
        "stages": [
            {
                "stage_id": "stage_1_direction_and_ia",
                "owner_role": "web_designer",
                "primary_skills": ["web-designer", "gemini-frontend-design", "impeccable", "ui-designer"],
                "on_demand_skills": ["deep-research", "brand-designer"],
                "excluded_redundant_skills": ["design-taste-frontend", "seo", "mobile-ios-design", "react-native-architecture"],
                "mcp_servers": ["playwright"],
                "oracle_commands": ["python scripts/web_quality_pipeline.py audit-contrast --tokens <tokens.json>"],
                "independent_reviewer": "qa_lead",
                "grading_domain": "web_app_ui",
                "hard_cap_defects": ["generic_ai_slop_template", "missing_error_empty_loading_states"],
                "deep_research_gate_triggers": ["Novel workflow or IA paradigm", "Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_2_engineering_build",
                "owner_role": "frontend_engineer",
                "primary_skills": ["frontend-engineer", "web-app-stack", "app-data-architecture"],
                "on_demand_skills": ["nodejs-backend-patterns", "supabase-postgres-best-practices"],
                "excluded_redundant_skills": ["impeccable", "unslop-anything"],
                "mcp_servers": ["playwright"],
                "oracle_commands": ["node scripts/comment_rules.ts --staged"],
                "independent_reviewer": "backend_engineer",
                "grading_domain": "engineering_code",
                "hard_cap_defects": ["broken_build_or_tests", "broken_invariant_or_security_vuln"],
                "deep_research_gate_triggers": ["State/sync architecture selection", "Score < 5.0/10 DISCARD"],
            },
            _motion_stage(["Score < 5.0/10 DISCARD"]),
            {
                "stage_id": "stage_4_anti_slop_and_code_guidelines",
                "owner_role": "ui_designer",
                "primary_skills": ["unslop-anything", "web-design-guidelines", "content-designer"],
                "on_demand_skills": ["impeccable"],
                "excluded_redundant_skills": ["design-taste-frontend", "seo"],
                "mcp_servers": ["playwright"],
                "oracle_commands": ["node .agents/skills/unslop-anything/scripts/detect.js <dir> --json --fail-on noticeable"],
                "independent_reviewer": "usability_tester_accessibility",
                "grading_domain": "web_app_ui",
                "hard_cap_defects": ["generic_ai_slop_template", "missing_error_empty_loading_states"],
                "deep_research_gate_triggers": ["Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_5_automated_quality_oracles",
                "owner_role": "test_automation_engineer",
                "primary_skills": ["web-quality-audit", "webapp-testing"],
                "on_demand_skills": ["web-perf", "core-web-vitals", "accessibility"],
                "excluded_redundant_skills": ["seo"],
                "mcp_servers": ["playwright", "chrome_devtools"],
                "oracle_commands": [
                    "python scripts/web_quality_pipeline.py audit-html <dist> --no-seo",
                    "python scripts/web_quality_pipeline.py audit-budget <dist>",
                ],
                "independent_reviewer": "qa_lead",
                "grading_domain": "web_app_ui",
                "hard_cap_defects": ["a11y_blocker_wcag_fail", "broken_core_user_flow", "broken_responsive_viewport", "unverified_render"],
                "deep_research_gate_triggers": ["Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_6_independent_adversarial_grading",
                "owner_role": "qa_lead",
                "primary_skills": ["qa-lead"],
                "on_demand_skills": ["usability-tester-newcomer", "usability-tester-chaos-breaker", "usability-tester-accessibility"],
                "excluded_redundant_skills": ["seo"],
                "mcp_servers": ["playwright"],
                "oracle_commands": [
                    "python scripts/web_quality_pipeline.py audit-usability <report.json> --require-grading --pass-threshold 8.5",
                    "python scripts/web_quality_pipeline.py audit-gate <gate.json> --pass-threshold 8.5",
                    "python scripts/studio_orchestrator.py validate-handoff <handoff.json> --require-pass --require-grading --pass-threshold 8.5",
                    "python scripts/grading_rubric.py evaluate <grade.json> --pass-threshold 8.5 --require-cross-family",
                ],
                "independent_reviewer": "web_designer",
                "grading_domain": "web_app_ui",
                "hard_cap_defects": ["layout_overflow_or_clipping", "broken_responsive_viewport", "broken_core_user_flow", "a11y_blocker_wcag_fail", "unverified_render"],
                "deep_research_gate_triggers": ["Mandatory on any < 5.0/10 DISCARD verdict"],
            },
        ],
    },
    "native-app": {
        "description": "Non-redundant pipeline for iOS, Android, React Native/Expo, Flutter, and desktop apps.",
        "head_role": "app_designer",
        "stages": [
            {
                "stage_id": "stage_1_app_direction_and_navigation",
                "owner_role": "app_designer",
                "primary_skills": ["app-designer", "mobile-ios-design", "ui-designer"],
                "on_demand_skills": ["deep-research", "brand-designer"],
                "excluded_redundant_skills": ["design-taste-frontend", "seo", "web-quality-audit"],
                "mcp_servers": ["mobile"],
                "oracle_commands": ["python scripts/web_quality_pipeline.py audit-contrast --tokens <tokens.json>"],
                "independent_reviewer": "qa_lead",
                "grading_domain": "web_app_ui",
                "hard_cap_defects": ["broken_core_user_flow", "a11y_blocker_wcag_fail"],
                "deep_research_gate_triggers": ["Platform HIG/Material 3 architecture choice", "Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_2_native_engineering_build",
                "owner_role": "native_app_engineer",
                "primary_skills": ["native-app-engineer", "react-native-architecture", "app-data-architecture"],
                "on_demand_skills": ["mobile-ios-design", "nodejs-backend-patterns"],
                "excluded_redundant_skills": ["design-taste-frontend", "seo"],
                "mcp_servers": ["mobile"],
                "oracle_commands": ["node scripts/comment_rules.ts --staged"],
                "independent_reviewer": "app_designer",
                "grading_domain": "engineering_code",
                "hard_cap_defects": ["broken_build_or_tests", "broken_invariant_or_security_vuln"],
                "deep_research_gate_triggers": ["Offline sync / native bridge selection", "Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_3_tactile_craft_and_anti_slop",
                "owner_role": "motion_designer",
                "primary_skills": ["emil-design-eng", "make-interfaces-feel-better", "unslop-anything"],
                "on_demand_skills": ["impeccable"],
                "excluded_redundant_skills": ["design-taste-frontend", "seo"],
                "mcp_servers": ["mobile"],
                "oracle_commands": ["node .agents/skills/unslop-anything/scripts/detect.js <dir> --json --fail-on noticeable"],
                "independent_reviewer": "usability_tester_accessibility",
                "grading_domain": "web_app_ui",
                "hard_cap_defects": ["layout_overflow_or_clipping", "generic_ai_slop_template"],
                "deep_research_gate_triggers": ["Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_4_device_e2e_and_grading",
                "owner_role": "qa_lead",
                "primary_skills": ["qa-lead", "test-automation-engineer"],
                "on_demand_skills": ["accessibility", "usability-tester-accessibility", "usability-tester-chaos-breaker"],
                "excluded_redundant_skills": ["seo"],
                "mcp_servers": ["mobile", "playwright"],
                "oracle_commands": [
                    "python scripts/web_quality_pipeline.py audit-usability <report.json> --require-grading --pass-threshold 8.5",
                    "python scripts/web_quality_pipeline.py audit-gate <gate.json> --pass-threshold 8.5",
                    "python scripts/studio_orchestrator.py validate-handoff <handoff.json> --require-pass --require-grading --pass-threshold 8.5",
                    "python scripts/grading_rubric.py evaluate <grade.json> --pass-threshold 8.5 --require-cross-family",
                ],
                "independent_reviewer": "app_designer",
                "grading_domain": "web_app_ui",
                "hard_cap_defects": ["broken_core_user_flow", "a11y_blocker_wcag_fail", "unverified_render"],
                "deep_research_gate_triggers": ["Mandatory on any < 5.0/10 DISCARD verdict"],
            },
        ],
    },
    "commerce-account": {
        "description": "High-assurance pipeline for authentication, billing, subscriptions, checkout, and PCI-scoped commerce.",
        "head_role": "web_designer",
        "stages": [
            {
                "stage_id": "stage_1_data_and_pricing_contract",
                "owner_role": "backend_engineer",
                "primary_skills": ["backend-engineer", "app-data-architecture", "supabase-postgres-best-practices"],
                "on_demand_skills": ["monetization-designer"],
                "excluded_redundant_skills": ["design-taste-frontend", "impeccable"],
                "mcp_servers": [],
                "oracle_commands": ["python scripts/check_repository.py"],
                "independent_reviewer": "account_engineer",
                "grading_domain": "engineering_code",
                "hard_cap_defects": ["broken_invariant_or_security_vuln", "critical_contract_violation"],
                "deep_research_gate_triggers": ["Payment/tax/entitlement ledger architecture", "Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_2_auth_billing_and_checkout_build",
                "owner_role": "commerce_engineer",
                "primary_skills": ["commerce-engineer", "account-engineer", "stripe-best-practices", "pci-compliance"],
                "on_demand_skills": ["nodejs-backend-patterns"],
                "excluded_redundant_skills": ["design-taste-frontend"],
                "mcp_servers": ["playwright"],
                "oracle_commands": ["node scripts/comment_rules.ts --staged"],
                "independent_reviewer": "security_engineer",
                "grading_domain": "engineering_code",
                "hard_cap_defects": ["broken_build_or_tests", "broken_invariant_or_security_vuln"],
                "deep_research_gate_triggers": ["PCI DSS v4.0.1 / SCA / webhook idempotency verification", "Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_3_security_policy_and_grading",
                "owner_role": "security_engineer",
                "primary_skills": ["security-engineer", "policy-analyst"],
                "on_demand_skills": ["qa-lead"],
                "excluded_redundant_skills": [],
                "mcp_servers": [],
                "oracle_commands": [
                    "python scripts/check_repository.py",
                    "python scripts/grading_rubric.py evaluate <grade.json> --require-cross-family",
                ],
                "independent_reviewer": "qa_lead",
                "grading_domain": "engineering_code",
                "hard_cap_defects": ["broken_invariant_or_security_vuln", "tautological_or_fake_tests"],
                "deep_research_gate_triggers": ["Regulatory compliance check", "Mandatory on any < 5.0/10 DISCARD verdict"],
            },
        ],
    },
    "content-l10n": {
        "description": "Non-redundant pipeline for UX copy, structured content models, ICU/MF2 localization, and RTL/pseudo-l10n.",
        "head_role": "web_designer",
        "stages": [
            {
                "stage_id": "stage_1_content_and_voice",
                "owner_role": "content_designer",
                "primary_skills": ["content-designer", "unslop-anything"],
                "on_demand_skills": ["ux-researcher"],
                "excluded_redundant_skills": ["design-taste-frontend", "impeccable"],
                "mcp_servers": [],
                "oracle_commands": ["python scripts/web_quality_pipeline.py audit-html <dist>"],
                "independent_reviewer": "ux_researcher",
                "grading_domain": "writing_narrative_spec",
                "hard_cap_defects": ["ai_cliche_filler", "non_actionable_vagueness"],
                "deep_research_gate_triggers": ["Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_2_localization_and_pseudo_l10n",
                "owner_role": "localization_lead",
                "primary_skills": ["localization-lead"],
                "on_demand_skills": ["accessibility"],
                "excluded_redundant_skills": [],
                "mcp_servers": [],
                "oracle_commands": [
                    "python scripts/l10n_pipeline.py audit-l10n <base.json> <target.json>",
                    "python scripts/l10n_pipeline.py pseudo-l10n <base.json>",
                ],
                "independent_reviewer": "content_designer",
                "grading_domain": "writing_narrative_spec",
                "hard_cap_defects": ["critical_contract_violation", "canon_contradiction"],
                "deep_research_gate_triggers": ["Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_3_independent_grading",
                "owner_role": "qa_lead",
                "primary_skills": ["qa-lead"],
                "on_demand_skills": ["policy-analyst"],
                "excluded_redundant_skills": [],
                "mcp_servers": [],
                "oracle_commands": ["python scripts/grading_rubric.py evaluate <grade.json>"],
                "independent_reviewer": "web_designer",
                "grading_domain": "writing_narrative_spec",
                "hard_cap_defects": ["canon_contradiction", "ai_cliche_filler"],
                "deep_research_gate_triggers": ["Mandatory on any < 5.0/10 DISCARD verdict"],
            },
        ],
    },
    "security-release": {
        "description": "Non-redundant pipeline for threat modeling, legal/store compliance, CI hardening, and release verification.",
        "head_role": "web_designer",
        "stages": [
            {
                "stage_id": "stage_1_security_and_policy_review",
                "owner_role": "security_engineer",
                "primary_skills": ["security-engineer", "policy-analyst"],
                "on_demand_skills": ["pci-compliance"],
                "excluded_redundant_skills": [],
                "mcp_servers": [],
                "oracle_commands": ["python scripts/check_repository.py", "python scripts/studio_curator.py check"],
                "independent_reviewer": "policy_analyst",
                "grading_domain": "engineering_code",
                "hard_cap_defects": ["broken_invariant_or_security_vuln", "critical_contract_violation"],
                "deep_research_gate_triggers": ["Zero-day/CVE or store policy shift", "Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_2_ci_and_release_readiness",
                "owner_role": "release_engineer",
                "primary_skills": ["release-engineer", "ci-expert"],
                "on_demand_skills": ["growth-strategist"],
                "excluded_redundant_skills": [],
                "mcp_servers": [],
                "oracle_commands": [
                    "python scripts/web_quality_pipeline.py audit-budget <dist>",
                    "python scripts/web_quality_pipeline.py audit-manifest <manifest.json>",
                    "python scripts/check_repository.py",
                ],
                "independent_reviewer": "ci_expert",
                "grading_domain": "engineering_code",
                "hard_cap_defects": ["broken_build_or_tests", "broken_invariant_or_security_vuln"],
                "deep_research_gate_triggers": ["Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_3_release_grading_gate",
                "owner_role": "qa_lead",
                "primary_skills": ["qa-lead"],
                "on_demand_skills": [],
                "excluded_redundant_skills": [],
                "mcp_servers": [],
                "oracle_commands": [
                    "python scripts/web_quality_pipeline.py audit-gate <gate.json>",
                    "python scripts/grading_rubric.py evaluate <grade.json> --require-cross-family",
                ],
                "independent_reviewer": "security_engineer",
                "grading_domain": "engineering_code",
                "hard_cap_defects": ["broken_build_or_tests", "unverified_evidence"],
                "deep_research_gate_triggers": ["Mandatory on any < 5.0/10 DISCARD verdict"],
            },
        ],
    },
    "studio-maintenance": {
        "description": "Studio governance pipeline outside product/: curator freshness, skill scouting, adaptive model catalog, wiki sync.",
        "head_role": "studio_curator",
        "stages": [
            {
                "stage_id": "stage_1_ecosystem_audit_and_scout",
                "owner_role": "studio_curator",
                "primary_skills": ["studio-curator", "skill-scout", "deep-research"],
                "on_demand_skills": ["skill-creator", "mcp-builder"],
                "excluded_redundant_skills": [],
                "mcp_servers": [],
                "oracle_commands": [
                    "python scripts/studio_curator.py check",
                    "python scripts/studio_orchestrator.py audit-pipelines --format json",
                ],
                "independent_reviewer": "security_engineer",
                "grading_domain": "engineering_code",
                "hard_cap_defects": ["broken_build_or_tests", "broken_invariant_or_security_vuln"],
                "deep_research_gate_triggers": ["Before adopting new upstream skills/MCPs", "Score < 5.0/10 DISCARD"],
            },
            {
                "stage_id": "stage_2_governance_sync_and_verification",
                "owner_role": "studio_curator",
                "primary_skills": ["studio-curator", "skill-creator"],
                "on_demand_skills": ["ci-expert"],
                "excluded_redundant_skills": [],
                "mcp_servers": [],
                "oracle_commands": [
                    "python scripts/check_repository.py",
                    "python scripts/model_efficiency.py audit",
                    "python scripts/model_efficiency.py sync-agents --check",
                    "python scripts/wiki_sync.py index --check",
                ],
                "independent_reviewer": "ci_expert",
                "grading_domain": "engineering_code",
                "hard_cap_defects": ["broken_build_or_tests", "tautological_or_fake_tests"],
                "deep_research_gate_triggers": ["Mandatory on any < 5.0/10 DISCARD verdict"],
            },
        ],
    },
}

VALID_PIPELINES = tuple(PIPELINE_DEFINITIONS.keys())


def head_role_for(platform: str | None, prompt_lower: str) -> str:
    if platform in APP_PLATFORMS:
        return "app_designer"
    if platform == "web":
        return "web_designer"
    return "app_designer" if any(re.search(rf"\b{re.escape(tok)}\b", prompt_lower) for tok in APP_SIGNALS) else "web_designer"


@dataclass(frozen=True)
class AgentRecord:
    role_id: str
    description: str
    pod_id: str
    pod_label: str
    model: str
    capability_tier: str
    fallback_model: str
    thinking_level: str
    swarm_alternatives: dict[str, str]
    read_only: bool
    skills: tuple[str, ...]
    tools: tuple[str, ...]
    write_globs: tuple[str, ...]
    mcp: tuple[str, ...]
    independent_reviewers: tuple[str, ...]


def pod_for_role(role_id: str) -> tuple[str, str]:
    for pod_id, info in POD_DEFINITIONS.items():
        if role_id in info["roles"]:
            return pod_id, str(info["label"])
    return "unassigned", "Unassigned Pod"


def parse_roster_reviewers(root: Path, valid_roles: set[str]) -> dict[str, tuple[str, ...]]:
    roster_path = root / "studio/ROSTER.md"
    if not roster_path.is_file():
        return {}
    mapping: dict[str, tuple[str, ...]] = {}
    for line in roster_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or stripped.startswith("| Role ID") or stripped.startswith("|---"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 5:
            continue
        m = re.match(r"\[([a-z0-9_]+)\]\([^)]+\)", cells[0])
        if not m:
            continue
        role_id = m.group(1)
        review_col = cells[4]
        found: list[str] = []
        for token in re.findall(r"`([a-z0-9_]+)`", review_col):
            if token in valid_roles and token != role_id and token not in found:
                found.append(token)
        mapping[role_id] = tuple(found)
    return mapping


def load_toolkit_catalog(root: Path) -> dict[str, Any]:
    empty: dict[str, Any] = {
        "available": False,
        "catalog_path": TOOLKIT_CATALOG_REL,
        "schema_version": None,
        "workspace_skills": [],
        "ecosystem_tools": [],
        "antigravity_mcp_plugins": [],
        "global_skills_and_clis": [],
    }
    catalog_path = root / TOOLKIT_CATALOG_REL
    if not catalog_path.is_file():
        return empty
    try:
        doc = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return empty
    if not isinstance(doc, dict):
        return empty
    return {
        "available": True,
        "catalog_path": TOOLKIT_CATALOG_REL,
        "schema_version": doc.get("schema_version"),
        "workspace_skills": [x for x in (doc.get("workspace_skills") or []) if isinstance(x, dict)],
        "ecosystem_tools": [x for x in (doc.get("ecosystem_tools") or []) if isinstance(x, dict)],
        "antigravity_mcp_plugins": [x for x in (doc.get("antigravity_mcp_plugins") or []) if isinstance(x, dict)],
        "global_skills_and_clis": [x for x in (doc.get("global_skills_and_clis") or []) if isinstance(x, dict)],
    }


def _entry_matches_role(entry: dict[str, Any], role_id: str) -> bool:
    roles = entry.get("roles")
    if not isinstance(roles, list):
        return False
    return role_id in roles


def toolkit_for_role(role_id: str, toolkit_catalog: dict[str, Any]) -> dict[str, Any]:
    workspace_skills: list[dict[str, Any]] = []
    for entry in toolkit_catalog.get("workspace_skills") or []:
        if _entry_matches_role(entry, role_id):
            workspace_skills.append(
                {
                    "id": str(entry.get("id", "")),
                    "category": str(entry.get("category", "")),
                    "relative_path": str(entry.get("relative_path", "")),
                    "when_to_use": str(entry.get("when_to_use", "")),
                    "why_useful": str(entry.get("why_useful", "")),
                }
            )

    ecosystem_tools: list[dict[str, Any]] = []
    for entry in toolkit_catalog.get("ecosystem_tools") or []:
        if _entry_matches_role(entry, role_id):
            ecosystem_tools.append(
                {
                    "id": str(entry.get("id", "")),
                    "category": str(entry.get("category", "")),
                    "spdx_license": str(entry.get("spdx_license", "")),
                    "never_ship_in_product": bool(entry.get("never_ship_in_product", True)),
                    "skills": list(entry.get("skills") or []),
                    "relative_path": str(entry.get("relative_path", "")),
                    "when_to_use": str(entry.get("when_to_use", "")),
                    "why_useful": str(entry.get("why_useful", "")),
                }
            )

    antigravity_mcp_plugins: list[dict[str, Any]] = []
    for entry in toolkit_catalog.get("antigravity_mcp_plugins") or []:
        if _entry_matches_role(entry, role_id):
            enabled = bool(entry.get("enabled_by_default", False))
            antigravity_mcp_plugins.append(
                {
                    "id": str(entry.get("id", "")),
                    "enabled_by_default": enabled,
                    "status": "enabled" if enabled else "opt_in_disabled",
                    "servers": list(entry.get("servers") or []),
                    "relative_path": str(entry.get("relative_path", "")),
                    "enable_hint": str(entry.get("enable_hint", "")),
                    "when_to_use": str(entry.get("when_to_use", "")),
                    "why_useful": str(entry.get("why_useful", "")),
                }
            )

    global_skills_and_clis: list[dict[str, Any]] = []
    for entry in toolkit_catalog.get("global_skills_and_clis") or []:
        if _entry_matches_role(entry, role_id):
            item: dict[str, Any] = {
                "id": str(entry.get("id", "")),
                "kind": str(entry.get("kind", "")),
                "skills": list(entry.get("skills") or []),
                "relative_path": str(entry.get("relative_path", "")),
                "when_to_use": str(entry.get("when_to_use", "")),
                "why_useful": str(entry.get("why_useful", "")),
            }
            if entry.get("cli"):
                item["cli"] = str(entry["cli"])
            if isinstance(entry.get("presets"), dict):
                item["presets"] = dict(entry["presets"])
            global_skills_and_clis.append(item)

    return {
        "catalog_available": bool(toolkit_catalog.get("available", False)),
        "catalog_path": str(toolkit_catalog.get("catalog_path") or TOOLKIT_CATALOG_REL),
        "workspace_skills": workspace_skills,
        "ecosystem_tools": ecosystem_tools,
        "antigravity_mcp_plugins": antigravity_mcp_plugins,
        "global_skills_and_clis": global_skills_and_clis,
    }


def load_studio_agents(root: Path) -> dict[str, AgentRecord]:
    agents_dir = root / ".gemini/agents"
    profiles = sorted(agents_dir.glob("*.md")) if agents_dir.is_dir() else []
    valid_roles = {p.stem for p in profiles}
    reviewer_map = parse_roster_reviewers(root, valid_roles)
    catalog_role_map: dict[str, dict[str, Any]] = {}
    catalog_path = root / me.DEFAULT_CATALOG_REL
    if catalog_path.is_file():
        try:
            catalog_role_map = me.build_role_routing_map(me.load_catalog(root))
        except (OSError, ValueError, json.JSONDecodeError):
            catalog_role_map = {}
    records: dict[str, AgentRecord] = {}
    for prof in profiles:
        parsed = cr.parse_frontmatter(prof.read_text(encoding="utf-8"))
        if parsed is None:
            continue
        data, _ = parsed
        role_id = str(data.get("name") or prof.stem).strip()
        pod_id, pod_label = pod_for_role(role_id)
        cat_spec = catalog_role_map.get(role_id) or {}
        cap_tier = str(data.get("capability_tier") or cat_spec.get("capability_tier") or "balanced_workhorse").strip()
        raw_alts = data.get("swarm_alternatives")
        alts = {str(k): str(v) for k, v in raw_alts.items()} if isinstance(raw_alts, dict) else dict(cat_spec.get("swarm_alternatives") or {})
        reviewers = reviewer_map.get(role_id, ())
        if not reviewers:
            fallback_rev = "web_designer" if role_id == "qa_lead" else "qa_lead"
            if fallback_rev in valid_roles and fallback_rev != role_id:
                reviewers = (fallback_rev,)
        records[role_id] = AgentRecord(
            role_id=role_id,
            description=str(data.get("description", "")).strip(),
            pod_id=pod_id,
            pod_label=pod_label,
            model=str(data.get("model", "inherit")).strip(),
            capability_tier=cap_tier,
            fallback_model=str(data.get("fallback_model") or cat_spec.get("fallback_model") or "").strip(),
            thinking_level=str(data.get("thinking_level") or cat_spec.get("thinking_level") or "medium").strip(),
            swarm_alternatives=alts,
            read_only=str(data.get("read_only", "false")).strip().lower() == "true",
            skills=tuple(str(s).strip() for s in (data.get("skills") or []) if str(s).strip()),
            tools=tuple(str(t).strip() for t in (data.get("tools") or []) if str(t).strip()),
            write_globs=tuple(str(g).strip() for g in (data.get("write_globs") or []) if str(g).strip()),
            mcp=tuple(str(m).strip() for m in (data.get("mcp") or []) if str(m).strip()),
            independent_reviewers=reviewers,
        )
    return records


def _glob_tokens(pattern: str) -> list[str]:
    path = re.sub(r"^(?:\./)+", "", pattern.strip().replace("\\", "/"))
    tokens: list[str] = []
    for token in re.findall(r"\*\*/|\*\*|.", path):
        if token == "**/":
            tokens.extend(("**/", "**", "/"))
        else:
            tokens.append(token)
    return tokens


def globs_overlap(glob_a: str, glob_b: str) -> bool:
    a, b = _glob_tokens(glob_a), _glob_tokens(glob_b)
    if not a or not b:
        return False
    pending = [(0, 0, False)]
    visited: set[tuple[int, int, bool]] = set()
    while pending:
        state = pending.pop()
        if state in visited:
            continue
        visited.add(state)
        i, j, in_segment = state
        if i == len(a) and j == len(b):
            if in_segment:
                return True
            continue
        left = a[i] if i < len(a) else None
        right = b[j] if j < len(b) else None
        if left == "**/":
            pending.extend(((i + 1, j, in_segment), (i + 3, j, in_segment)))
            continue
        if right == "**/":
            pending.extend(((i, j + 1, in_segment), (i, j + 3, in_segment)))
            continue
        if left in ("*", "**"):
            pending.append((i + 1, j, in_segment))
        if right in ("*", "**"):
            pending.append((i, j + 1, in_segment))
        if left is None or right is None:
            continue
        ni = i if left in ("*", "**") else i + 1
        nj = j if right in ("*", "**") else j + 1
        if in_segment and left in ("/", "**") and right in ("/", "**"):
            pending.append((ni, nj, False))
        if left != "/" and right != "/" and (
            left == right or left in ("*", "**", "?") or right in ("*", "**", "?")
        ):
            pending.append((ni, nj, True))
    return False


def find_write_conflicts(agents: dict[str, AgentRecord], roles: list[str]) -> list[dict[str, Any]]:
    conflicts: list[dict[str, Any]] = []
    writers = [r for r in roles if r in agents and not agents[r].read_only]
    for i, role_a in enumerate(writers):
        for role_b in writers[i + 1 :]:
            overlaps: list[dict[str, str]] = []
            for ga in agents[role_a].write_globs:
                for gb in agents[role_b].write_globs:
                    if globs_overlap(ga, gb):
                        overlaps.append({"glob_a": ga, "glob_b": gb})
            if overlaps:
                conflicts.append(
                    {
                        "role_a": role_a,
                        "role_b": role_b,
                        "overlapping_globs": overlaps,
                    }
                )
    return conflicts


def schedule_wave(root: Path, roles: list[str]) -> dict[str, Any]:
    agents = load_studio_agents(root)
    unique_roles: list[str] = []
    for r in roles:
        cleaned = r.strip()
        if cleaned and cleaned not in unique_roles:
            unique_roles.append(cleaned)
    unknown = [r for r in unique_roles if r not in agents]
    valid_roles = [r for r in unique_roles if r in agents]
    conflicts = find_write_conflicts(agents, valid_roles)
    adjacency: dict[str, set[str]] = {r: set() for r in valid_roles}
    for c in conflicts:
        adjacency[c["role_a"]].add(c["role_b"])
        adjacency[c["role_b"]].add(c["role_a"])

    writers = [r for r in valid_roles if not agents[r].read_only]
    readers = [r for r in valid_roles if agents[r].read_only]

    writer_waves: list[list[str]] = []
    for writer in writers:
        placed = False
        for wave in writer_waves:
            if all(existing not in adjacency[writer] for existing in wave):
                wave.append(writer)
                placed = True
                break
        if not placed:
            writer_waves.append([writer])

    scheduled_waves: list[dict[str, Any]] = []
    for idx, wave_roles in enumerate(writer_waves, 1):
        workspace_mode = "share" if len(wave_roles) > 1 else "inherit"
        scheduled_waves.append(
            {
                "wave_index": idx,
                "phase": "execution_writers",
                "workspace_isolation": workspace_mode,
                "roles": wave_roles,
            }
        )
    if readers:
        scheduled_waves.append(
            {
                "wave_index": len(scheduled_waves) + 1,
                "phase": "read_only_review_and_usability",
                "workspace_isolation": "inherit",
                "roles": readers,
            }
        )

    recommended_reviewers: list[str] = []
    writer_set = set(writers)
    for w in writers:
        for rev in agents[w].independent_reviewers:
            if rev not in writer_set and rev not in recommended_reviewers:
                recommended_reviewers.append(rev)
                break

    return {
        "schema_version": SCHEMA_VERSION,
        "valid": bool(unique_roles) and not unknown,
        "requested_roles": unique_roles,
        "unknown_roles": unknown,
        "has_writer_conflicts": len(conflicts) > 0,
        "conflicts": conflicts,
        "scheduled_waves": scheduled_waves,
        "recommended_independent_reviewers": recommended_reviewers,
    }


def _keyword_hits(prompt_lower: str, keywords: tuple[str, ...]) -> list[str]:
    hits: list[str] = []
    for kw in keywords:
        if " " in kw or "/" in kw or "-" in kw or "." in kw:
            if kw in prompt_lower:
                hits.append(kw)
        else:
            if re.search(rf"\b{re.escape(kw)}\b", prompt_lower):
                hits.append(kw)
    return hits


def _resolve_role_summary(
    role_id: str,
    catalog: dict[str, Any],
    *,
    prompt: str = "",
    allow_any_model: bool = False,
    profile_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    effective_prompt = prompt
    if allow_any_model and not me.is_adaptive_policy(catalog) and not me.prompt_allows_any_model(prompt, catalog):
        effective_prompt = "use any model available"
    cross_family_allowed = me.prompt_allows_any_model(effective_prompt, catalog)
    res = me.resolve_role_model(
        role_id,
        catalog,
        prompt=effective_prompt,
        preferred_provider="gemini",
        profile_meta=profile_meta,
    )
    if me.is_adaptive_policy(catalog):
        policy_label = "gemini_first_adaptive" if cross_family_allowed else "gemini_only"
    else:
        policy_label = "any_model_explicit_opt_in" if cross_family_allowed else "gemini_only"
    return {
        "capability_tier": str(res.get("capability_tier", "balanced_workhorse")),
        "selected_model": str(res["selected_model"]),
        "advisory_gemini_model": str(res.get("advisory_gemini_model", "")),
        "fallback_model": str(res.get("fallback_gemini", "")),
        "thinking_level": str(res.get("thinking_level", "medium")),
        "provider_policy": policy_label,
        "swarm_alternatives_unlocked": dict(res.get("swarm_alternatives", {})) if cross_family_allowed else {},
    }


def _detect_git_head_sha(root: Path) -> str:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except OSError:
        pass
    return "HEAD"


def _grading_domain_for_role(role_id: str) -> str:
    return ROLE_GRADING_DOMAIN.get(role_id, "engineering_code")


def route_prompt(
    root: Path,
    prompt: str,
    *,
    platform: str | None = None,
    milestone: str | None = None,
    allow_any_model: bool = False,
    max_roles: int = 6,
    skills: list[str] | None = None,
) -> dict[str, Any]:
    agents = load_studio_agents(root)
    catalog = me.load_catalog(root)
    toolkit_catalog = load_toolkit_catalog(root)
    prompt_clean = prompt.strip()
    prompt_lower = prompt_clean.lower()

    cross_family_allowed = me.prompt_allows_any_model(prompt_clean, catalog)
    if allow_any_model and not me.is_adaptive_policy(catalog):
        cross_family_allowed = True

    if me.is_adaptive_policy(catalog):
        provider_policy = "gemini_first_adaptive" if cross_family_allowed else "gemini_only"
    else:
        provider_policy = "any_model_explicit_opt_in" if cross_family_allowed else "gemini_only"

    is_studio_meta = any(tok in prompt_lower for tok in STUDIO_META_TRIGGERS)
    wants_full_panel = any(tok in prompt_lower for tok in USABILITY_PANEL_TRIGGERS)
    head_role = head_role_for(platform, prompt_lower)

    base_rows: list[tuple[int, str, list[str]]] = []
    keyword_hit_roles: set[str] = set()
    for role_id, rec in sorted(agents.items()):
        if role_id == "production_orchestrator":
            continue
        kw_hits = _keyword_hits(prompt_lower, ROLE_KEYWORDS.get(role_id, ()))
        if kw_hits:
            keyword_hit_roles.add(role_id)
        score = len(kw_hits) * 4
        if role_id in prompt_lower or role_id.replace("_", " ") in prompt_lower:
            score += 12
            kw_hits.append(f"explicit:{role_id}")
            keyword_hit_roles.add(role_id)
        desc_tokens = {
            t
            for t in re.findall(r"[a-z0-9][a-z0-9_-]{3,}", rec.description.lower())
            if t not in {"with", "that", "from", "into", "over", "across", "their", "using", "based"}
        }
        prompt_tokens = set(re.findall(r"[a-z0-9][a-z0-9_-]{3,}", prompt_lower))
        overlap = sorted(desc_tokens & prompt_tokens)
        score += min(len(overlap), 4)
        if is_studio_meta and role_id == "studio_curator":
            score += 15
        if is_studio_meta and role_id not in {"studio_curator", "security_engineer", "policy_analyst", "ci_expert", "qa_lead", "web_designer", "app_designer"}:
            score = max(0, score - 6)
        if platform and role_id == head_role:
            score += 2
        if platform in APP_PLATFORMS and role_id == "native_app_engineer":
            score += 2
        if platform == "web" and role_id == "frontend_engineer":
            score += 2
        base_rows.append((score, role_id, kw_hits or overlap[:3]))

    skill_match = sr.match_skills_for_prompt(
        root, prompt_clean, agents, toolkit_catalog=toolkit_catalog, platform=platform,
        explicit_skills=skills, require_keyword_hit_for_coowners=True, keyword_hit_roles=keyword_hit_roles,
    )
    role_boosts, role_matched_skills = skill_match["role_boosts"], skill_match["role_matched_skills"]
    scores: list[tuple[int, str, list[str]]] = []
    for base_score, role_id, sigs in base_rows:
        total = base_score + role_boosts.get(role_id, 0)
        if total > 0:
            scores.append((total, role_id, sigs + [f"skill:{sk}" for sk in role_matched_skills.get(role_id, [])]))

    scores.sort(key=lambda item: (-item[0], item[1]))

    selected_roles: list[str] = []
    rationale_by_role: dict[str, list[str]] = {}
    if wants_full_panel:
        for pt in USABILITY_TESTER_ROLES:
            if pt in agents:
                selected_roles.append(pt)
                rationale_by_role[pt] = ["full_usability_panel"]
        if "qa_lead" in agents:
            selected_roles.append("qa_lead")
            rationale_by_role["qa_lead"] = ["panel_supervision_and_triage"]
    else:
        strong = [entry for entry in scores if entry[0] >= 4]
        for _, role_id, hits in (strong or scores)[: max(1, max_roles)]:
            selected_roles.append(role_id)
            rationale_by_role[role_id] = hits

    if not selected_roles:
        fallback = "studio_curator" if is_studio_meta else head_role
        if fallback in agents:
            selected_roles = [fallback]
            rationale_by_role[fallback] = ["default_discovery_or_triage_fallback"]

    if milestone == "M0" and head_role in agents and head_role not in selected_roles:
        selected_roles.insert(0, head_role)
        rationale_by_role[head_role] = ["M0_discovery_gate"]

    tripwires: list[dict[str, str]] = []
    if any(tok in prompt_lower for tok in ASSET_LEGAL_TRIGGERS) and not is_studio_meta:
        tripwires.append(
            {
                "trigger": "external_or_ai_asset_legal_gate",
                "required_role": "policy_analyst",
                "action": "Record source, license, and attribution for every third-party asset in `product/brand/` and `THIRD_PARTY_NOTICES.md`, then attach policy_analyst review.",
            }
        )
    if _keyword_hits(prompt_lower, SECURITY_TRIGGERS):
        tripwires.append(
            {
                "trigger": "security_boundary_review",
                "required_role": "security_engineer",
                "action": "Pair independent read-only security_engineer audit (STRIDE / zero-trust / secret hygiene).",
            }
        )
    if _keyword_hits(prompt_lower, COMMERCE_POLICY_TRIGGERS):
        tripwires.append(
            {
                "trigger": "commerce_consumer_law_and_tax_review",
                "required_role": "policy_analyst",
                "action": "Have policy_analyst review total-price display, refund and withdrawal rights, tax registrations, and store payment rules before launch.",
            }
        )
    if any(tok in prompt_lower for tok in OWNER_ESCALATION_TRIGGERS):
        tripwires.append(
            {
                "trigger": "owner_authority_escalation",
                "required_role": head_role,
                "action": f"Escalate budget, rights/licenses, pricing, target markets, or launch approval to {head_role} and project owner.",
            }
        )

    recommend_deep_research = any(tok in prompt_lower for tok in DEEP_RESEARCH_TRIGGERS) or len(selected_roles) >= 4

    wave_plan = schedule_wave(root, selected_roles)
    writers = [r for r in selected_roles if r in agents and not agents[r].read_only]
    if len(selected_roles) == 1 and agents[selected_roles[0]].read_only:
        effort_tier = "Tier 0"
        topology = "direct_single_specialist"
    elif len(writers) <= 1 and len(selected_roles) <= 2 and not wants_full_panel:
        effort_tier = "Tier 1"
        topology = "manager_writer_reviewer_pair"
    elif len(selected_roles) <= 4 and not wants_full_panel:
        effort_tier = "Tier 2"
        topology = "manager_parallel_wave"
    else:
        effort_tier = "Tier 3"
        topology = "pod_batched_dag"

    cross_family_recommended = cross_family_allowed and (
        effort_tier in ("Tier 2", "Tier 3")
        or bool(tripwires)
        or any(r in CROSS_FAMILY_HIGH_STAKES_ROLES for r in selected_roles)
    )
    if not cross_family_allowed:
        review_model_guidance = (
            "Same-family independent reviewer required under explicit Gemini-only user constraint; "
            "cross-family escalation is disabled for this run."
        )
    elif cross_family_recommended:
        review_model_guidance = "Independent cross-family reviewer recommended for this high-stakes or multi-role wave."
    else:
        review_model_guidance = "Independent reviewer required; cross-family escalation remains available at delegation boundaries."
    assignments: list[dict[str, Any]] = []
    for role_id in selected_roles:
        rec = agents[role_id]
        resolved = _resolve_role_summary(
            role_id,
            catalog,
            prompt=prompt_clean,
            allow_any_model=allow_any_model,
            profile_meta={
                "model": rec.model,
                "capability_tier": rec.capability_tier,
                "thinking_level": rec.thinking_level,
            },
        )
        assignments.append(
            {
                "role_id": role_id,
                "pod_id": rec.pod_id,
                "pod_label": rec.pod_label,
                "read_only": rec.read_only,
                "capability_tier": resolved["capability_tier"],
                "model": resolved["selected_model"],
                "advisory_gemini_model": resolved["advisory_gemini_model"],
                "fallback_model": resolved["fallback_model"],
                "thinking_level": resolved["thinking_level"],
                "provider_policy": resolved["provider_policy"],
                "cross_family_review_recommended": cross_family_allowed and (
                    cross_family_recommended or role_id in CROSS_FAMILY_HIGH_STAKES_ROLES
                ),
                "swarm_alternatives_unlocked": resolved.get("swarm_alternatives_unlocked", {}),
                "primary_skill": f".agents/skills/{role_id.replace('_', '-')}/SKILL.md",
                "activated_skills": role_matched_skills.get(role_id, []),
                "skills": list(rec.skills),
                "mcp": list(rec.mcp),
                "write_globs": list(rec.write_globs),
                "independent_reviewers": list(rec.independent_reviewers),
                "matched_signals": rationale_by_role.get(role_id, []),
                "toolkit_on_demand": toolkit_for_role(role_id, toolkit_catalog),
            }
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "orchestrator_role": "production_orchestrator",
        "prompt": prompt_clean,
        "platform": platform,
        "head_role": head_role,
        "milestone": milestone,
        "effort_tier": effort_tier,
        "topology": topology,
        "provider_policy": provider_policy,
        "cross_family_review_recommended": cross_family_recommended,
        "review_model_guidance": review_model_guidance,
        "recommend_deep_research_calibration": recommend_deep_research,
        "toolkit_catalog": {
            "available": bool(toolkit_catalog["available"]),
            "path": str(toolkit_catalog["catalog_path"]),
            "schema_version": toolkit_catalog.get("schema_version"),
            "counts": {
                "workspace_skills": len(toolkit_catalog["workspace_skills"]),
                "ecosystem_tools": len(toolkit_catalog["ecosystem_tools"]),
                "antigravity_mcp_plugins": len(toolkit_catalog["antigravity_mcp_plugins"]),
                "global_skills_and_clis": len(toolkit_catalog["global_skills_and_clis"]),
            },
        },
        "assignments": assignments,
        "matched_skills": skill_match["matched_skills"],
        "wave_plan": wave_plan,
        "tripwires": tripwires,
    }


def build_delegation_brief(
    root: Path,
    role_id: str,
    objective: str,
    *,
    reviewer: str | None = None,
    commit_sha: str | None = None,
    extra_constraints: str | None = None,
    effort_tier: str = "Tier 1",
    allow_any_model: bool = False,
    skills: list[str] | None = None,
) -> dict[str, Any]:
    agents = load_studio_agents(root)
    if role_id not in agents:
        raise ValueError(f"Unknown studio role '{role_id}'")
    rec = agents[role_id]
    chosen_reviewer = (reviewer or "").strip()
    if not chosen_reviewer:
        chosen_reviewer = rec.independent_reviewers[0] if rec.independent_reviewers else ("web_designer" if role_id == "qa_lead" else "qa_lead")
    if chosen_reviewer == role_id:
        raise ValueError(f"Self-certification blocked: reviewer cannot equal writer role '{role_id}'")
    if chosen_reviewer != "owner" and chosen_reviewer not in agents:
        raise ValueError(f"Unknown reviewer role '{chosen_reviewer}'")

    catalog = me.load_catalog(root)
    toolkit_catalog = load_toolkit_catalog(root)
    role_toolkit = (
        {"catalog_available": False}
        if role_id == "usability_tester_newcomer"
        else toolkit_for_role(role_id, toolkit_catalog)
    )
    resolved = _resolve_role_summary(
        role_id,
        catalog,
        prompt=objective,
        allow_any_model=allow_any_model and not me.prompt_requests_gemini_only(objective),
        profile_meta={
            "model": rec.model,
            "capability_tier": rec.capability_tier,
            "thinking_level": rec.thinking_level,
        },
    )
    sha = (commit_sha or "").strip() or _detect_git_head_sha(root)
    oracles = list(ROLE_DEFAULT_ORACLES.get(role_id, ("python scripts/check_repository.py",)))
    primary_skill = f".agents/skills/{role_id.replace('_', '-')}/SKILL.md"
    activated_skills = sr.resolve_brief_skills(root, role_id, objective, agents, requested_skills=skills, toolkit_catalog=toolkit_catalog)
    cross_harness_tools = sr.cross_harness_tool_map(rec.tools)
    grading_domain = _grading_domain_for_role(role_id)
    cross_family_rec = effort_tier in ("Tier 2", "Tier 3") or role_id in CROSS_FAMILY_HIGH_STAKES_ROLES

    negative_scope = [
        "Do NOT edit files outside your declared write_globs (or modify any file if read_only=true).",
        "Do NOT create ad-hoc prose .md documents outside GEMINI.md document policy.",
        "Do NOT self-certify or mark verdict PASS without raw command exit_code == 0 evidence.",
        "Use Gemini only for this task and its independent review."
        if resolved["provider_policy"] == "gemini_only" else
        "Prefer available Google/Gemini models for routine work; orchestrators and head agents may autonomously choose cross-family models (Claude/OpenAI/xAI) and tune thinking_level at delegation boundaries when task effectiveness or independent cross-family review warrants it.",
    ]
    if extra_constraints and extra_constraints.strip():
        negative_scope.append(extra_constraints.strip())

    handoff_template = {
        "handoff_id": f"{role_id}-to-{chosen_reviewer}-001",
        "from_role": role_id,
        "to_role": chosen_reviewer,
        "commit_sha": sha if GIT_SHA_RE.match(sha) else "0000000",
        "artifacts": [],
        "checks_run": [{"command": cmd, "exit_code": 1} for cmd in oracles],
        "verdict": "FAIL",
    }

    part_4: dict[str, Any] = {
        "deterministic_oracle_commands": oracles,
        "grading_contract": {
            "domain": grading_domain,
            "benchmark_10_anchor": gr.DOMAIN_ANCHORS[grading_domain]["benchmark_10"],
            "discard_below": 5.0,
            "grading_command": "python scripts/grading_rubric.py evaluate <grade.json> --require-cross-family",
        },
        "deep_research_validation_trigger": "Run $deep-research before locking a novel/high-stakes pipeline OR immediately after any <5.0/10 DISCARD failure",
    }
    if _is_code_writing_role(role_id, rec, oracles):
        part_4["code_comment_policy"] = (
            "No comments or docstrings except one-line WHY(<kind>): rationale anchored to an outside constraint "
            "(spec, platform, measured perf, or a real code/schema anchor); never write an excuse, shortcut, or deferral; "
            "never undo code under an existing WHY without proving it obsolete in a WHY-Removed: commit trailer; "
            "run node scripts/comment_rules.ts --staged on modified code."
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "orchestrator_role": "production_orchestrator",
        "effort_tier": effort_tier,
        "part_1_role_and_load": {
            "role_id": role_id,
            "pod_label": rec.pod_label,
            "agent_profile": f".gemini/agents/{role_id}.md",
            "primary_skill": primary_skill,
            "activated_skills": activated_skills,
            "cross_harness_tools": cross_harness_tools,
            "secondary_skills": [s for s in rec.skills if s != role_id.replace("_", "-")],
            "capability_tier": resolved["capability_tier"],
            "model": resolved["selected_model"],
            "advisory_gemini_model": resolved["advisory_gemini_model"],
            "fallback_model": resolved["fallback_model"],
            "thinking_level": resolved["thinking_level"],
            "provider_policy": resolved["provider_policy"],
            "cross_family_review_recommended": resolved["provider_policy"] != "gemini_only" and cross_family_rec,
            "mcp_servers": list(rec.mcp),
        },
        "part_2_objective_and_revision": {
            "objective": objective.strip(),
            "input_commit_sha": sha,
        },
        "part_3_write_scope_and_negative_boundaries": {
            "read_only": rec.read_only,
            "allowed_write_globs": list(rec.write_globs),
            "negative_boundaries": negative_scope,
        },
        "part_4_acceptance_and_oracles": part_4,
        "part_5_context_quarantine_and_output": {
            "max_summary_tokens": 1500,
            "output_rules": [
                "Keep raw search/build trial-and-error isolated inside your worker context.",
                "Return only changed artifact paths, exact CLI exit codes, key metrics, unresolved risks, and the Default-FAIL JSON handoff below.",
            ],
            "default_fail_handoff_template": handoff_template,
        },
        "part_6_effort_budget_and_stop_rule": {
            "max_retry_loops": 2,
            "max_web_searches_per_track": 10 if "search_web" in rec.tools else 0,
            "stop_and_escalate_rule": "Stop immediately after 2 consecutive failed attempts or information saturation and return verdict HOLD/FAIL with exact blockers instead of looping.",
        },
        "part_7_review_and_escalation": {
            "independent_reviewer": chosen_reviewer,
            "escalate_operational_blockers_to": "production_orchestrator",
            "escalate_creative_or_scope_to": "app_designer" if role_id in {"native_app_engineer", "app_designer"} else "web_designer",
            "escalate_studio_tooling_to": "studio_curator",
        },
        "toolkit_on_demand": role_toolkit,
    }


def _has_web_ui_artifacts(artifacts: list[str] | tuple[str, ...]) -> bool:
    if gr.has_visual_asset_artifacts(artifacts):
        return True
    for item in artifacts:
        if not isinstance(item, str) or not item.strip():
            continue
        norm = gr.normalize_artifact_path(item).lower()
        if norm.startswith("product/") and Path(norm).suffix in WEB_UI_ARTIFACT_EXTENSIONS:
            return True
    return False


def validate_handoff_payload(
    root: Path,
    payload: Any,
    *,
    require_pass: bool = False,
    require_grading: bool = False,
    pass_threshold: float | None = None,
    allow_single_family: bool = False,
    expected_reviewer_model: str | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    agents = load_studio_agents(root)
    valid_roles = set(agents.keys())

    if not isinstance(payload, dict):
        return {
            "schema_version": SCHEMA_VERSION,
            "valid": False,
            "verdict": None,
            "errors": ["Handoff payload must be a JSON object"],
        }

    required_keys = ("handoff_id", "from_role", "to_role", "commit_sha", "artifacts", "checks_run", "verdict")
    for key in required_keys:
        if key not in payload:
            errors.append(f"Missing required field '{key}'")

    handoff_id = payload.get("handoff_id")
    if not isinstance(handoff_id, str) or not handoff_id.strip():
        errors.append("handoff_id must be a non-empty string")

    from_role = payload.get("from_role")
    to_role = payload.get("to_role")
    if not isinstance(from_role, str) or from_role not in valid_roles:
        errors.append(f"from_role '{from_role}' is not a registered studio agent")
    if not isinstance(to_role, str) or (to_role not in valid_roles and to_role != "owner"):
        errors.append(f"to_role '{to_role}' is not a registered studio agent or 'owner'")
    if isinstance(from_role, str) and isinstance(to_role, str) and from_role == to_role:
        errors.append(f"Self-certification forbidden: from_role and to_role cannot both be '{from_role}'")

    commit_sha = payload.get("commit_sha")
    if not isinstance(commit_sha, str) or not GIT_SHA_RE.match(commit_sha.strip()):
        errors.append(f"commit_sha must be a 7-40 char hex Git SHA (got {commit_sha!r})")

    verdict = payload.get("verdict")
    if verdict == "PASS" and isinstance(commit_sha, str) and not commit_sha.strip().strip("0"):
        errors.append("commit_sha must identify a resolved revision for PASS")
    if not isinstance(verdict, str) or verdict not in VALID_VERDICTS:
        errors.append(f"verdict must be one of {sorted(VALID_VERDICTS)} (got {verdict!r})")

    artifacts = payload.get("artifacts")
    if not isinstance(artifacts, list) or not all(isinstance(a, str) and a.strip() for a in artifacts):
        errors.append("artifacts must be a list of non-empty path/artifact strings")
    elif verdict == "PASS" and len(artifacts) == 0:
        errors.append("verdict PASS requires at least one concrete artifact path")

    checks_run = payload.get("checks_run")
    if not isinstance(checks_run, list) or len(checks_run) == 0:
        errors.append("checks_run must be a non-empty list of executed checks")
    else:
        for idx, chk in enumerate(checks_run):
            if isinstance(chk, dict):
                cmd = chk.get("command")
                code = chk.get("exit_code")
                if not isinstance(cmd, str) or not cmd.strip():
                    errors.append(f"checks_run[{idx}].command must be a non-empty string")
                if not isinstance(code, int) or isinstance(code, bool):
                    errors.append(f"checks_run[{idx}].exit_code must be an integer")
                elif verdict == "PASS" and code != 0:
                    errors.append(f"verdict PASS rejected: checks_run[{idx}] exited with {code} ({cmd})")
            elif isinstance(chk, str) and chk.strip():
                if verdict == "PASS":
                    errors.append(f"verdict PASS requires structured checks_run[{idx}] with integer exit_code == 0")
            else:
                errors.append(f"checks_run[{idx}] must be an object {{command, exit_code}} or non-empty string")

    grading_evaluation: dict[str, Any] | None = None
    grading_doc: Any = None
    has_grading = (
        ("grading_report" in payload and payload["grading_report"] is not None)
        or ("grading_report_path" in payload and payload["grading_report_path"] is not None)
    )
    if "grading_report" in payload and payload["grading_report"] is not None:
        grading_doc = payload["grading_report"]
    elif "grading_report_path" in payload and payload["grading_report_path"] is not None:
        raw_gp = payload["grading_report_path"]
        if not isinstance(raw_gp, str) or not raw_gp.strip():
            errors.append("grading_report_path must be a non-empty string")
        else:
            gp = Path(raw_gp)
            resolved_gp = gp if gp.is_absolute() else (root / gp)
            try:
                grading_doc = json.loads(resolved_gp.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                errors.append(f"grading_report_path '{raw_gp}' could not be loaded: {exc}")

    visual_artifacts_present = isinstance(artifacts, list) and _has_web_ui_artifacts(artifacts)
    needs_grading = verdict == "PASS" and (
        require_grading
        or (isinstance(from_role, str) and from_role in GRADING_REQUIRED_ROLES)
        or payload.get("domain") == "web_app_ui"
        or visual_artifacts_present
    )
    if needs_grading and not isinstance(grading_doc, dict):
        errors.append(
            f"verdict PASS requires grading_report (or grading_report_path) with cross-family verification for role '{from_role}'"
        )

    if grading_doc is not None and not isinstance(grading_doc, dict):
        errors.append("grading_report must be a JSON object")
    if isinstance(grading_doc, dict):
        grading_evaluation = gr.evaluate_grading_report(
            grading_doc,
            pass_threshold=pass_threshold,
            require_cross_family=not allow_single_family,
            allow_single_family=allow_single_family,
            expected_reviewer_model=expected_reviewer_model,
        )
        if not grading_evaluation["valid"]:
            for g_err in grading_evaluation["errors"]:
                errors.append(f"grading_report: {g_err}")
        binding_errors = gr.validate_grading_binding(
            grading_doc,
            expected_author_role=from_role if isinstance(from_role, str) else None,
            expected_artifacts=artifacts if isinstance(artifacts, list) else None,
            expected_commit_sha=commit_sha if isinstance(commit_sha, str) else None,
            allowed_domains=gr.allowed_domains_for_role(from_role, artifacts),
            expected_reviewer_model=expected_reviewer_model,
        )
        for b_err in binding_errors:
            errors.append(f"grading_report binding: {b_err}")
        if verdict == "PASS" and (
            not grading_evaluation["valid"]
            or grading_evaluation["action"] != "ACCEPT"
            or grading_evaluation["verdict"] != "PASS"
        ):
            errors.append(
                f"verdict PASS rejected by grading_report (action={grading_evaluation['action']}, final_score={grading_evaluation['final_score']}/10)"
            )

    if require_pass and verdict != "PASS":
        errors.append(f"--require-pass failed: handoff verdict is {verdict!r}")

    out: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "valid": len(errors) == 0,
        "verdict": verdict if isinstance(verdict, str) else None,
        "from_role": from_role,
        "to_role": to_role,
        "errors": errors,
    }
    if grading_evaluation is not None:
        out["grading_evaluation"] = grading_evaluation
    return out


def audit_studio_roster(root: Path) -> dict[str, Any]:
    agents = load_studio_agents(root)
    catalog = me.load_catalog(root)
    errors: list[str] = []
    for role in ORCHESTRATOR_HEAD_ROLES:
        if role not in agents:
            errors.append(f"Missing required head role '{role}'")
    pod_counts: dict[str, int] = {pod_id: 0 for pod_id in POD_DEFINITIONS}
    unassigned_roles: list[str] = []
    missing_reviewers: list[str] = []

    for role_id, rec in sorted(agents.items()):
        if rec.pod_id in pod_counts:
            pod_counts[rec.pod_id] += 1
        else:
            unassigned_roles.append(role_id)
            errors.append(f"Role '{role_id}' is not assigned to an orchestration pod")
        if not rec.independent_reviewers:
            missing_reviewers.append(role_id)
            errors.append(f"Role '{role_id}' has no independent reviewer pairing")
        try:
            _resolve_role_summary(
                role_id,
                catalog,
                profile_meta={
                    "model": rec.model,
                    "capability_tier": rec.capability_tier,
                    "thinking_level": rec.thinking_level,
                },
            )
        except Exception as exc:
            errors.append(f"Model resolution failed for '{role_id}': {exc}")

    glob_owners: dict[str, list[str]] = {}
    for role_id, rec in sorted(agents.items()):
        if rec.read_only:
            continue
        for g in rec.write_globs:
            glob_owners.setdefault(g, []).append(role_id)
    shared_exact_globs = {g: owners for g, owners in sorted(glob_owners.items()) if len(owners) > 1}
    pairwise_conflicts = find_write_conflicts(agents, sorted(agents.keys()))

    return {
        "schema_version": SCHEMA_VERSION,
        "valid": len(errors) == 0,
        "total_agents": len(agents),
        "writer_agents": sum(1 for r in agents.values() if not r.read_only),
        "read_only_agents": sum(1 for r in agents.values() if r.read_only),
        "pod_counts": pod_counts,
        "unassigned_roles": unassigned_roles,
        "missing_reviewers": missing_reviewers,
        "shared_exact_write_globs": shared_exact_globs,
        "overlapping_writer_pairs_count": len(pairwise_conflicts),
        "errors": errors,
    }


def _collect_agent_body_skills(root: Path) -> dict[str, set[str]]:
    by_role: dict[str, set[str]] = {}
    agents_dir = root / ".gemini/agents"
    if not agents_dir.is_dir():
        return by_role
    for prof in sorted(agents_dir.glob("*.md")):
        parsed = cr.parse_frontmatter(prof.read_text(encoding="utf-8"))
        if parsed is None:
            continue
        _, body = parsed
        by_role[prof.stem] = set(re.findall(r"\.agents/skills/([a-z0-9-]+)/SKILL\.md", body))
    return by_role


def _load_mcp_configs(root: Path) -> dict[str, dict[str, Any]]:
    servers: dict[str, dict[str, Any]] = {}
    for rel in (".gemini/settings.json", ".mcp.json"):
        path = root / rel
        if not path.is_file():
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        raw_servers = doc.get("mcpServers") if isinstance(doc, dict) else None
        if isinstance(raw_servers, dict):
            for name, cfg in raw_servers.items():
                if isinstance(cfg, dict) and name not in servers:
                    servers[name] = {
                        "name": name,
                        "command": str(cfg.get("command", "")),
                        "description": str(cfg.get("description", "")),
                        "source": rel,
                    }
    return servers


def infer_global_skill_meta(skill_name: str, all_domains: tuple[str, ...]) -> tuple[str, list[str]]:
    low = skill_name.lower()
    if low == "blender-asset-qa":
        return "global_3d_qa", ["realistic_3d_humanoid", "stylized_3d_character"]
    if low.startswith("blender-"):
        return "global_3d_blender", ["realistic_3d_humanoid", "stylized_3d_character"]
    if low in {"image-to-sculpt", "geometry-script"}:
        return "global_3d_sculpt", ["realistic_3d_humanoid", "stylized_3d_character"]
    if low == "meshoptimizer":
        return "global_3d_optimization", ["realistic_3d_humanoid", "stylized_3d_character", "engineering_code"]
    if low == "gamedev-pipeline-router":
        return "global_gamedev_routing", ["realistic_3d_humanoid", "stylized_3d_character", "engineering_code"]
    if low == "deep-research":
        return "global_research", list(all_domains)
    if "frontend" in low or "ui" in low or "design" in low:
        return "global_ui_design", ["web_app_ui"]
    return "global_utility", ["engineering_code"]


def is_relevant_global_skill(
    skill_name: str,
    *,
    studio_kind: str,
    project_profile: str | None = None,
) -> bool:
    low = skill_name.lower()
    if studio_kind == "web_app_studio":
        if low.startswith(WEB_EXCLUDED_GLOBAL_PREFIXES) or low in WEB_EXCLUDED_GLOBAL_NAMES:
            return False
        return True
    if low.startswith("blender-") or low in GAME_CORE_GLOBAL_SKILLS:
        return True
    return False


def discover_global_skills_dirs(global_skills_dir: Path | None) -> list[Path]:
    if global_skills_dir is not None:
        return [global_skills_dir] if global_skills_dir.is_dir() else []
    env_dir = os.environ.get("ANTIGRAVITY_SKILLS_DIR", "").strip()
    if env_dir:
        cand = Path(env_dir)
        if cand.is_dir():
            return [cand]
    home = Path.home()
    candidates: list[Path] = []
    for rel in (".agents/skills", ".gemini/skills"):
        cand = home / rel
        if cand.is_dir():
            candidates.append(cand)
    t3_root = home / ".t3/userdata/providers/antigravity"
    if t3_root.is_dir():
        for match in sorted(t3_root.glob("*/config/skills")):
            if match.is_dir():
                candidates.append(match)
        for match in sorted(t3_root.glob("*/config/plugins/*/skills")):
            if match.is_dir():
                candidates.append(match)
    return candidates


def scan_global_toolkits(
    global_skills_dir: Path | None,
    parse_frontmatter_fn: Any,
    all_domains: tuple[str, ...],
    *,
    local_skill_names: set[str] | frozenset[str] = frozenset(),
    studio_kind: str = "game_studio",
    project_profile: str | None = None,
    include_all: bool = False,
    verbose: bool = False,
    max_default_items: int = 35,
) -> dict[str, Any]:
    dirs = discover_global_skills_dirs(global_skills_dir)
    by_name: dict[str, dict[str, Any]] = {}
    for target_dir in dirs:
        if "antigravity-acp" in target_dir.parts and "builtin" in target_dir.parts:
            continue
        try:
            entries = sorted(p for p in target_dir.iterdir() if p.is_dir())
        except OSError:
            continue
        for sdir in entries:
            if sdir.name in EXCLUDED_HARNESS_GLOBAL_SKILLS:
                continue
            skill_md = sdir / "SKILL.md"
            if not skill_md.is_file():
                continue
            parsed = parse_frontmatter_fn(skill_md.read_text(encoding="utf-8", errors="replace"))
            raw_desc = str(parsed[0].get("description", "")).strip() if parsed else ""
            desc = PERSONAL_PATH_SCRUB_RE.sub("<local-path>", raw_desc)
            cat, doms = infer_global_skill_meta(sdir.name, all_domains)
            by_name[sdir.name] = {
                "name": sdir.name,
                "category": cat,
                "description": desc,
                "domains": doms,
            }

    if by_name:
        source = "live_scan"
        raw_items = [by_name[k] for k in sorted(by_name.keys())]
    else:
        source = "advisory_fallback"
        raw_items = [
            {
                "name": str(item["name"]),
                "category": str(item["category"]),
                "description": str(item["description"]),
                "domains": list(item["domains"]),
            }
            for item in ADVISORY_GLOBAL_TOOLKITS
        ]

    total_before = len(raw_items)
    non_shadowed = [item for item in raw_items if item["name"] not in local_skill_names]
    shadowed_count = total_before - len(non_shadowed)

    if include_all:
        filtered = list(non_shadowed)
    else:
        filtered = [
            item
            for item in non_shadowed
            if is_relevant_global_skill(
                item["name"],
                studio_kind=studio_kind,
                project_profile=project_profile,
            )
        ]

    filtered.sort(key=lambda item: (0 if item["name"] in PRIORITY_GLOBAL_SKILLS else 1, item["name"]))
    selected = filtered if include_all else filtered[:max_default_items]
    omitted_count = max(0, len(non_shadowed) - len(selected))

    formatted: list[dict[str, Any]] = []
    for item in selected:
        entry: dict[str, Any] = {
            "name": item["name"],
            "category": item["category"],
            "domains": list(item["domains"]),
        }
        if verbose:
            entry["description"] = item["description"]
        formatted.append(entry)

    return {
        "source": source,
        "toolkits": formatted,
        "total_discovered_before_filter": total_before,
        "shadowed_by_local_count": shadowed_count,
        "omitted_global_count": omitted_count,
        "truncated": omitted_count > 0,
        "local_precedence_rule": LOCAL_PRECEDENCE_RULE,
    }


def build_capability_map(
    root: Path,
    *,
    include_global: bool = False,
    global_skills_dir: Path | None = None,
    include_all: bool = False,
    verbose: bool = False,
) -> dict[str, Any]:
    agents = load_studio_agents(root)
    body_skills_by_role = _collect_agent_body_skills(root)
    role_skill_names = {r.replace("_", "-") for r in agents}
    core_set = set(cr.CORE_SHARED_STUDIO_SKILLS)
    vendored_set = set(cr.VENDORED_STUDIO_SKILLS)

    skill_bound_roles: dict[str, list[str]] = {}
    for role_id, rec in sorted(agents.items()):
        bound = set(rec.skills) | body_skills_by_role.get(role_id, set()) | {role_id.replace("_", "-")}
        for sk in sorted(bound):
            skill_bound_roles.setdefault(sk, [])
            if role_id not in skill_bound_roles[sk]:
                skill_bound_roles[sk].append(role_id)

    skills_list: list[dict[str, Any]] = []
    skills_dir = root / ".agents/skills"
    if skills_dir.is_dir():
        for sdir in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
            skill_md = sdir / "SKILL.md"
            if not skill_md.is_file():
                continue
            parsed = cr.parse_frontmatter(skill_md.read_text(encoding="utf-8"))
            meta = parsed[0] if parsed else {}
            sname = sdir.name
            if sname in role_skill_names:
                cat = "role"
            elif sname in core_set:
                cat = "core"
            elif sname in vendored_set:
                cat = "vendored"
            else:
                cat = "other"
            s_scripts_dir = sdir / "scripts"
            bundled = (
                sorted(p.relative_to(sdir).as_posix() for p in s_scripts_dir.rglob("*") if p.is_file())
                if s_scripts_dir.is_dir()
                else []
            )
            skills_list.append(
                {
                    "name": sname,
                    "category": cat,
                    "description": str(meta.get("description", "")).strip(),
                    "bundled_scripts": bundled,
                    "bound_roles": skill_bound_roles.get(sname, []),
                }
            )

    mcp_configs = _load_mcp_configs(root)
    mcp_bound_roles: dict[str, list[str]] = {name: [] for name in mcp_configs}
    for role_id, rec in sorted(agents.items()):
        for m in rec.mcp:
            mcp_bound_roles.setdefault(m, []).append(role_id)
    mcp_servers = [
        {
            "name": name,
            "command": cfg["command"],
            "description": cfg["description"],
            "bound_roles": mcp_bound_roles.get(name, []),
        }
        for name, cfg in sorted(mcp_configs.items())
    ]

    scripts_dir = root / "scripts"
    cli_specs = cr._discover_script_cli_specs(scripts_dir) if scripts_dir.is_dir() else {}
    scripts_list: list[dict[str, Any]] = []
    if scripts_dir.is_dir():
        for sfile in sorted(scripts_dir.iterdir()):
            if not sfile.is_file() or sfile.name.startswith("test_") or sfile.name == "__init__.py":
                continue
            if sfile.suffix not in (".py", ".ts"):
                continue
            subcmds, top_flags = cli_specs.get(sfile.name, ({}, set()))
            scripts_list.append(
                {
                    "path": f"scripts/{sfile.name}",
                    "subcommands": sorted(subcmds.keys()),
                    "top_flags": sorted(top_flags),
                }
            )

    roles_list = [
        {
            "role_id": rec.role_id,
            "pod_id": rec.pod_id,
            "capability_tier": rec.capability_tier,
            "thinking_level": rec.thinking_level,
            "read_only": rec.read_only,
            "skills": list(rec.skills),
            "tools": list(rec.tools),
            "write_globs": list(rec.write_globs),
            "mcp": list(rec.mcp),
            "independent_reviewers": list(rec.independent_reviewers),
        }
        for _, rec in sorted(agents.items())
    ]

    specialist_affinity: dict[str, dict[str, Any]] = {}
    for pname, pcfg in PIPELINE_DEFINITIONS.items():
        writers = []
        reviewers = []
        skills = []
        mcps = []
        oracles = []
        for st in pcfg["stages"]:
            if st["owner_role"] not in writers:
                writers.append(st["owner_role"])
            if st["independent_reviewer"] not in reviewers:
                reviewers.append(st["independent_reviewer"])
            for sk in st["primary_skills"]:
                if sk not in skills:
                    skills.append(sk)
            for m in st["mcp_servers"]:
                if m not in mcps:
                    mcps.append(m)
            for oc in st["oracle_commands"]:
                if oc not in oracles:
                    oracles.append(oc)
        specialist_affinity[pname] = {
            "head_role": pcfg["head_role"],
            "writers": writers,
            "reviewers": reviewers,
            "primary_skills": skills,
            "mcp_servers": mcps,
            "oracles": oracles,
        }

    local_skill_names = {s["name"] for s in skills_list}
    if include_global or global_skills_dir is not None:
        g_meta = scan_global_toolkits(
            global_skills_dir,
            cr.parse_frontmatter,
            gr.VALID_DOMAINS,
            local_skill_names=local_skill_names,
            studio_kind="web_app_studio",
            include_all=include_all,
            verbose=verbose,
        )
    else:
        non_shadowed_adv = [item for item in ADVISORY_GLOBAL_TOOLKITS if item["name"] not in local_skill_names]
        filtered_adv = (
            list(non_shadowed_adv)
            if include_all
            else [
                item
                for item in non_shadowed_adv
                if is_relevant_global_skill(item["name"], studio_kind="web_app_studio")
            ]
        )
        formatted_adv: list[dict[str, Any]] = []
        for item in filtered_adv:
            entry: dict[str, Any] = {
                "name": str(item["name"]),
                "category": str(item["category"]),
                "domains": list(item["domains"]),
            }
            if verbose:
                entry["description"] = str(item["description"])
            formatted_adv.append(entry)
        g_meta = {
            "source": "advisory_fallback",
            "toolkits": formatted_adv,
            "total_discovered_before_filter": len(ADVISORY_GLOBAL_TOOLKITS),
            "shadowed_by_local_count": len(ADVISORY_GLOBAL_TOOLKITS) - len(non_shadowed_adv),
            "omitted_global_count": max(0, len(non_shadowed_adv) - len(formatted_adv)),
            "truncated": len(non_shadowed_adv) > len(formatted_adv),
            "local_precedence_rule": LOCAL_PRECEDENCE_RULE,
        }

    global_toolkits = g_meta["toolkits"]
    global_toolkits_source = g_meta["source"]

    return {
        "schema_version": SCHEMA_VERSION,
        "studio_kind": "web_app_studio",
        "global_toolkits_source": global_toolkits_source,
        "global_toolkits_meta": {
            "total_discovered_before_filter": g_meta["total_discovered_before_filter"],
            "shadowed_by_local_count": g_meta["shadowed_by_local_count"],
            "omitted_global_count": g_meta["omitted_global_count"],
            "truncated": g_meta["truncated"],
            "local_precedence_rule": g_meta["local_precedence_rule"],
        },
        "summary": {
            "roles": len(roles_list),
            "skills": len(skills_list),
            "mcps": len(mcp_servers),
            "scripts": len(scripts_list),
            "global_toolkits": len(global_toolkits),
        },
        "roles": roles_list,
        "skills": skills_list,
        "mcp_servers": mcp_servers,
        "scripts": scripts_list,
        "specialist_affinity": specialist_affinity,
        "global_toolkits": global_toolkits,
    }


def audit_pipelines(root: Path, *, strict: bool = False) -> dict[str, Any]:
    cap = build_capability_map(root)
    agents = load_studio_agents(root)
    skill_names = {s["name"] for s in cap["skills"]}

    unmapped_skills = sorted(s["name"] for s in cap["skills"] if len(s["bound_roles"]) == 0)
    unreferenced_mcps = sorted(m["name"] for m in cap["mcp_servers"] if len(m["bound_roles"]) == 0)

    overlap_clusters: list[dict[str, Any]] = []
    for spec in OVERLAP_CLUSTER_SPECS:
        present = [sk for sk in spec["skills"] if sk in skill_names]
        if len(present) >= 2:
            overlap_clusters.append(
                {
                    "cluster_id": spec["cluster_id"],
                    "present_skills": present,
                    "canonical_precedence": spec["canonical_precedence"],
                }
            )

    missing_reviewers: list[str] = []
    for role_id, rec in sorted(agents.items()):
        valid_revs = [r for r in rec.independent_reviewers if r != role_id]
        if not valid_revs:
            missing_reviewers.append(role_id)

    head_missing_dr: list[str] = []
    for h_role in ORCHESTRATOR_HEAD_ROLES:
        rec = agents.get(h_role)
        if rec is None:
            continue
        if "deep-research" not in rec.skills or "search_web" not in rec.tools:
            head_missing_dr.append(h_role)

    errors: list[str] = []
    warnings: list[str] = []
    for sk in unmapped_skills:
        errors.append(f"Unmapped skill '{sk}' has 0 bound studio agents")
    for role_id in missing_reviewers:
        errors.append(f"Role '{role_id}' has no valid non-self independent reviewer")
    for h_role in head_missing_dr:
        errors.append(f"Head/orchestrator role '{h_role}' must declare both 'deep-research' skill and 'search_web' tool")
    for mcp_name in unreferenced_mcps:
        warnings.append(f"MCP server '{mcp_name}' in .gemini/settings.json has 0 bound agents")

    valid = len(errors) == 0 and (not strict or len(warnings) == 0)
    return {
        "schema_version": SCHEMA_VERSION,
        "studio_kind": "web_app_studio",
        "valid": valid,
        "strict": strict,
        "unmapped_skills": unmapped_skills,
        "unreferenced_mcps": unreferenced_mcps,
        "overlap_clusters": overlap_clusters,
        "missing_reviewers": missing_reviewers,
        "head_agents_missing_deep_research": head_missing_dr,
        "errors": errors,
        "warnings": warnings,
    }


def route_pipeline(root: Path, pipeline_name: str) -> dict[str, Any]:
    if pipeline_name not in PIPELINE_DEFINITIONS:
        raise ValueError(f"Unknown pipeline '{pipeline_name}'; expected one of {list(VALID_PIPELINES)}")
    agents = load_studio_agents(root)
    pdef = PIPELINE_DEFINITIONS[pipeline_name]
    stages_out: list[dict[str, Any]] = []
    for st in pdef["stages"]:
        owner = st["owner_role"]
        rec = agents.get(owner)
        stages_out.append(
            {
                "stage_id": st["stage_id"],
                "owner_role": owner,
                "capability_tier": rec.capability_tier if rec else "balanced_workhorse",
                "thinking_level": rec.thinking_level if rec else "medium",
                "primary_skills": list(st["primary_skills"]),
                "on_demand_skills": list(st["on_demand_skills"]),
                "excluded_redundant_skills": list(st["excluded_redundant_skills"]),
                "mcp_servers": list(st["mcp_servers"]),
                "oracle_commands": list(st["oracle_commands"]),
                "independent_reviewer": st["independent_reviewer"],
                "grading_domain": st["grading_domain"],
                "benchmark_10_anchor": gr.DOMAIN_ANCHORS[st["grading_domain"]]["benchmark_10"],
                "hard_cap_defects": list(st["hard_cap_defects"]),
                "deep_research_gate_triggers": list(st["deep_research_gate_triggers"]),
            }
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "studio_kind": "web_app_studio",
        "pipeline": pipeline_name,
        "description": pdef["description"],
        "stage_count": len(stages_out),
        "policy_warnings": list(pdef.get("policy_warnings", [])),
        "stages": stages_out,
    }


def format_route_markdown(result: dict[str, Any]) -> str:
    lines = [
        "# Production Orchestrator Routing Plan",
        "",
        f"- **Effort Tier**: `{result['effort_tier']}` · **Topology**: `{result['topology']}` · **Provider Policy**: `{result['provider_policy']}`",
        f"- **Cross-Family Review Recommended**: `{result['cross_family_review_recommended']}` · **`$deep-research` Recommended**: `{result['recommend_deep_research_calibration']}`",
    ]
    tk_meta = result.get("toolkit_catalog") or {}
    if tk_meta.get("available"):
        lines.append(f"- **Toolkit Catalog**: `{tk_meta.get('path', TOOLKIT_CATALOG_REL)}`")
    lines.extend(
        [
            "",
            "## Assigned Specialists",
            "",
            "| Role | Pod | Mode | Tier / Model (`thinking`) | Independent Reviewer(s) | Matched Signals |",
            "|---|---|---|---|---|---|",
        ]
    )
    for item in result["assignments"]:
        mode = "read-only" if item["read_only"] else "writer"
        revs = ", ".join(f"`{r}`" for r in item["independent_reviewers"][:3]) or "—"
        sigs = ", ".join(f"`{s}`" for s in item["matched_signals"][:4]) or "—"
        lines.append(
            f"| `{item['role_id']}` | {item['pod_label']} | {mode} | `{item['capability_tier']}` / `{item['model']}` (`{item['thinking_level']}`) | {revs} | {sigs} |"
        )
    lines.extend(["", "## Scheduled Execution Waves", ""])
    for wave in result["wave_plan"]["scheduled_waves"]:
        roles_str = ", ".join(f"`{r}`" for r in wave["roles"])
        lines.append(
            f"- **Wave {wave['wave_index']}** (`{wave['phase']}` · workspace `{wave['workspace_isolation']}`): {roles_str}"
        )
    if result["wave_plan"]["conflicts"]:
        lines.extend(["", "## Serialized `write_globs` Conflicts", ""])
        for c in result["wave_plan"]["conflicts"]:
            globs = ", ".join(f"`{g['glob_a']}` <-> `{g['glob_b']}`" for g in c["overlapping_globs"][:3])
            lines.append(f"- `{c['role_a']}` vs `{c['role_b']}`: {globs}")
    if result.get("matched_skills"):
        lines.extend(["", "## Matched Skills", ""])
        for m in result["matched_skills"]:
            lines.append(f"- **`{m['skill']}`** (`{m['match_reason']}`): owners={', '.join(f'`{r}`' for r in m['bound_roles']) or 'unassigned'}")
    if result["tripwires"]:
        lines.extend(["", "## Mandatory Cross-Cutting Tripwires", ""])
        for tw in result["tripwires"]:
            lines.append(f"- **`{tw['trigger']}`** (`{tw['required_role']}`): {tw['action']}")
    return "\n".join(lines)


def format_wave_markdown(result: dict[str, Any]) -> str:
    lines = [
        "# Wave Concurrency & Write-Glob Lock Check",
        "",
        f"- **Valid**: `{result['valid']}` · **Has Writer Conflicts**: `{result['has_writer_conflicts']}`",
        "",
        "## Conflict-Free Waves",
        "",
    ]
    for wave in result["scheduled_waves"]:
        roles_str = ", ".join(f"`{r}`" for r in wave["roles"])
        lines.append(
            f"- **Wave {wave['wave_index']}** (`{wave['phase']}` · workspace `{wave['workspace_isolation']}`): {roles_str}"
        )
    if result["conflicts"]:
        lines.extend(["", "## Detected Write-Glob Overlaps", ""])
        for c in result["conflicts"]:
            globs = ", ".join(f"`{g['glob_a']}` <-> `{g['glob_b']}`" for g in c["overlapping_globs"][:4])
            lines.append(f"- `{c['role_a']}` vs `{c['role_b']}`: {globs}")
    if result["recommended_independent_reviewers"]:
        revs = ", ".join(f"`{r}`" for r in result["recommended_independent_reviewers"])
        lines.extend(["", f"- **Recommended Independent Reviewers**: {revs}"])
    return "\n".join(lines)


def format_brief_markdown(brief: dict[str, Any]) -> str:
    p1 = brief["part_1_role_and_load"]
    p2 = brief["part_2_objective_and_revision"]
    p3 = brief["part_3_write_scope_and_negative_boundaries"]
    p4 = brief["part_4_acceptance_and_oracles"]
    p5 = brief["part_5_context_quarantine_and_output"]
    p6 = brief["part_6_effort_budget_and_stop_rule"]
    p7 = brief["part_7_review_and_escalation"]
    gc = p4["grading_contract"]
    write_scope = "READ-ONLY (no file edits)" if p3["read_only"] else ", ".join(f"`{g}`" for g in p3["allowed_write_globs"])
    lines = [
        f"# Delegation Brief — `{p1['role_id']}` ({brief['effort_tier']})",
        "",
        f"1. **Role & Progressive Disclosure Load**: Load `{p1['agent_profile']}` and `{p1['primary_skill']}` (secondary on demand: {', '.join(f'`{s}`' for s in p1['secondary_skills']) or 'none'}). Tier: `{p1['capability_tier']}`, model: `{p1['model']}` (advisory Gemini `{p1['advisory_gemini_model']}`, thinking `{p1['thinking_level']}`, policy `{p1['provider_policy']}`). MCPs: {', '.join(f'`{m}`' for m in p1['mcp_servers']) or 'none'}.",
        *(["   - **Activated Skill Bindings**: " + ", ".join(f"`{x['skill']}` -> `{x['relative_path']}` ({x['reason']})" for x in p1["activated_skills"])] if p1.get("activated_skills") else []),
        *(["   - **Cross-Harness Tool Equivalents**: " + "; ".join(f"`{t}` (Claude `{m['claude']}`, OpenAI `{m['openai_codex']}`)" for t, m in p1["cross_harness_tools"].items())] if p1.get("cross_harness_tools") else []),
        f"2. **Bounded Objective & Input Revision**: {p2['objective']} (pinned revision: `{p2['input_commit_sha']}`).",
        f"3. **Write Scope & Negative Boundaries**: Allowed scope: {write_scope}.",
    ]
    for boundary in p3["negative_boundaries"]:
        lines.append(f"   - {boundary}")
    lines.append("4. **Quantitative Acceptance, Grading & Oracles**:")
    for cmd in p4["deterministic_oracle_commands"]:
        lines.append(f"   - `{cmd}`")
    if p4.get("code_comment_policy"):
        lines.append(f"   - {p4['code_comment_policy']}")
    lines.append(
        f"   - Market-Calibrated Grading (`{gc['domain']}`, discard `< {gc['discard_below']}/10`): `{gc['grading_command']}`"
    )
    lines.append(f"   - Pipeline Validation Gate: {p4['deep_research_validation_trigger']}")
    lines.append(f"5. **Context Quarantine & Output Contract**: Keep summary `<= {p5['max_summary_tokens']}` tokens and return a Default-FAIL typed JSON handoff:")
    lines.append("```json")
    lines.append(json.dumps(p5["default_fail_handoff_template"], indent=2))
    lines.append("```")
    lines.append(
        f"6. **Effort Budget & Stop Rule**: Max retries `{p6['max_retry_loops']}`, max web searches/track `{p6['max_web_searches_per_track']}`. {p6['stop_and_escalate_rule']}"
    )
    lines.append(
        f"7. **Independent Reviewer & Escalation**: Route completed handoff to `{p7['independent_reviewer']}`. Escalate operational blockers to `{p7['escalate_operational_blockers_to']}`, creative/scope decisions to `{p7['escalate_creative_or_scope_to']}`, and studio tooling updates to `{p7['escalate_studio_tooling_to']}`."
    )
    toolkit = brief.get("toolkit_on_demand") or {}
    if toolkit.get("catalog_available"):
        ws_items = ", ".join(f"`{x['id']}`" for x in toolkit.get("workspace_skills") or []) or "none"
        eco_items = ", ".join(f"`{x['id']}` (`{x['relative_path']}`)" for x in toolkit.get("ecosystem_tools") or []) or "none"
        mcp_items = (
            ", ".join(
                f"`{x['id']}` ({'enabled' if x.get('enabled_by_default') else 'opt-in disabled'}: {', '.join(x.get('servers') or [])})"
                for x in toolkit.get("antigravity_mcp_plugins") or []
            )
            or "none"
        )
        glob_items = ", ".join(f"`{x['id']}` (`{x['relative_path']}`)" for x in toolkit.get("global_skills_and_clis") or []) or "none"
        lines.extend(
            [
                "",
                f"## Toolkit On Demand (`{toolkit.get('catalog_path', TOOLKIT_CATALOG_REL)}`)",
                f"- **Workspace skills**: {ws_items}",
                f"- **Ecosystem tools (`never_ship_in_product`)**: {eco_items}",
                f"- **Antigravity MCP plugins**: {mcp_items}",
                f"- **Global skills & CLIs**: {glob_items}",
            ]
        )
    else:
        lines.extend(
            [
                "",
                f"## Toolkit On Demand (`{toolkit.get('catalog_path', TOOLKIT_CATALOG_REL)}`)",
                "- Catalog unavailable; fall back to profile `skills` and `mcp` declarations.",
            ]
        )
    return "\n".join(lines)


def format_audit_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Studio Orchestration Roster Audit",
        "",
        f"- **Valid**: `{report['valid']}` · **Total Agents**: `{report['total_agents']}` (`{report['writer_agents']}` writers / `{report['read_only_agents']}` read-only)",
        f"- **Overlapping Writer Pairs Requiring Serialization**: `{report['overlapping_writer_pairs_count']}`",
        "",
        "## Pod Coverage",
        "",
        "| Pod | Roles |",
        "|---|---:|",
    ]
    for pod_id, count in report["pod_counts"].items():
        lines.append(f"| {POD_DEFINITIONS[pod_id]['label']} | {count} |")
    if report["shared_exact_write_globs"]:
        lines.extend(["", "## Shared Exact `write_globs` Hotspots", ""])
        for glob_pat, owners in report["shared_exact_write_globs"].items():
            lines.append(f"- `{glob_pat}`: {', '.join(f'`{o}`' for o in owners)}")
    if report["errors"]:
        lines.extend(["", "## Errors", ""])
        for err in report["errors"]:
            lines.append(f"- {err}")
    return "\n".join(lines)


def format_capability_map_markdown(cap: dict[str, Any]) -> str:
    s = cap["summary"]
    lines = [
        "# Studio Dynamic Capability Map",
        "",
        f"- **Studio Kind**: `{cap['studio_kind']}` · **Roles**: `{s['roles']}` · **Skills**: `{s['skills']}` · **MCPs**: `{s['mcps']}` · **Scripts**: `{s['scripts']}` · **Global Toolkits**: `{s['global_toolkits']}`",
        "",
        "## Specialist Affinity by Pipeline",
        "",
        "| Pipeline | Head | Primary Writers | Reviewers | MCPs |",
        "|---|---|---|---|---|",
    ]
    for pname, info in cap["specialist_affinity"].items():
        w = ", ".join(f"`{r}`" for r in info["writers"])
        rev = ", ".join(f"`{r}`" for r in info["reviewers"])
        m = ", ".join(f"`{x}`" for x in info["mcp_servers"]) or "—"
        lines.append(f"| `{pname}` | `{info['head_role']}` | {w} | {rev} | {m} |")
    lines.extend(["", "## MCP Servers", ""])
    for srv in cap["mcp_servers"]:
        bound = ", ".join(f"`{r}`" for r in srv["bound_roles"][:6]) or "none"
        lines.append(f"- `{srv['name']}` (`{srv['command']}`): {len(srv['bound_roles'])} bound role(s) ({bound})")
    gmeta = cap.get("global_toolkits_meta") or {}
    lines.extend(
        [
            "",
            f"## Global Toolkits (`{cap.get('global_toolkits_source', 'advisory_fallback')}` · `{len(cap['global_toolkits'])}` shown · `{gmeta.get('shadowed_by_local_count', 0)}` shadowed by local · `{gmeta.get('omitted_global_count', 0)}` filtered)",
            f"- **Precedence**: {gmeta.get('local_precedence_rule', LOCAL_PRECEDENCE_RULE)}",
            "",
        ]
    )
    for gt in cap["global_toolkits"]:
        doms = ", ".join(gt.get("domains") or [])
        if gt.get("description"):
            lines.append(f"- `{gt['name']}` (`{gt['category']}`): {gt['description']}")
        else:
            lines.append(f"- `{gt['name']}` (`{gt['category']}` · {doms})")
    return "\n".join(lines)


def format_pipeline_audit_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Studio Pipeline & Capability Audit",
        "",
        f"- **Valid**: `{report['valid']}` · **Strict**: `{report['strict']}`",
        f"- **Unmapped Skills**: `{len(report['unmapped_skills'])}` · **Unreferenced MCPs**: `{len(report['unreferenced_mcps'])}` · **Missing Reviewers**: `{len(report['missing_reviewers'])}`",
        "",
        "## Resolved Overlap Clusters",
        "",
    ]
    for cl in report["overlap_clusters"]:
        sks = ", ".join(f"`{s}`" for s in cl["present_skills"])
        lines.append(f"- **`{cl['cluster_id']}`** ({sks}): {cl['canonical_precedence']}")
    if report["errors"]:
        lines.extend(["", "## Errors", ""])
        for err in report["errors"]:
            lines.append(f"- {err}")
    if report["warnings"]:
        lines.extend(["", "## Warnings", ""])
        for warn in report["warnings"]:
            lines.append(f"- {warn}")
    return "\n".join(lines)


def format_route_pipeline_markdown(plan: dict[str, Any]) -> str:
    lines = [
        f"# Non-Redundant Pipeline Route — `{plan['pipeline']}`",
        "",
        f"- **Studio Kind**: `{plan['studio_kind']}` · **Stages**: `{plan['stage_count']}`",
        f"- **Description**: {plan['description']}",
        "",
    ]
    for st in plan["stages"]:
        prim = ", ".join(f"`{s}`" for s in st["primary_skills"])
        ond = ", ".join(f"`{s}`" for s in st["on_demand_skills"]) or "none"
        exc = ", ".join(f"`{s}`" for s in st["excluded_redundant_skills"]) or "none"
        lines.extend(
            [
                f"## `{st['stage_id']}` — `{st['owner_role']}` (`{st['capability_tier']}` / `{st['thinking_level']}`)",
                f"- **Primary Skills**: {prim}",
                f"- **On-Demand Skills**: {ond}",
                f"- **Excluded Redundant Skills**: {exc}",
                f"- **Independent Reviewer**: `{st['independent_reviewer']}` · **Grading Domain**: `{st['grading_domain']}`",
                f"- **Oracles**: {', '.join(f'`{o}`' for o in st['oracle_commands'])}",
                "",
            ]
        )
    return "\n".join(lines).rstrip()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="studio_orchestrator.py",
        description="Deterministic multi-agent routing, dynamic capability introspection, non-redundant pipeline precedence, wave write-glob lock checking, delegation brief generation, and Default-FAIL handoff validation.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_route = sub.add_parser("route", help="Route a user prompt to owning studio specialists, effort tier, waves, and tripwires.")
    p_route.add_argument("--project-root", type=Path, default=REPO_ROOT)
    p_route.add_argument("--prompt", type=str, default="")
    p_route.add_argument("--prompt-file", type=Path, default=None)
    p_route.add_argument("--platform", choices=("web", "ios", "android", "desktop", "cross-platform"), default=None)
    p_route.add_argument("--milestone", choices=("M0", "M1", "M2", "M3", "M4", "M5", "M6"), default=None)
    p_route.add_argument("--allow-any-model", action="store_true")
    p_route.add_argument("--max-roles", type=int, default=6)
    p_route.add_argument("--skills", default="", help="Comma-separated activated skill slugs to bind to owning specialists.")
    p_route.add_argument("--format", choices=("json", "markdown"), default="json")

    p_wave = sub.add_parser("check-wave", help="Check write_globs overlaps and compute conflict-free execution waves.")
    p_wave.add_argument("--project-root", type=Path, default=REPO_ROOT)
    p_wave.add_argument("--roles", required=True, help="Comma-separated studio role IDs.")
    p_wave.add_argument("--fail-on-conflict", action="store_true")
    p_wave.add_argument("--format", choices=("json", "markdown"), default="json")

    p_brief = sub.add_parser("build-brief", help="Generate a 7-part empirical delegation brief for a target studio role.")
    p_brief.add_argument("--project-root", type=Path, default=REPO_ROOT)
    p_brief.add_argument("--role", required=True)
    p_brief.add_argument("--objective", required=True)
    p_brief.add_argument("--reviewer", default=None)
    p_brief.add_argument("--commit-sha", default=None)
    p_brief.add_argument("--extra-constraints", default=None)
    p_brief.add_argument("--effort-tier", choices=VALID_EFFORT_TIERS, default="Tier 1")
    p_brief.add_argument("--allow-any-model", action="store_true")
    p_brief.add_argument("--skills", default="", help="Comma-separated activated skill slugs bound to the target specialist.")
    p_brief.add_argument("--format", choices=("json", "markdown"), default="markdown")

    p_handoff = sub.add_parser("validate-handoff", help="Validate a Default-FAIL typed JSON handoff payload and cross-family grading_report.")
    p_handoff.add_argument("handoff_path", type=Path)
    p_handoff.add_argument("--project-root", type=Path, default=REPO_ROOT)
    p_handoff.add_argument("--require-pass", action="store_true")
    p_handoff.add_argument("--require-grading", action="store_true")
    p_handoff.add_argument("--pass-threshold", type=float, default=None)
    p_handoff.add_argument("--allow-single-family", action="store_true")
    p_handoff.add_argument("--expected-reviewer-model", default=None)
    p_handoff.add_argument("--format", choices=("json", "markdown"), default="json")

    p_audit = sub.add_parser("audit-roster", help="Audit all studio roles for pod coverage, model resolution, reviewer pairing, and shared write_globs.")
    p_audit.add_argument("--project-root", type=Path, default=REPO_ROOT)
    p_audit.add_argument("--format", choices=("json", "markdown"), default="json")

    p_cap = sub.add_parser("capability-map", help="Dynamically inspect live agents, skills, MCP servers, CLI scripts, specialist affinity, and global toolkits.")
    p_cap.add_argument("--project-root", type=Path, default=REPO_ROOT)
    p_cap.add_argument("--include-global", action="store_true")
    p_cap.add_argument("--global-skills-dir", type=Path, default=None)
    p_cap.add_argument("--all", dest="include_all", action="store_true")
    p_cap.add_argument("--verbose", action="store_true")
    p_cap.add_argument("--format", choices=("json", "markdown"), default="json")

    p_paudit = sub.add_parser("audit-pipelines", help="Audit skill mappings, MCP references, overlap clusters, reviewer pairings, and head-agent deep-research wiring.")
    p_paudit.add_argument("--project-root", type=Path, default=REPO_ROOT)
    p_paudit.add_argument("--strict", action="store_true")
    p_paudit.add_argument("--format", choices=("json", "markdown"), default="json")

    p_proute = sub.add_parser("route-pipeline", help="Emit the canonical non-redundant stage sequence for a web/app production pipeline.")
    p_proute.add_argument("--project-root", type=Path, default=REPO_ROOT)
    p_proute.add_argument("--pipeline", choices=VALID_PIPELINES, required=True)
    p_proute.add_argument("--format", choices=("json", "markdown"), default="json")

    p_rskill = sub.add_parser("route-skill", help="Resolve requested or matched skill slugs to owning specialist roles and multi-provider dispatch channels.")
    p_rskill.add_argument("--project-root", type=Path, default=REPO_ROOT)
    p_rskill.add_argument("--skill", action="append", default=[], help="Skill slug to resolve (repeatable).")
    p_rskill.add_argument("--skills", default="", help="Comma-separated skill slugs to resolve.")
    p_rskill.add_argument("--query", default="", help="Optional task description used to match skills.")
    p_rskill.add_argument("--platform", choices=("web", "ios", "android", "desktop", "cross-platform"), default=None)
    p_rskill.add_argument("--format", choices=("json", "markdown"), default="json")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = args.project_root.resolve()

    if args.command == "route":
        prompt_text = args.prompt
        if args.prompt_file is not None:
            prompt_text = args.prompt_file.read_text(encoding="utf-8")
        elif not prompt_text and not sys.stdin.isatty():
            prompt_text = sys.stdin.read()
        result = route_prompt(
            root,
            prompt_text,
            platform=args.platform,
            milestone=args.milestone,
            allow_any_model=args.allow_any_model,
            max_roles=args.max_roles,
            skills=[s.strip() for s in args.skills.split(",") if s.strip()] or None,
        )
        print(format_route_markdown(result) if args.format == "markdown" else json.dumps(result, indent=2))
        return 0

    if args.command == "check-wave":
        roles = [r.strip() for r in args.roles.split(",") if r.strip()]
        result = schedule_wave(root, roles)
        print(format_wave_markdown(result) if args.format == "markdown" else json.dumps(result, indent=2))
        if not result["valid"]:
            return 1
        if args.fail_on_conflict and result["has_writer_conflicts"]:
            return 1
        return 0

    if args.command == "build-brief":
        try:
            brief = build_delegation_brief(
                root,
                args.role,
                args.objective,
                reviewer=args.reviewer,
                commit_sha=args.commit_sha,
                extra_constraints=args.extra_constraints,
                effort_tier=args.effort_tier,
                allow_any_model=args.allow_any_model,
                skills=[s.strip() for s in args.skills.split(",") if s.strip()] or None,
            )
        except ValueError as exc:
            print(json.dumps({"valid": False, "error": str(exc)}, indent=2), file=sys.stderr)
            return 1
        print(format_brief_markdown(brief) if args.format == "markdown" else json.dumps(brief, indent=2))
        return 0

    if args.command == "validate-handoff":
        try:
            payload = json.loads(args.handoff_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            err = {"schema_version": SCHEMA_VERSION, "valid": False, "errors": [f"Failed to read JSON: {exc}"]}
            print(json.dumps(err, indent=2))
            return 1
        result = validate_handoff_payload(
            root,
            payload,
            require_pass=args.require_pass,
            require_grading=args.require_grading,
            pass_threshold=args.pass_threshold,
            allow_single_family=args.allow_single_family,
            expected_reviewer_model=args.expected_reviewer_model,
        )
        if args.format == "markdown":
            status = "PASS" if result["valid"] else "FAIL"
            lines = [f"# Handoff Validation ({status})", "", f"- **Verdict**: `{result.get('verdict')}` · **Valid**: `{result['valid']}`"]
            for e in result["errors"]:
                lines.append(f"- Error: {e}")
            print("\n".join(lines))
        else:
            print(json.dumps(result, indent=2))
        return 0 if result["valid"] else 1

    if args.command == "audit-roster":
        report = audit_studio_roster(root)
        print(format_audit_markdown(report) if args.format == "markdown" else json.dumps(report, indent=2))
        return 0 if report["valid"] else 1

    if args.command == "capability-map":
        cap = build_capability_map(
            root,
            include_global=args.include_global,
            global_skills_dir=args.global_skills_dir,
            include_all=args.include_all,
            verbose=args.verbose,
        )
        print(format_capability_map_markdown(cap) if args.format == "markdown" else json.dumps(cap, indent=2))
        return 0

    if args.command == "audit-pipelines":
        report = audit_pipelines(root, strict=args.strict)
        print(format_pipeline_audit_markdown(report) if args.format == "markdown" else json.dumps(report, indent=2))
        return 0 if report["valid"] else 1

    if args.command == "route-pipeline":
        plan = route_pipeline(root, args.pipeline)
        print(format_route_pipeline_markdown(plan) if args.format == "markdown" else json.dumps(plan, indent=2))
        return 0

    if args.command == "route-skill":
        req_skills = list(args.skill or []) + [s.strip() for s in (args.skills or "").split(",") if s.strip()]
        res = sr.resolve_skill_owners(root, load_studio_agents(root), schedule_wave, skills=req_skills, query=args.query, toolkit_catalog=load_toolkit_catalog(root), platform=args.platform)
        print(sr.format_route_skill_markdown(res) if args.format == "markdown" else json.dumps(res, indent=2))
        if res["unknown_skills"]:
            print(f"Unknown skills: {', '.join(res['unknown_skills'])}", file=sys.stderr)
            return 1
        return 0 if res["owning_roles"] else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())

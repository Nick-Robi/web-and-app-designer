# Repository Rehab Plan — `web-and-app-designer`

- **Date:** `2026-12-06`
- **Dedicated Branch:** `rehab/2026-12-06` (branched from `main` at `ff02d1c`; PR target per `AGENTS.md`: `staging`)
- **Immutable Rollback Tag:** `pre-rehab/2026-12-06` (`ff02d1c`)
- **Canonical Context File:** `GEMINI.md` (`studio_canonical_detected: true`, hard caps: `<= 120` lines AND `<= 1,200` est. tokens per `scripts/model_efficiency.py`)
- **Enforcement Mode:** Brownfield Ratchet Mode (`game_prod: false`)
- **Status:** Session 4 Complete (`CP1: 7e70760`, `CP2: 41b0cac`, `CP3: e7a3a53`, `CP4: 452475f`, `CP5: complete & archived` on `rehab/2026-12-06`)

---

## 1. The Goal & Persisted Pre-Rehab Baseline

### User Story
As the maintainer of the **Web & App Production Studio** template repository (`web-and-app-designer`), I want deterministic anti-slop guardrails (`tools/rehab/`), core workflow skills (`planner`, `gc-sweeper`), multi-harness shims, Brownfield Ratchet baseline tracking, and bounded deduplication of studio scripts installed non-destructively on `rehab/2026-12-06` without breaking any of the studio's existing governance validators, Claude Code adapter parity, wiki sync, or test suites.

### Binary Acceptance Criteria (ACs)
- **AC1 (Branch & Isolation):** All rehab commits land exclusively on `rehab/2026-12-06` with tag `pre-rehab/2026-12-06` intact; `.rehab-tmp/` is never committed and is deleted in CP5.3; all 12 `tools/web-ecosystem/*` Git submodules and the gitignored nested repo `product/web/` remain completely untouched.
- **AC2 (Context & Skill Hygiene):** `GEMINI.md` stays `<= 120` lines AND `<= 1,200` estimated tokens (`python scripts/model_efficiency.py token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200`), preserves all 8 regex assertions in `scripts/test_comment_rules.mjs:216-226`, and documents rehab verification commands, Golden Exemplar `file:line` pointers, non-destruction rules, and `planner`/`gc-sweeper`; `AGENTS.md` (7 L), `CLAUDE.md` (1 L), and `.cursorrules` (2 L) remain `<= 10`-line shims pointing to `GEMINI.md`; `.agents/skills/planner/SKILL.md` and `.agents/skills/gc-sweeper/SKILL.md` are installed and synchronized across `.gemini/agents/*`, `.claude/*`, `scripts/check_repository.py`, `studio/toolkit_catalog.json`, `studio/ROSTER.md`, `THIRD_PARTY_NOTICES.md`, `wiki/*`, `README.md`, `scripts/test_studio_curator.py`, and `scripts/test_studio_orchestrator.py`.
- **AC3 (Mechanical Guardrails & Hooks):** All 4 runtime scripts (`repo_rehab_scan.py`, `anti_slop_lint.py`, `_code_lexer.py`, `guard_protected_paths.py`) are copied into `tools/rehab/`; `scripts/comment_rules.ts` ignores `tools/rehab/` so `--staged` stays green; `.rehab-lint.json` (`canonical_context_file: "GEMINI.md"`, `game_prod: false`, `layers`, `internal_prefixes`, `protected_paths`, `exclude_paths`), `.rehab-baseline.json`, `pyproject.toml`, `.pre-commit-config.yaml`, and `.claude/settings.json` (`PreToolUse` + read-only `TaskCompleted`) are committed, syntax/JSON/TOML-validated, and `anti_slop_lint.py` + `guard_protected_paths.py` pass cleanly. *(Note: `ruff`, `mypy`, and `pre-commit` CLIs are not installed locally; `pyproject.toml` and `.pre-commit-config.yaml` are validated by TOML/structural checks and direct execution of the hook `entry` command.)*
- **AC4 (Zero Comment Slop & Golden Exemplars):** Studio-authored code in `scripts/` maintains `0 SLOP-001` (`anti_slop_lint.py`) and `0` violations under `node scripts/comment_rules.ts --strict scripts`; 3 Golden Exemplars (`scripts/claude_adapter.py:1-241`, `scripts/test_claude_adapter.py:1-134`, `scripts/test_wiki_sync.py:1-173`) are verified and cited by exact `file:line` in `GEMINI.md` without breaching the 1,200-token ceiling.
- **AC5 (Bounded Dedup & Downward Ratchet):** All **17 `SLOP-003`** duplicate code blocks across the 7 studio files (`scripts/grading_rubric.py`, `scripts/web_quality_pipeline.py`, `scripts/studio_orchestrator.py`, `scripts/studio_curator.py`, `scripts/comment_rules.ts`, `scripts/test_design_taste_frontend.mjs`, `scripts/test_unslop_anything.mjs`) are eliminated (`0 SLOP-003` in studio code); `.rehab-baseline.json` is ratcheted strictly downward from **33 -> 16** fingerprints (all 16 `SLOP-002` monoliths capped against growth via `line_caps` and logged for future `/planner` sessions — zero ad-hoc monolith splitting).
- **AC6 (All Studio CI & Test Gates Green):** `check_repository.py`, `wiki_sync.py index --check`, `model_efficiency.py` (`audit`, `sync-agents --check`, `token-report`), `studio_orchestrator.py` (`audit-roster`, `audit-pipelines`), `grading_rubric.py anchors`, `claude_adapter.py check`, `studio_curator.py check`, `comment_rules.ts --strict`, `comment_rules.ts --staged`, `comment_rules.ts --diff pre-rehab/2026-12-06 --why-only`, read-only `anti_slop_lint.py --repo . --baseline .rehab-baseline.json`, all 161+ Python unittests (run in an unrestricted shell so temp `git clone`, loopback HTTP, and home-dir skill checks succeed), and all 20+ Node tests exit `0`.
- **AC7 (Mutation Proofs, Blind Evaluation & Archive):** Dedicated verification worker executes and reverses mutation proofs for `SLOP-001`, `comment_rules.ts`, `ARCH-001`, and `guard_protected_paths.py`; clean-context Blind Evaluator (zero edits to tracked repo/config/baseline files; writes scratch after-scan only inside gitignored `.rehab-tmp/after/`) emits a Before vs. After scorecard; `.rehab-tmp/` is deleted and `rehab-plan.md` (with scorecard attached) is archived to `.archive/rehab-plans/2026-12-06-rehab-plan.md`.

### Active Engine Non-Destruction Contract (Web / Dynamic Runtimes + Studio Governance)
1. **Dynamic Runtimes:** Preserve dynamic `import()`, `import.meta.glob()`, bundler magic comments, shader chunks, public asset manifests, and DI/reflection registries.
2. **Studio Governance Invariants:** Never delete or weaken vendored `LICENSE`/`NOTICE.md` files (tested by `scripts/test_design_taste_frontend.mjs`), `.gemini/*` <-> `.claude/*` adapter parity (`scripts/claude_adapter.py check`), `wiki/*` generated blocks (`scripts/wiki_sync.py index --check`), `tools/web-ecosystem/*` submodule gitlinks, or the gitignored nested repo `product/web/`.
3. **Comment Policy Dual-Enforcement:** Studio `scripts/` and `product/` code MUST satisfy BOTH `scripts/comment_rules.ts --strict` (single-line `WHY(spec|platform|perf|invariant|compat): <fact>` only; zero block comments, JSDoc, docstrings, or lint suppressions; `WHY-Removed:` commit trailers) AND `tools/rehab/anti_slop_lint.py`.
4. **Universal Quarantine Rule:** Never blind-delete unreferenced files — quarantine candidates to `.archive/gc-quarantine/2026-12-06/` (outside asset roots) with a `QUARANTINE-MANIFEST.md` for human sign-off.

### Persisted Pre-Rehab Baseline Metrics (Verbatim from `.rehab-tmp/rehab-scan-report.json` + Studio Audit)

#### Raw `repo_rehab_scan.py` Snapshot (before `.rehab-lint.json` exclusions; includes gitignored `product/web/.next-e2e/`)
```json
{
  "file_count": 1858,
  "global_curated_skill_count": 358,
  "preflight": {
    "is_git_repo": true,
    "current_branch": "rehab/2026-12-06",
    "is_protected_branch": false,
    "is_dirty_working_tree": false,
    "uncommitted_changes_count": 0,
    "has_git_lfs": true,
    "has_submodules": true,
    "studio_canonical_detected": true,
    "recommended_canonical_context_file": "GEMINI.md"
  },
  "stacks": {
    "engines": ["general-software"],
    "languages": {".js": 440, ".py": 38, ".tsx": 34, ".ts": 26, ".mjs": 18},
    "linters_found": ["product/web/tsconfig.json"],
    "hooks_found": []
  },
  "context_docs": [
    {"path": "AGENTS.md", "lines": 7, "bytes": 380, "est_tokens": 95, "flags": []},
    {"path": "CLAUDE.md", "lines": 1, "bytes": 12, "est_tokens": 3, "flags": []},
    {"path": "GEMINI.md", "lines": 33, "bytes": 4794, "est_tokens": 1198, "flags": []}
  ],
  "repo_skills_count": 83,
  "code_quality": {
    "total_code_lines": 73563,
    "total_slop_comments": 151,
    "total_commented_code_lines": 7,
    "monoliths_over_400_loc_total": 41,
    "cross_file_duplicate_clusters": 48,
    "game_prod_hazards_total": 0
  }
}
```

#### Tracked Studio Baseline Breakdown (Git-tracked `656` files; excluding gitignored `product/web/**`)
- **All tracked files (`anti_slop_lint.py` before vendored-skill exclusions):** 289 findings (`221 SLOP-001`, `37 SLOP-002`, `31 SLOP-003`, `0 SLOP-004`, `0 ARCH-001`, `0 ARCH-002`), of which 256 reside inside upstream vendored third-party skill packages (`.agents/skills/{design-taste-frontend,unslop-anything,skill-creator,webapp-testing}`).
- **Studio-scoped baseline (`anti_slop_lint.py` with approved `B1` exclusions):** **33 fingerprints**:
  - `SLOP-001`: **0** (all 26 files in `scripts/` pass `node scripts/comment_rules.ts --strict scripts` with 0 violations)
  - `SLOP-002`: **16** monoliths `> 400` LOC in `scripts/` (baselined with `line_caps` — NOT ad-hoc split): `studio_curator.py` (3520), `studio_orchestrator.py` (2978), `comment_rules.ts` (1935), `check_repository.py` (1755), `test_studio_curator.py` (1557), `grading_rubric.py` (1538), `model_efficiency.py` (1300), `test_check_repository.py` (1044), `test_grading_rubric.py` (986), `skill_scout.py` (814), `web_quality_pipeline.py` (778), `l10n_pipeline.py` (663), `test_studio_orchestrator.py` (647), `wiki_sync.py` (595), `test_comment_rules.mjs` (520), `test_model_efficiency.py` (482).
  - `SLOP-003`: **17** duplicate 10+ LOC blocks across 7 studio files (2 cross-file + 15 intra-file) — **target: 0 in CP4**.
- **Pre-rehab Test Suites:** `161` Python unit tests (`unittest`) passing; `20` Node tests (`node --test`) passing; `studio_curator.py check` PASS (`0` P0, `0` P1, `3` P2); `GEMINI.md` = `4,757` normalized chars / `1,190` est. tokens (`model_efficiency.py`, hard cap `1,200` tokens = `4,800` chars).

---

## 2. Read First (Dependency & Exemplar Mapping)

### Must-Read Files Before Editing
1. `GEMINI.md:1-33` — Canonical studio context doc (`4,757` normalized chars / `1,190` est. tokens); every edit must preserve the 8 regex assertions in `scripts/test_comment_rules.mjs:216-226`.
2. `AGENTS.md:1-7` and `CLAUDE.md:1` — Existing thin shims pointing to `GEMINI.md`.
3. `.agents/rules/code-comments.md:1-18` — Autoloaded strict comment rules enforced by `scripts/comment_rules.ts`.
4. `scripts/check_repository.py:47-96,1425-1439,1623-1688` — `CORE_SHARED_STUDIO_SKILLS`, `_EXTERNAL_MD_FILENAMES`, orphan skill directory checks, `wiki/SKILLS.md` & `wiki/SCRIPTS_AND_FUNCTIONS.md` coverage rules.
5. `scripts/model_efficiency.py:71-75,970-985` — Exact token estimator `max(1, (len(text) + 3) // 4)` (`<= 4,800` chars = `<= 1,200` tokens).
6. `scripts/claude_adapter.py:16-24,171-210` — Auto-generates `.claude/agents/*.md`, `.claude/commands/*.md`, and `.mcp.json` from `.gemini/*`.
7. `scripts/wiki_sync.py:18,114-121,178-250` — Imports `CORE_SHARED_STUDIO_SKILLS` from `check_repository.py` and regenerates `wiki/COMMANDS_AND_SKILL_CALLS.md` and `wiki/AGENT_CATALOG.md`.
8. `scripts/studio_curator.py:23,1299-1350` — Classifies skills using `CORE_SHARED_STUDIO_SKILLS` so `planner`/`gc-sweeper` are audited as `core_shared` (not unlicensed `vendored` P0).
9. `studio/ROSTER.md:5-6` and `THIRD_PARTY_NOTICES.md:28` — Shared core skill counts/listings (`5` -> `7` core workflows; add `planner`, `gc-sweeper`).
10. `scripts/test_studio_curator.py:282-305` and `scripts/test_studio_orchestrator.py:345-485` — Hardcoded `52` workspace skill count assertions (`52 -> 54` in CP1).
11. `scripts/comment_rules.ts:140-144` — `IGNORED_SUBTREES` (must include `"tools/rehab/"` in CP2 so `comment_rules.ts --staged` ignores copied rehab runtime scripts).
12. `.github/workflows/studio-ci.yml:18-103` — Authoritative CI verification suite (including `comment_rules.ts --strict` file list at line 79 and PR `--why-only` job at line 103).

### Portable Curated Skill IDs & Reference Kit Paths (Zero Personal Paths)
- Rehab Kit templates (use `read_file` on `$env:REHAB_KIT_DIR\...` on Windows / `$REHAB_KIT_DIR/...` on POSIX — note sandboxed shell commands may hit `Access is denied` on `$REHAB_KIT_DIR`, whereas `read_file` succeeds cleanly):
  - `$REHAB_KIT_DIR/scripts/repo_rehab_scan.py`
  - `$REHAB_KIT_DIR/linters/anti_slop_lint.py`
  - `$REHAB_KIT_DIR/linters/_code_lexer.py`
  - `$REHAB_KIT_DIR/linters/guard_protected_paths.py`
  - `$REHAB_KIT_DIR/templates/.rehab-lint.json.template`
  - `$REHAB_KIT_DIR/templates/skills/planner/SKILL.md`
  - `$REHAB_KIT_DIR/templates/skills/gc-sweeper/SKILL.md`
- Repo-local workflow skills: `.agents/skills/studio-curator/SKILL.md`, `.agents/skills/production-orchestrator/SKILL.md`, and (once installed in CP1) `.agents/skills/planner/SKILL.md` & `.agents/skills/gc-sweeper/SKILL.md`.

### Golden Exemplars (Imitate These Patterns)
- **Clean typed CLI + sync/check boundary:** `scripts/claude_adapter.py:1-241` (241 LOC, zero comments/docstrings per `comment_rules.ts --strict`, strict typing, clean `build_parser`/`main` exit codes `0|1|2`, zero duplication).
- **Clean isolated Python unit test fixture:** `scripts/test_claude_adapter.py:1-134` (134 LOC, `TemporaryDirectory` + `addCleanup`, no repo mutation, deterministic exit-code assertions).
- **Clean deterministic index/CLI contract test:** `scripts/test_wiki_sync.py:1-173` (173 LOC, compact helper functions, full CLI contract coverage).

---

## 3. Tasks (File-Disjoint Ownership, Cognition Rule & Bounded Waves)

### Checkpoint 1 Tasks — Context & Skills Hygiene

#### Task 1A — Install Core Workflow Skills (`planner`, `gc-sweeper`)
- **Parallel Group:** Group CP1-Wave1 (parallel-safe with Task 1B — strictly disjoint files).
- **Owned Files (and ONLY these):**
  - `.agents/skills/planner/SKILL.md` *(create)*
  - `.agents/skills/gc-sweeper/SKILL.md` *(create)*
- **Exact Changes:**
  - Read `$REHAB_KIT_DIR/templates/skills/planner/SKILL.md` via `read_file` and write `.agents/skills/planner/SKILL.md`:
    - Preserve all 7 Kem + Cognition + OpenAI Harness parts, Lead zero-edit / separate-terminal protected-path unlock rule, bounded waves, and Cold Review checklist.
    - Replace game-engine examples in template L22 (`blender-asset-qa`, `meshoptimizer`, `gamedev-pipeline-router`) with web/app studio equivalents (`web-app-stack`, `app-data-architecture`, `accessibility`, `web-quality-audit`).
    - Add required studio `CORE_SHARED_STUDIO_SKILLS` headings `## Raw Starting Material`, `## Unprompted Expert Practices`, and `External Ground-Truth Oracles` (citing `tools/rehab/anti_slop_lint.py` and `scripts/check_repository.py`).
  - Read `$REHAB_KIT_DIR/templates/skills/gc-sweeper/SKILL.md` via `read_file` and write `.agents/skills/gc-sweeper/SKILL.md`:
    - Preserve dedicated `gc/<YYYY-MM-DD>` branch preflight, quarantine-over-deletion to `.archive/gc-quarantine/<YYYY-MM-DD>/`, no ad-hoc monolith splitting, and commit-time `--ratchet-baseline`.
    - Adapt template L41: replace `.agents/skills.json` with `studio/toolkit_catalog.json` (and `scripts/check_repository.py`).
    - Reconcile template L33 comment guidance with this repo's `scripts/comment_rules.ts`: clarify that studio `scripts/` and `product/` follow strict single-line `WHY(spec|platform|perf|invariant|compat): <fact>` rules (no docstrings or block comments; `anti_slop_lint.py` also permits docstrings/UHT tooltips in brownfield multi-stack projects).
    - Add required studio headings `## Raw Starting Material`, `## Unprompted Expert Practices`, and `External Ground-Truth Oracles`.
- **Exemplar:** `.agents/skills/web-app-stack/SKILL.md:1-47` (studio Core Shared Skill format).
- **Pitfalls & Non-Destruction:**
  - ZERO personal paths (workstation user-home prefixes), ZERO unrendered template syntax (`{{...}}`, `{%...%}`) outside fenced code blocks, ZERO nonexistent `scripts/*.py` references, and NO duplicate `##` headings (`scripts/check_repository.py:1658-1687`).
  - **CRITICAL `check_repository.py:853-863` (`MD_FILENAME_RE`) trap:** `_EXTERNAL_MD_FILENAMES` only exempts bare basenames (`"QUARANTINE-MANIFEST.md"`, `"plan.md"`, `"rehab-plan.md"`). Keep any path-prefixed `.md` example (e.g., `.archive/rehab-plans/<YYYY-MM-DD>-rehab-plan.md`, `.archive/gc-quarantine/<YYYY-MM-DD>/QUARANTINE-MANIFEST.md`) strictly **inside fenced code blocks** or use bare basenames in prose so `check_repository.py` never flags `references missing companion doc`!
- **Verification Command:** `python -c "from pathlib import Path; assert (Path('.agents/skills/planner/SKILL.md')).is_file() and (Path('.agents/skills/gc-sweeper/SKILL.md')).is_file()"` *(full validation runs in Task 1C)*.

#### Task 1B — Update Canonical `GEMINI.md` & Add `.cursorrules` Shim
- **Parallel Group:** Group CP1-Wave1 (parallel-safe with Task 1A — strictly disjoint files).
- **Owned Files (and ONLY these):**
  - `GEMINI.md` *(edit)*
  - `.cursorrules` *(create)*
- **Exact Changes:**
  - Create `.cursorrules` (2 lines):
    ```text
    # Cursor Instructions
    Read and obey `GEMINI.md` in full before taking any action.
    ```
  - Tighten verbose wording in `GEMINI.md` (keeping `<= 120` lines AND **`<= 4,580` normalized chars / `<= 1,145` est. tokens** — reserving **`>= 220` chars (`>= 55` tokens)** of verified headroom below the hard `4,800`-char / `1,200`-token ceiling for CP3B Golden Exemplar `file:line` paths!) while adding:
    - Routing pointers for `planner` (`>=3` files) and `gc-sweeper` (bounded GC).
    - Compact Rehab & Non-Destruction invariant: run `tools/rehab/anti_slop_lint.py --repo . --changed-only --baseline .rehab-baseline.json` (ratchet only at commit time from Lead/human terminal); preserve dynamic imports/manifests, vendored licenses, `.gemini`/`.claude` parity, submodules, and `product/web/`; quarantine dead files to `.archive/gc-quarantine/`.
    - Short Golden Exemplars placeholder (`Exemplars: <CP3B>`).
  - Keep `AGENTS.md` (7 L) and `CLAUDE.md` (1 L) untouched (already `<= 10`-line shims pointing to `GEMINI.md`).
- **Exemplar:** `GEMINI.md:1-33`.
- **Pitfalls & Non-Destruction:** **CRITICAL:** MUST preserve ALL 8 regex assertions in `scripts/test_comment_rules.mjs:216-226`:
  1. `/Code says \*what\*/`
  2. `/WHY\(<kind>\):/`
  3. `/No block comments, no JSDoc, no docstrings/`
  4. `/A comment that explains any ticket belongs in the commit, the issue, or the MR\./`
  5. `/Lint suppression comments are not an exemption: fix the finding instead\./`
  6. `/WHY-Removed:/`
  7. `/scripts\/comment_rules\.ts/`
  8. Must NOT match `/Lint suppression comments instead\./`.
  Verify `len(Path('GEMINI.md').read_text(encoding='utf-8')) <= 4580` (so CP3B's `~105`-char addition lands around `<= 4,685` chars / `<= 1,172` tokens, comfortably under `1,200` tokens!).
- **Verification Commands (run separately):**
  - `python -c "from pathlib import Path; s=Path('GEMINI.md').read_text(encoding='utf-8'); assert len(s)<=4580, f'too long: {len(s)}'; print('GEMINI_CHARS:', len(s), 'EST_TOKENS:', (len(s)+3)//4)"`
  - `python scripts/model_efficiency.py token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200`
  - `node --test scripts/test_comment_rules.mjs`

#### Task 1C — Register `planner` & `gc-sweeper` Across Agents, Governance, Catalog, Notices, Wiki & Tests
- **Parallel Group:** Serial AFTER Tasks 1A & 1B (Cognition Rule: cross-file governance parity checked atomically by `check_repository.py`, `claude_adapter.py`, `wiki_sync.py`, and `studio_curator.py`; worker operates under `rehab-plan.md` explicit `Owned Files` rather than `@studio_curator` profile `write_globs`).
- **Owned Files (and ONLY these):**
  - `.gemini/agents/production_orchestrator.md` (`skills:` add `planner`, `gc-sweeper`)
  - `.gemini/agents/studio_curator.md` (`skills:` add `planner`, `gc-sweeper`)
  - `.gemini/agents/web_designer.md` (`skills:` add `planner`)
  - `.gemini/agents/app_designer.md` (`skills:` add `planner`)
  - `scripts/check_repository.py` (add `"gc-sweeper"`, `"planner"` to `CORE_SHARED_STUDIO_SKILLS` at lines 47-53; add `"QUARANTINE-MANIFEST.md"`, `"plan.md"`, `"rehab-plan.md"` to `_EXTERNAL_MD_FILENAMES` at lines 91-96)
  - `studio/toolkit_catalog.json` (`counts.workspace_skills: 54`, `counts.core_skills: 7`; add alphabetical entries for `gc-sweeper` and `planner` in `workspace_skills[]`)
  - `studio/ROSTER.md` (line 6: `5 core studio workflows` -> `7 core studio workflows`, adding `` `planner` ``, `` `gc-sweeper` ``)
  - `THIRD_PARTY_NOTICES.md` (line 28: add `` `planner` ``, `` `gc-sweeper` `` to Studio-original row)
  - `wiki/SKILLS.md` (update counts `52 -> 54`, `5 -> 7`; add `gc-sweeper` and `planner` rows under `## Core shared studio workflows`)
  - `wiki/README.md` (line 13: `52 playbooks ... 5 core` -> `54 playbooks ... 7 core`)
  - `wiki/TOOLS_AND_MCP.md` (line 36: `52 workspace skills` -> `54 workspace skills`)
  - `README.md` (line 28: `52 playbooks ... 5 core` -> `54 playbooks ... 7 core`)
  - `scripts/test_studio_curator.py` (line 294: `52 -> 54`)
  - `scripts/test_studio_orchestrator.py` (lines 347, 411, 479: `52 -> 54`)
  - Auto-regenerated via CLIs: `.claude/agents/{production-orchestrator,studio-curator,web-designer,app-designer}.md` (via `python scripts/claude_adapter.py sync`), `wiki/COMMANDS_AND_SKILL_CALLS.md` and `wiki/AGENT_CATALOG.md` (via `python scripts/wiki_sync.py index`).
- **Exemplar:** `studio/toolkit_catalog.json:49-64` (`app-data-architecture` core skill entry); `scripts/claude_adapter.py:1-241`.
- **Pitfalls & Non-Destruction:** Do NOT hand-edit `.claude/agents/*.md` or `wiki/COMMANDS_AND_SKILL_CALLS.md` — always run `claude_adapter.py sync` and `wiki_sync.py index`. Keep all `.gemini/agents/*.md` profiles `<= 800` est. tokens. Keep `scripts/check_repository.py`, `scripts/test_studio_curator.py`, and `scripts/test_studio_orchestrator.py` 100% free of narration/docstrings (`comment_rules.ts --strict`).
- **Verification Commands (run separately):**
  - `python scripts/claude_adapter.py sync`
  - `python scripts/wiki_sync.py index`
  - `python scripts/check_repository.py`
  - `python scripts/wiki_sync.py index --check`
  - `python scripts/claude_adapter.py check`
  - `python scripts/model_efficiency.py audit`
  - `python scripts/model_efficiency.py sync-agents --check`
  - `python scripts/model_efficiency.py token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200`
  - `python scripts/studio_curator.py check`
  - `node scripts/comment_rules.ts --strict scripts`
  - `python -m unittest discover -s scripts -p "test_*.py"`
  - `node --test scripts/test_design_taste_frontend.mjs scripts/test_unslop_anything.mjs scripts/test_comment_rules.mjs`

---

### Checkpoint 2 Tasks — Mechanical Guardrails in Brownfield Ratchet Mode (No Self-Lockout Deadlock)

#### Task 2A — Install `tools/rehab/`, Ignore `tools/rehab/` in `comment_rules.ts`, Add Configs & Initialize `.rehab-baseline.json`
- **Parallel Group:** Serial Step 1 of CP2 (must finish BEFORE Task 2B writes `.claude/settings.json` so `.rehab-lint.json` and `.rehab-baseline.json` exist when hooks activate!).
- **Owned Files (and ONLY these):**
  - `tools/rehab/repo_rehab_scan.py` *(read via `read_file` from `$env:REHAB_KIT_DIR\scripts\repo_rehab_scan.py` or copied in unrestricted shell; write verbatim via `write_file`)*
  - `tools/rehab/anti_slop_lint.py` *(read via `read_file` from `$env:REHAB_KIT_DIR\linters\anti_slop_lint.py`; write verbatim)*
  - `tools/rehab/_code_lexer.py` *(read via `read_file` from `$env:REHAB_KIT_DIR\linters\_code_lexer.py`; write verbatim)*
  - `tools/rehab/guard_protected_paths.py` *(read via `read_file` from `$env:REHAB_KIT_DIR\linters\guard_protected_paths.py`; write verbatim)*
  - `scripts/comment_rules.ts` *(add `"tools/rehab/",` to `IGNORED_SUBTREES` at lines 140-144 so `node scripts/comment_rules.ts --staged` never rejects verbatim rehab-kit Python docstrings)*
  - `.rehab-lint.json` *(create)*
  - `pyproject.toml` *(create — brownfield Ruff/Mypy config)*
  - `.pre-commit-config.yaml` *(create)*
  - `.rehab-baseline.json` *(generated via `python tools/rehab/anti_slop_lint.py --repo . --write-baseline .rehab-baseline.json` AFTER editing `scripts/comment_rules.ts`)*
- **Exact `.rehab-lint.json` Contents:**
  ```json
  {
    "engine": "auto",
    "canonical_context_file": "GEMINI.md",
    "max_agents_md_lines": 120,
    "max_shim_lines": 10,
    "max_file_lines": 400,
    "duplicate_window_lines": 10,
    "strict_zero_inline_comments": false,
    "game_prod": false,
    "allow_paid_scenario_api": false,
    "layer_roots": [
      "product/web/src",
      "product/api/src",
      "product/mobile/src",
      "src",
      "app",
      "scripts"
    ],
    "layers": [
      "types",
      "data",
      "systems",
      "runtime",
      "ui"
    ],
    "internal_prefixes": [
      "scripts.",
      "@/",
      "~/"
    ],
    "shipping_dirs": [
      "product"
    ],
    "forbidden_in_shipping": [
      "tools/rehab",
      "tools/web-ecosystem",
      "blender_scripts",
      "mcp_servers",
      "authoring_tools"
    ],
    "protected_paths": [
      "GEMINI.md",
      "AGENTS.md",
      "CLAUDE.md",
      ".cursorrules",
      "PRODUCTION.md",
      "studio/ROSTER.md",
      ".agents/rules/code-comments.md",
      "scripts/test_comment_rules.mjs",
      "scripts/test_check_repository.py",
      "scripts/test_claude_adapter.py",
      "scripts/test_grading_rubric.py",
      "scripts/test_studio_curator.py",
      "scripts/test_studio_orchestrator.py",
      "scripts/test_web_quality_pipeline.py",
      "scripts/test_wiki_sync.py",
      ".rehab-lint.json",
      ".rehab-baseline.json",
      ".claude/settings.json",
      ".pre-commit-config.yaml",
      "tools/rehab"
    ],
    "disabled_rules": [],
    "warn_rules": [],
    "exclude_paths": [
      "tools/rehab/**",
      "tools/web-ecosystem/**",
      "product/web/**",
      ".agents/skills/design-taste-frontend/**",
      ".agents/skills/unslop-anything/**",
      ".agents/skills/skill-creator/**",
      ".agents/skills/webapp-testing/**",
      ".agents/skills/mcp-builder/**",
      ".agents/skills/web-quality-audit/scripts/**",
      "**/*.generated.*",
      "**/*.d.ts",
      "**/*.min.*"
    ]
  }
  ```
- **Exact `.pre-commit-config.yaml` Contents:**
  ```yaml
  repos:
    - repo: local
      hooks:
        - id: anti-slop-lint
          name: Anti-Slop, Zero-Narration-Comment & Layer Guard
          entry: python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json
          language: system
          pass_filenames: true
  ```
  *(Use `python3` in `entry` if targeting stock macOS/Linux without `python` symlinked.)*
- **Exact `pyproject.toml` Contents (Brownfield Ratchet Mode):**
  ```toml
  [tool.ruff]
  line-length = 120
  target-version = "py312"
  extend-exclude = ["tools/rehab", "tools/web-ecosystem", "product/web", ".agents/skills", ".archive", ".rehab-tmp"]

  [tool.ruff.lint]
  select = ["E", "F", "I", "UP", "B", "SIM"]
  ignore = ["E501"]

  [tool.mypy]
  python_version = "3.12"
  strict = false
  warn_unused_ignores = true
  exclude = "(^tools/rehab/|^tools/web-ecosystem/|^product/web/|^\\.agents/skills/|^\\.archive/|^\\.rehab-tmp/)"
  ```
- **Exemplar:** `$REHAB_KIT_DIR/templates/.rehab-lint.json.template` and `$REHAB_KIT_DIR/templates/engine-linter-presets.md`.
- **Pitfalls & Non-Destruction:** Never place `tools/rehab/` inside `product/`. Update `scripts/comment_rules.ts:140-144` (`"tools/rehab/"`) BEFORE generating `.rehab-baseline.json` so `comment_rules.ts`'s baseline `line_cap` matches (`1936`), and verify `node scripts/comment_rules.ts --strict scripts` + `node --test scripts/test_comment_rules.mjs` pass. Verify `.rehab-baseline.json` contains **33 fingerprints** (`0 SLOP-001`, `16 SLOP-002` with `line_caps`, `17 SLOP-003`).
- **Verification Commands (run separately):**
  - `python -m py_compile tools/rehab/repo_rehab_scan.py tools/rehab/anti_slop_lint.py tools/rehab/_code_lexer.py tools/rehab/guard_protected_paths.py`
  - `python tools/rehab/anti_slop_lint.py --repo . --write-baseline .rehab-baseline.json`
  - `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json`
  - `python -c "import json, tomllib; tomllib.loads(open('pyproject.toml','rb').read()); json.loads(open('.rehab-lint.json','r',encoding='utf-8').read()); d=json.loads(open('.rehab-baseline.json','r',encoding='utf-8').read()); print('BASELINE_COUNT:', len(d['fingerprints']))"`
  - `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json scripts/claude_adapter.py`
  - `node scripts/comment_rules.ts --strict scripts`
  - `node --test scripts/test_comment_rules.mjs`

#### Task 2B — Wire `.claude/settings.json` Hooks (Strictly Last in CP2)
- **Parallel Group:** Serial Step 2 of CP2 (strictly AFTER Task 2A completes so `.rehab-lint.json` and `.rehab-baseline.json` are already in place before `PreToolUse` and `TaskCompleted` activate!).
- **Owned Files (and ONLY these):**
  - `.claude/settings.json` *(create)*
- **Exact `.claude/settings.json` Contents:**
  ```json
  {
    "hooks": {
      "PreToolUse": [
        {
          "matcher": "Edit|Write|MultiEdit|NotebookEdit|Bash",
          "hooks": [
            {
              "type": "command",
              "command": "python tools/rehab/guard_protected_paths.py"
            }
          ]
        }
      ],
      "TaskCompleted": [
        {
          "hooks": [
            {
              "type": "command",
              "command": "python tools/rehab/anti_slop_lint.py --repo . --changed-only --baseline .rehab-baseline.json --hook-exit-2"
            }
          ]
        }
      ]
    }
  }
  ```
- **Pitfalls & Non-Destruction:** NEVER put `--ratchet-baseline` or `--game-prod` in `.claude/settings.json`. Verify `python scripts/claude_adapter.py check` still passes (it only manages `.claude/agents`, `.claude/commands`, and `.mcp.json`, leaving `.claude/settings.json` untouched).
- **Verification Commands (run separately):**
  - `python -c "import json; d=json.loads(open('.claude/settings.json','r',encoding='utf-8').read()); assert 'PreToolUse' in d['hooks'] and 'TaskCompleted' in d['hooks']; print('SETTINGS_JSON_OK')"`
  - `python tools/rehab/anti_slop_lint.py --repo . --changed-only --baseline .rehab-baseline.json --hook-exit-2`
  - `'{"tool_name":"Edit","tool_input":{"file_path":"scripts/test_l10n_pipeline.py"}}' | python tools/rehab/guard_protected_paths.py`
  - `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json`
  - `python scripts/claude_adapter.py check`
  - `python scripts/check_repository.py`
  - `node scripts/comment_rules.ts --diff pre-rehab/2026-12-06 --why-only`

---

### Checkpoint 3 Tasks — Comment-Slop Verification & Golden Exemplars (Strictly Serialized 3A -> 3B)

#### Task 3A — Comment-Slop Audit Across All Studio Code
- **Parallel Group:** Serial Step 3A (must finish BEFORE Step 3B records exact `file:line` pointers!).
- **Owned Files:** Read-only audit across all 26 files in `scripts/` (edits ONLY if any stray comment slop was introduced in `scripts/` during CP1/CP2).
- **Exact Action:** Run `node scripts/comment_rules.ts --strict scripts` and `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json --json`. Confirm **`0` `SLOP-001` violations** and **`0` `comment_rules.ts` violations** across all 26 studio files. If any stray narration/commented-out code exists, delete it, re-verify, run commit-time `--ratchet-baseline` from the Lead/human terminal, and commit CP3A; if already `0` violations with zero edits, log verified `0 SLOP-001` evidence in `rehab-plan.md` and proceed directly to Step 3B.
- **Exemplar:** `scripts/claude_adapter.py:1-241`.
- **Verification Commands (run separately):**
  - `node scripts/comment_rules.ts --strict scripts`
  - `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json`

#### Task 3B — Polish/Verify 3 Golden Exemplars & Record Exact `file:line` Pointers in `GEMINI.md`
- **Parallel Group:** Strictly serial AFTER Step 3A (line numbers stabilized).
- **Owned Files (and ONLY these):**
  - `GEMINI.md` *(protected path — Lead/human separate-terminal update ONLY!)*
  - Read-only verification of Golden Exemplars: `scripts/claude_adapter.py:1-241`, `scripts/test_claude_adapter.py:1-134`, `scripts/test_wiki_sync.py:1-173` (no edits needed unless a lint check flags them; all three are already clean, `< 250` LOC, 0 `SLOP-001`, 0 `SLOP-002`, 0 `SLOP-003`).
- **Exact Changes:**
  - From a **separate Lead/human terminal outside Claude Code's worker hook** (or Lead-only session with `REHAB_ROLE=lead` spawning zero workers), replace the CP1 placeholder in `GEMINI.md` with exact verified Golden Exemplar `file:line` ranges (`scripts/claude_adapter.py:1-241`, `scripts/test_claude_adapter.py:1-134`, `scripts/test_wiki_sync.py:1-173`).
  - Confirm `GEMINI.md` remains `<= 120` lines AND **`<= 1,200` est. tokens** (`<= 4,800` chars), passes all 8 `test_comment_rules.mjs` assertions, and passes `check_repository.py`.
- **Pitfalls & Non-Destruction:** Because `GEMINI.md` is locked in `protected_paths` since CP2, workers MUST NOT edit `GEMINI.md`. Run `--ratchet-baseline` from the Lead/human terminal at CP3B commit time only if baseline count decreased (otherwise read-only verify exit `0`).
- **Verification Commands (run separately):**
  - `python scripts/model_efficiency.py token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200`
  - `node --test scripts/test_comment_rules.mjs`
  - `python scripts/check_repository.py`
  - `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json`

---

### Checkpoint 4 Tasks — Bounded GC & Deduplication (`7` Studio Files `<= 15`, Serialized per Cognition Rule)

> **Monolith Non-Splitting Rule:** All 16 baselined `SLOP-002` monoliths (`>400` LOC) remain strictly capped via `.rehab-baseline.json` `line_caps` — **DO NOT split monoliths ad-hoc in CP4.** Log top monoliths (`scripts/studio_curator.py` 3,520 LOC, `scripts/studio_orchestrator.py` 2,978 LOC, `scripts/comment_rules.ts` 1,935 LOC, `scripts/check_repository.py` 1,755 LOC, `scripts/grading_rubric.py` 1,538 LOC, `scripts/model_efficiency.py` 1,300 LOC) as future dedicated `/planner` candidates.

#### Task 4A — Deduplicate Grading / Web Quality / Orchestrator (`6` `SLOP-003` blocks across `3` coupled files)
- **Parallel Group:** Group CP4-Wave1 (parallel-safe with Tasks 4B and 4C — strictly disjoint files; the 3 files inside 4A are serialized in ONE task per the Cognition Rule because `web_quality_pipeline.py` and `studio_orchestrator.py` import the shared helper from `grading_rubric.py`).
- **Owned Files (and ONLY these):**
  - `scripts/grading_rubric.py`
  - `scripts/web_quality_pipeline.py`
  - `scripts/studio_orchestrator.py`
- **Exact Changes:**
  1. In `scripts/grading_rubric.py`:
     - Extract `_BASE_3D_CRITICAL_CAP_FLAGS` & `_BASE_3D_OTHER_CAP_FLAGS` shared between `realistic_3d_humanoid` (L157-174) and `stylized_3d_character` (L186-204, inserting `"broken_face_uv_contract"` at index 2) -> removes `SLOP-003` at L190.
     - Extract `_qa_reject_result(domain, anchor, skipped_checks, errors, warnings, qa_passed_raw) -> dict[str, Any]` shared by the 3 reject returns at L1125-1141, L1145-1164, L1188-1204 -> removes `SLOP-003` at L1146 & L1189.
     - Add public helper `allowed_domains_for_role(role_id: Any, artifacts: Any = None) -> set[str] | None` unifying the role-to-domain mapping (`web_app_ui`, `engineering_code`, `writing_narrative_spec`, and visual-asset artifacts branch when `artifacts` is a list).
  2. In `scripts/web_quality_pipeline.py`:
     - Replace `_allowed_domains_for_gate_role` (L387-413) with a call to `gr.allowed_domains_for_role(role_id)` -> removes cross-file `SLOP-003` at L388 (`08db006bfc82` shared with `studio_orchestrator.py:1812`).
     - Extract `_validate_attached_grading_report(...)` unifying `validate_usability_report` panel block (L505-526) and `validate_gate` (L565-588) — and check whether the per-session block at L479-501 can share the same helper -> removes intra-file `SLOP-003` at L565.
  3. In `scripts/studio_orchestrator.py`:
     - Replace `_allowed_domains_for_role` (L1811-1839) with `gr.allowed_domains_for_role(role_id, artifacts)` -> completes cross-file deduplication paired with Step 2.
     - Extract `_motion_stage(triggers: list[str]) -> dict[str, Any]` shared between `PIPELINE_DEFINITIONS["web-marketing"]` (L557; motion stage at L588-599) and `PIPELINE_DEFINITIONS["web-app"]` (L650; motion stage at L681-692) -> removes intra-file `SLOP-003` at L681.
- **Exemplar:** `scripts/claude_adapter.py:1-241`.
- **Pitfalls & Non-Destruction:** Preserve exact return shapes, error strings, and line counts below baseline `line_caps` (`grading_rubric.py <= 1538`, `web_quality_pipeline.py <= 778`, `studio_orchestrator.py <= 2978`). Zero narration comments or docstrings (`comment_rules.ts --strict`).
- **Verification Commands (run separately):**
  - `python -m unittest scripts/test_grading_rubric.py scripts/test_web_quality_pipeline.py scripts/test_studio_orchestrator.py -v`
  - `node scripts/comment_rules.ts --strict scripts/grading_rubric.py scripts/web_quality_pipeline.py scripts/studio_orchestrator.py`

#### Task 4B — Deduplicate `scripts/studio_curator.py` (`9` `SLOP-003` blocks)
- **Parallel Group:** Group CP4-Wave1 (parallel-safe with Tasks 4A and 4C — strictly disjoint file).
- **Owned Files (and ONLY this):**
  - `scripts/studio_curator.py`
- **Exact Changes:**
  1. Extract `_git_remote_error(error: str) -> dict[str, Any]` replacing all 6 identical 12-line error dicts at L526-538, L601-613, L619-631, L634-646, L650-662, L708-720 -> removes 6 `SLOP-003` blocks (`L602, L620, L635, L651, L709, L633`).
  2. Extract `_append_skill_update_finding(...)` unifying pinned-commit behind-HEAD (L1535-1553) and pinned-commit behind-tag (L1554-1572) -> removes `SLOP-003` at L1556.
  3. Extract `_record_skill_check_failure(...)` unifying `check_failed` handling at L1597-1612 and L1628-1643 -> removes `SLOP-003` at L1629.
  4. Extract `_audit_mcp_registry_entry(...)` unifying npm (L2857-2888) and PyPI (L2920-2951) floating/semver checks -> removes `SLOP-003` at L2929.
- **Exemplar:** `scripts/claude_adapter.py:1-241`.
- **Pitfalls & Non-Destruction:** Preserve exact finding keys, severity strings, and summaries tested by `scripts/test_studio_curator.py` (locked in `protected_paths`). Net LOC must stay `<= 3520` (`line_cap`). Zero comments/docstrings.
- **Verification Commands (run separately):**
  - `python -m unittest scripts/test_studio_curator.py -v`
  - `python scripts/studio_curator.py check`
  - `node scripts/comment_rules.ts --strict scripts/studio_curator.py`

#### Task 4C — Deduplicate `scripts/comment_rules.ts` (`1` `SLOP-003` block)
- **Parallel Group:** Group CP4-Wave1 (parallel-safe with Tasks 4A and 4B — strictly disjoint file).
- **Owned Files (and ONLY this):**
  - `scripts/comment_rules.ts`
- **Exact Changes:**
  - Extract local `scanTemplateSegment()` closure inside `scanCLike` unifying the identical 22-line template-literal body scan at L925-946 and L965-986 (shift +1 line if `IGNORED_SUBTREES` added `"tools/rehab/"` in Task 2A) -> removes `SLOP-003`.
- **Exemplar:** `scripts/comment_rules.ts:656-725` (`scanCSharpInterpolatedSegment` closure directly above in the same function).
- **Pitfalls & Non-Destruction:** Preserve exact nested template literal behavior tested by `scripts/test_comment_rules.mjs:228-238` (locked in `protected_paths`). Net LOC must stay `<= 1935`. Zero comments/docstrings.
- **Verification Commands (run separately):**
  - `node --test scripts/test_comment_rules.mjs`
  - `node scripts/comment_rules.ts --strict scripts/comment_rules.ts`

#### Task 4D — Deduplicate Node Skill Test Helper + Update Wiki & CI Script List (`1` cross-file `SLOP-003` block)
- **Parallel Group:** Serial Step CP4-Wave2 AFTER Tasks 4A–4C (sole owner of `wiki/SCRIPTS_AND_FUNCTIONS.md` so no parallel task shares a file!).
- **Owned Files (and ONLY these):**
  - `scripts/skill_test_helpers.mjs` *(create — exports `walkFiles(dir)`)*
  - `scripts/test_design_taste_frontend.mjs` *(import `walkFiles` from `./skill_test_helpers.mjs`, removing L13-28)*
  - `scripts/test_unslop_anything.mjs` *(import `walkFiles` from `./skill_test_helpers.mjs`, removing L13-28)*
  - `wiki/SCRIPTS_AND_FUNCTIONS.md` *(document `scripts/skill_test_helpers.mjs` per `check_repository.py:1435`, and add `allowed_domains_for_role` to `scripts/grading_rubric.py` Public API list from Task 4A)*
  - `.github/workflows/studio-ci.yml` *(add `scripts/skill_test_helpers.mjs` to the `comment_rules.ts --strict` file list at line 79)*
- **Exemplar:** `scripts/test_design_taste_frontend.mjs:1-28`.
- **Pitfalls & Non-Destruction:** Do NOT remove or weaken any test assertions in `test_design_taste_frontend.mjs` or `test_unslop_anything.mjs` (all 20 Node tests must pass). Keep `scripts/skill_test_helpers.mjs` free of narration comments (`comment_rules.ts --strict`).
- **Verification Commands (run separately):**
  - `node --test scripts/test_design_taste_frontend.mjs scripts/test_unslop_anything.mjs scripts/test_comment_rules.mjs`
  - `node scripts/comment_rules.ts --strict scripts`
  - `python scripts/check_repository.py`
  - `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json`

---

## 4. Checkpoints (Atomic, Strictly Ordered, Committed One at a Time)

Execute **strictly one checkpoint at a time**: dispatch workers -> Lead audits `git status --porcelain` & `git diff --name-only` + inspects diffs -> run every verification command separately (no bare `&&`) -> Lead/human terminal `--ratchet-baseline` (CP4, full-repo scan WITHOUT `--changed-only`) -> path-scoped commit (`git add -- <files>`) -> log commit SHA & raw evidence below -> proceed to next checkpoint.

| CP | Scope | Verification Gate (All Exit `0`) | Commit-Time Ratchet | Status & SHA |
|---|---|---|---|---|
| **CP1** | Context & Skills Hygiene (Tasks 1A, 1B, then 1C) | `check_repository.py`, `wiki_sync.py index --check`, `claude_adapter.py check`, `model_efficiency.py` (`audit`, `sync-agents --check`, `token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200`), `studio_curator.py check`, `comment_rules.ts --strict scripts`, `unittest` (161 OK), `node --test` (20 OK) | N/A (`tools/rehab/` installed in CP2) | `[x] done (7e70760)` |
| **CP2** | Mechanical Guardrails in Ratchet Mode (Task 2A, then 2B last) | `py_compile tools/rehab/*.py`, `anti_slop_lint.py --repo . --write-baseline .rehab-baseline.json` (33 fps), read-only `anti_slop_lint.py --repo . --baseline .rehab-baseline.json`, `--hook-exit-2` & `guard_protected_paths.py` allow check, `check_repository.py`, `claude_adapter.py check`, `comment_rules.ts --strict scripts`, `comment_rules.ts --staged`, `comment_rules.ts --diff pre-rehab/2026-12-06 --why-only`, `test_comment_rules.mjs` | Baseline initialized at **33** fps | `[x] done (41b0cac)` |
| **CP3** | 3A Comment-Slop Audit -> 3B Golden Exemplars in `GEMINI.md` (separate Lead/human terminal) | `comment_rules.ts --strict scripts`, `anti_slop_lint.py --repo . --baseline .rehab-baseline.json`, `model_efficiency.py token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200`, `node --test scripts/test_comment_rules.mjs`, `check_repository.py` | Verify `<= 33` fps (0 `SLOP-001`) | `[x] done (e7a3a53)` |
| **CP4** | Bounded Dedup (`7` studio files: Tasks 4A+4B+4C parallel, then 4D serial) | Full `unittest` (161 OK), `node --test` (20 OK), `check_repository.py`, `wiki_sync.py index --check`, `studio_curator.py check`, `studio_orchestrator.py audit-roster/audit-pipelines`, `grading_rubric.py anchors`, `comment_rules.ts --strict scripts`, read-only `anti_slop_lint.py --repo . --baseline .rehab-baseline.json` | Lead/human terminal `--ratchet-baseline` (no `--changed-only`): **33 -> 16** fps (`0 SLOP-003`) | `[x] done (452475f)` |
| **CP5** | **5.1** Worker Mutation Proofs -> **5.2** Clean-Context Blind Evaluator -> **5.3** Delete `.rehab-tmp/`, attach scorecard & archive `rehab-plan.md` to `.archive/rehab-plans/2026-12-06-rehab-plan.md` | All 4 mutation proofs fail on break & pass on reverse; Blind Evaluator passes all gates; clean `git status --porcelain` after archive commit | Read-only check ONLY in 5.2 (NEVER `--ratchet-baseline` in Evaluator) | `[x] done (archived)` |

### Checkpoint 5 Exact Fixed Sequence (Do NOT Reorder)
1. **Step 5.1 — Dedicated Verification Worker Mutation Proof Suite (WITHOUT `REHAB_ROLE=lead`):**
   Dispatch one verification worker (running without `REHAB_ROLE=lead` — preserving Lead zero-edit!) to run every mutation test in §6, record raw exit codes and rule output, apply the **exact reverse edit** (NEVER `git reset`), and confirm clean working tree. Lead inspects `git status --porcelain` and `git diff`.
2. **Step 5.2 — Clean-Context Blind Evaluator (Command-Enabled, Zero Source/Baseline Edits):**
   Confirm persisted baseline metrics are in §1 above, then dispatch ONE clean-context sub-agent **with `run_command` access** (zero worker reasoning traces; strict instruction to make zero edits to any tracked repo file, config, or `.rehab-baseline.json`) to execute:
   - `python tools/rehab/repo_rehab_scan.py . --out-dir .rehab-tmp/after` *(writes gitignored scratch report only)*
   - Full read-only `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json` (**NEVER** pass `--ratchet-baseline` — Evaluator must never mutate `.rehab-baseline.json`!)
   - Full studio governance & test suite (§6 commands, running `unittest` in an unrestricted shell so all 161 tests pass)
   - Emit an honest **Before vs. After Rehab Scorecard** comparing `.rehab-tmp/after/rehab-scan-report.json` + baseline counts against §1.
3. **Step 5.3 — Cleanup & Archive (ONLY AFTER Step 5.2 Completes):**
   - Remove `.rehab-tmp/` completely (`Remove-Item -Recurse -Force .rehab-tmp`).
   - Append the Blind Evaluator's Before vs. After Scorecard to `rehab-plan.md`.
   - Create `.archive/rehab-plans/` and move `rehab-plan.md` into it:
     - `New-Item -ItemType Directory -Force -Path .archive/rehab-plans | Out-Null`
     - `Move-Item rehab-plan.md .archive/rehab-plans/2026-12-06-rehab-plan.md`
   - Confirm `git status --porcelain` shows only `.archive/rehab-plans/2026-12-06-rehab-plan.md` (and zero `.rehab-tmp/` or stray root debt), then commit path-scoped: `git add -- .archive/rehab-plans/2026-12-06-rehab-plan.md`.

---

## 5. How It Runs (Fresh Lead Orchestration Contract)

1. **Preflight:** Read `rehab-plan.md` in full before acting. Verify `git branch --show-current` is `rehab/2026-12-06` (refuse `main`/`master`/`develop`/`release/*`/`staging`), verify `git tag -l "pre-rehab/*"` lists `pre-rehab/2026-12-06`, and verify clean tree (except untracked `rehab-plan.md` until CP5.3).
2. **Zero Product Edits by Lead & Harness-Accurate Protected-Path Unlock Contract:**
   - Lead writes **ZERO** product, skill, test, or linter config code. Lead ONLY updates `rehab-plan.md`, runs verification/git inspection commands, and creates commits.
   - Because `.rehab-lint.json`, `.rehab-baseline.json`, `.claude/settings.json`, `.pre-commit-config.yaml`, `tools/rehab`, locked test suites, `.agents/rules/code-comments.md`, shim docs, `studio/ROSTER.md`, `PRODUCTION.md`, and canonical `GEMINI.md` are locked in `protected_paths` against workers — and Claude Code `PreToolUse` hooks inherit session startup env rather than in-session `export` — perform Lead-only protected-path operations (CP3B `GEMINI.md` exemplar updates, commit-time `--ratchet-baseline`, or reverting rogue protected-file diffs) from a **separate Lead/human terminal outside Claude Code's worker hook** (or a dedicated Lead-only session with `REHAB_ROLE=lead` that spawns zero workers). Workers MUST NEVER set `REHAB_ROLE=lead`.
3. **Strict Worker Briefs (Rehab Task Ownership Overrides Role `write_globs`):** Dispatch parallel file-disjoint tasks simultaneously with explicit briefs naming: scope, **owned files and ONLY those** (treat `rehab-plan.md` Owned Files as authoritative rather than `@studio_curator` profile `write_globs`, which omit `studio/toolkit_catalog.json` and `scripts/test_studio_orchestrator.py`), Golden Exemplar `file:line`, dual comment policy (`comment_rules.ts --strict` + `anti_slop_lint.py`), Engine Non-Destruction Contract, verification commands, and explicit bans on setting `REHAB_ROLE=lead`, running `git`, editing `rehab-plan.md`, touching `protected_paths`, or weakening tests.
4. **Primary Cross-Harness Read-Write Gate:** After EVERY worker returns, Lead runs `git status --porcelain` and `git diff --name-only` and inspects actual diffs. Immediately reject/revert any edit outside the worker's owned files or inside `protected_paths`.
5. **Sole Committer (Path-Scoped Only) & Commit-Time Ratchet:** Commit ONLY via `git add -- <explicit-owned-files>` (NEVER `git add -A` or `git add .`). Run full-repo `--ratchet-baseline` (without `--changed-only`) ONLY at checkpoint commit time after all tests and read-only lint checks pass — NEVER inside worker hooks or Blind Evaluation.
6. **Dynamic Amendment:** Record any unplanned finding or file touch in `rehab-plan.md` BEFORE dispatching a worker.
7. **Bounded Handoff Cap:** Stop and hand off to a fresh Lead session when harness context reaches **~50% OR after at most 2 checkpoints / 8 worker dispatches (whichever comes first)**. Update the checkpoint table in `rehab-plan.md` before stopping.

---

## 6. The Proof (Verification Commands & Worker Mutation Matrix)

### Authoritative Verification Commands (Run Separately — Zero Bare `&&` Chains)
```powershell
python scripts/check_repository.py
python scripts/wiki_sync.py index --check
python scripts/model_efficiency.py audit
python scripts/model_efficiency.py sync-agents --check
python scripts/model_efficiency.py token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200
python scripts/studio_orchestrator.py audit-roster --format json
python scripts/studio_orchestrator.py audit-pipelines --format json
python scripts/grading_rubric.py anchors --format json
python scripts/claude_adapter.py check
python scripts/studio_curator.py check
python scripts/web_quality_pipeline.py audit-contrast --fg "#1a1a1a" --bg "#ffffff"
python -m unittest discover -s scripts -p "test_*.py" -v
node scripts/comment_rules.ts --strict scripts
node scripts/comment_rules.ts --staged
node --test scripts/test_design_taste_frontend.mjs scripts/test_unslop_anything.mjs scripts/test_comment_rules.mjs
node scripts/comment_rules.ts --diff pre-rehab/2026-12-06 --why-only
python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json
```

### Worker Mutation Proof Matrix (Step 5.1 — Executed WITHOUT `REHAB_ROLE=lead`; Exact Reverse Edit, NEVER `git reset`)

| # | Rule / Guard | 1-Line Deliberate Break / Probe | Expected Failing Command & Output | Exact Reverse & Green Check |
|---|---|---|---|---|
| **M1** | `SLOP-001` & `comment_rules.ts` | Prepend `# Initialize temporary value` as line 1 of `scripts/test_l10n_pipeline.py` (234 LOC `< 400`, not in `protected_paths`, isolates `SLOP-001` cleanly without bumping a `SLOP-002` cap) | `python tools/rehab/anti_slop_lint.py --repo . --changed-only --baseline .rehab-baseline.json --hook-exit-2` exits **`2`** with **`[SLOP-001]`** on `stderr`; `node scripts/comment_rules.ts --strict scripts/test_l10n_pipeline.py` exits **`1`** with `no-line-comment` | Delete injected line 1 from `scripts/test_l10n_pipeline.py`; confirm both commands exit **`0`** and `git diff -- scripts/test_l10n_pipeline.py` is empty |
| **M2** | `ARCH-001` (`layers` + `internal_prefixes`) | Create temporary file `src/types/_rehab_arch_probe.ts` containing `import { x } from "@/ui/view";` | `python tools/rehab/anti_slop_lint.py --repo . --changed-only --baseline .rehab-baseline.json --hook-exit-2` exits **`2`** with **`[ARCH-001]`** (`'types' imports higher layer 'ui'`) on `stderr` | Delete `src/types/_rehab_arch_probe.ts` and remove empty `src/types/` and `src/`; confirm command exits **`0`** |
| **M3** | `guard_protected_paths.py` (Locked Edit + Locked Bash) | PowerShell 5.1 single-quoted JSON piping:<br>`'{"tool_name":"Edit","tool_input":{"file_path":"GEMINI.md"}}' \| python tools/rehab/guard_protected_paths.py`<br>`'{"tool_name":"Bash","tool_input":{"command":"python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json --ratchet-baseline"}}' \| python tools/rehab/guard_protected_paths.py` | Both exit **`2`** with **`[RW-GUARD]`** on `stderr` | No repo files mutated; confirm `git status --porcelain` unchanged |
| **M4** | `guard_protected_paths.py` (Allowed Path Negative Proof) | PowerShell 5.1 single-quoted JSON piping:<br>`'{"tool_name":"Edit","tool_input":{"file_path":"scripts/test_l10n_pipeline.py"}}' \| python tools/rehab/guard_protected_paths.py` | Exits **`0`** with empty `stderr` | No repo files mutated |
| **M5** | `ARCH-002`, `GAME-001`–`GAME-004` | **N/A (`game_prod: false`)** — Non-game Web & App Production Studio template; verified in `.rehab-lint.json` (`"game_prod": false`). | N/A | N/A |

---

## 7. Cold Plan Audit Log & Session 2 Handover

### Cold Plan Audit Findings & Inline Resolutions (`Cold Plan Auditor` — 2026-12-07)
All findings from the fresh read-only Cold Plan Audit were applied directly into Sections 1–6 above:
1. **`GEMINI.md` 1,200-Token Budget Headroom (Critical — Resolved in Task 1B & CP3B):** Measured `GEMINI.md` at `4,757` chars (`1,190` est. tokens; only `43` chars below the `4,800`-char / `1,200`-token ceiling). Updated Task 1B's target to **`<= 4,580` normalized chars (`<= 1,145` tokens)** so CP3B's Golden Exemplar `file:line` insertion (`~105` chars) stays safely under `1,200` tokens.
2. **Missing Inbound References & Role `write_globs` Conflict (Critical — Resolved in Task 1C & §5):** Added `studio/ROSTER.md:6` (`5 core` -> `7 core`, adding `planner`, `gc-sweeper`) and `THIRD_PARTY_NOTICES.md:28` to Task 1C Owned Files and §2 Must-Read; clarified in §5.3 that rehab workers follow `rehab-plan.md` Owned Files rather than `@studio_curator` profile `write_globs`.
3. **Task 1A Template Mismatches & `MD_FILENAME_RE` Trap (Resolved in Task 1A):** Added explicit adaptations for `gc-sweeper` (`.agents/skills.json` -> `studio/toolkit_catalog.json`, reconcile comment guidance with `comment_rules.ts`), `planner` (replace 3D/game examples with web/app equivalents, add studio `Raw Starting Material` / `Unprompted Expert Practices` / `External Ground-Truth Oracles`), and fenced-code wrapping for prefixed `.md` paths (`check_repository.py:853-863`).
4. **`tools/rehab/` Conflict With `comment_rules.ts --staged` (Critical — Resolved in Task 2A & AC3/§6):** Added `"tools/rehab/"` to `IGNORED_SUBTREES` in `scripts/comment_rules.ts:140-144` during Task 2A (before generating `.rehab-baseline.json`), and added `comment_rules.ts --staged` + `test_comment_rules.mjs` verification in CP2/§6.
5. **Expanded `protected_paths` Coverage (Safety — Resolved in Task 2A & §5.2):** Added `scripts/test_grading_rubric.py`, `scripts/test_web_quality_pipeline.py`, `scripts/test_wiki_sync.py`, `AGENTS.md`, `CLAUDE.md`, `.cursorrules`, `PRODUCTION.md`, and `studio/ROSTER.md` to `.rehab-lint.json` `protected_paths`.
6. **Sandboxed `$REHAB_KIT_DIR` Access & Tool Honesty (Resolved in §2, Task 2A/2B, AC3):** Documented using `read_file` + `write_file` (or unrestricted shell) for copying `$REHAB_KIT_DIR` files; removed unrunnable `ruff`/`mypy`/`pre-commit` claims in AC3 in favor of `py_compile`, JSON/TOML parsing, direct `anti_slop_lint.py` hook-command verification, and CP2 `--hook-exit-2` / `guard_protected_paths.py` smoke checks.
7. **CP4 Line-Reference Accuracy (Resolved in Task 4A & Task 4B):** Corrected `"web-site"` -> **`"web-marketing"`** (`scripts/studio_orchestrator.py:557`), noted `web_quality_pipeline.py:479-501` alongside `L505-526`/`L565-588`, clarified `studio_orchestrator.py:1811-1839` shares cross-file deduplication with `web_quality_pipeline.py:388`, and clarified `studio_curator.py:633` vs `L634-646`.
8. **CP5 & M1 Operational Polish (Resolved in CP5.2, CP5.3, M1, M3/M4):** Clarified Blind Evaluator in Step 5.2 runs with `run_command` access (zero edits to tracked files/baseline; scratch `.rehab-tmp/after/` only; unrestricted shell for `161/161` Python tests); added `New-Item -ItemType Directory -Force -Path .archive/rehab-plans` before `Move-Item` in Step 5.3; switched M1 target to `scripts/test_l10n_pipeline.py` (234 LOC `< 400`, isolating `[SLOP-001]` without hitting a `SLOP-002` cap); added exact PowerShell 5.1 single-quoted JSON commands for M3/M4.

### Session 2 Fresh Lead Handover
- **Start State:** Branch `rehab/2026-12-06`, rollback tag `pre-rehab/2026-12-06` (`ff02d1c`), `.rehab-tmp/` excluded in `info/exclude`, `rehab-plan.md` audited and ready at repo root (`git status --porcelain` shows only `?? rehab-plan.md`).
- **First Action for Session 2:** Read `rehab-plan.md` in full, verify `git branch --show-current` == `rehab/2026-12-06`, then execute **Checkpoint 1** (Tasks `1A` and `1B` in parallel -> verify -> Task `1C` serial -> verify -> path-scoped commit -> log SHA).

### Session 2 Execution Log & Session 3 Handover (`2026-12-06`)
- **CP1 Commit (`7e70760` — 24 path-scoped files):**
  - Wave 1 (`1A` + `1B` parallel): Created `.agents/skills/planner/SKILL.md`, `.agents/skills/gc-sweeper/SKILL.md`, and 2-line `.cursorrules`; tightened `GEMINI.md` to `32` lines / `4,541` normalized chars / `1,136` est. tokens (reserving `259` chars headroom below `4,800` chars / `1,200` tokens for CP3B Golden Exemplar `file:line` pointers).
  - Wave 2 (`1C` serial): Registered `planner` & `gc-sweeper` across `.gemini/agents/{production_orchestrator,studio_curator,web_designer,app_designer}.md`, `scripts/check_repository.py`, `studio/toolkit_catalog.json` (`54` workspace skills, `7` core skills), `studio/ROSTER.md`, `THIRD_PARTY_NOTICES.md`, `wiki/{SKILLS,README,TOOLS_AND_MCP}.md`, `README.md`, `scripts/test_studio_curator.py`, `scripts/test_studio_orchestrator.py`, and CLI-synced `.claude/agents/*.md` + `wiki/{COMMANDS_AND_SKILL_CALLS,AGENT_CATALOG}.md`.
  - Raw CP1 Verification (all exit `0`): `check_repository.py` (`Repository checks passed`), `wiki_sync.py index --check` (`stale: false`), `claude_adapter.py check` (`31` generated, `0` drift), `model_efficiency.py audit` (`27` profiles, `0` errors), `sync-agents --check` (`0` drifted), `token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200` (`GEMINI.md: 1136`, `max_agent: 437`), `studio_curator.py check` (`verdict: PASS`, `0` P0, `0` P1, `54` skills), `node scripts/comment_rules.ts --strict scripts` (`26` files, `0` violations), `python -m unittest discover -s scripts -p "test_*.py"` (`161` tests OK in `83.845s`), `node --test scripts/test_design_taste_frontend.mjs scripts/test_unslop_anything.mjs scripts/test_comment_rules.mjs` (`20/20` pass), `node scripts/comment_rules.ts --staged` (`3` files, `0` violations).
- **CP2 Commit (`41b0cac` — 10 path-scoped files):**
  - Task `2A` (serial): Installed verbatim `tools/rehab/{repo_rehab_scan,anti_slop_lint,_code_lexer,guard_protected_paths}.py`, added `"tools/rehab/",` to `IGNORED_SUBTREES` in `scripts/comment_rules.ts` (now `1,936` lines), wrote `.rehab-lint.json`, `pyproject.toml`, `.pre-commit-config.yaml`, and generated `.rehab-baseline.json` (`33` fingerprints: `0 SLOP-001`, `16 SLOP-002` with `line_caps` including `scripts/comment_rules.ts: 1936`, `17 SLOP-003`).
  - Task `2B` (serial last): Wired `.claude/settings.json` (`PreToolUse` `guard_protected_paths.py` + `TaskCompleted` `--changed-only --hook-exit-2`).
  - Raw CP2 Verification (all exit `0`): `py_compile tools/rehab/*.py`, `tomllib.load` + JSON validation (`BASELINE_COUNT: 33`), `anti_slop_lint.py --repo . --baseline .rehab-baseline.json` (`PASS (0 error(s))`), `--changed-only --hook-exit-2` (`PASS (0 error(s))`), allowed-path `guard_protected_paths.py` smoke check (`scripts/test_l10n_pipeline.py` -> exit `0`), `claude_adapter.py check`, `check_repository.py`, `studio_curator.py check` (`verdict: PASS`), `comment_rules.ts --strict scripts` (`26` files, `0` violations), `node --test scripts/test_comment_rules.mjs` (`12/12` pass), `comment_rules.ts --diff pre-rehab/2026-12-06 --why-only` (`0` violations), `comment_rules.ts --staged` (`1` file, `0` violations).
  - *Verification one-liner note:* Use `tomllib.load(open('pyproject.toml','rb'))` (not `tomllib.loads` with `'rb'`, since `loads` expects `str`).
- **Start State & First Action for Session 3 Fresh Lead:**
  - Branch `rehab/2026-12-06` at `41b0cac` above `pre-rehab/2026-12-06` (`ff02d1c`); working tree clean except untracked `rehab-plan.md` (Rule #7 cap of 2 checkpoints reached cleanly).
  - Execute **Checkpoint 3** (`3A` read-only comment-slop audit across `scripts/` -> `3B` update `GEMINI.md` Golden Exemplar `file:line` pointers via a **separate Lead/human terminal outside Claude Code's worker hook** since `GEMINI.md` is now locked in `protected_paths`, keeping `GEMINI.md <= 1,200` est. tokens / `<= 4,800` chars and passing all 8 `test_comment_rules.mjs` checks -> commit `3B` path-scoped) -> **Checkpoint 4** (Tasks `4A`+`4B`+`4C` parallel -> Task `4D` serial; note `scripts/comment_rules.ts` line numbers below L141 shifted `+1` when `"tools/rehab/",` was inserted in CP2 -> verify all suites green -> run full-repo `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json --ratchet-baseline` from Lead/human terminal without `--changed-only` shrinking `.rehab-baseline.json` **33 -> 16** (`0 SLOP-003`) -> path-scoped commit). Then stop after CP4 and hand off to Session 4 for Checkpoint 5!

### Session 3 Execution Log & Session 4 Handover (`2026-12-07`)
- **CP3 Commit (`e7a3a53` — `GEMINI.md` path-scoped):**
  - Task `3A` (read-only audit): `node scripts/comment_rules.ts --strict scripts` (`OK (26 file(s) checked, 0 violations)`), `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json` (`PASS (0 error(s))`), and verified Golden Exemplars (`scripts/claude_adapter.py:1-241`, `scripts/test_claude_adapter.py:1-134`, `scripts/test_wiki_sync.py:1-173`) clean (`[]`).
  - Task `3B` (Lead protected-path update outside worker hook): Replaced `<CP3B>` in `GEMINI.md` with exact Golden Exemplar `file:line` pointers (`32` lines, `4,643` chars, `1,161` est. tokens <= `1,200` cap).
  - Raw CP3 Verification (all exit `0`): `token-report` (`GEMINI.md: 1161`, `max_agent: 437`, `errors: []`), `node --test scripts/test_comment_rules.mjs` (`12/12` pass including all 8 `GEMINI.md` regexes), `check_repository.py` (`Repository checks passed`), `anti_slop_lint.py --repo . --baseline .rehab-baseline.json` (`PASS (0 error(s))`), `comment_rules.ts --strict scripts` (`26` files, `0` violations), `comment_rules.ts --diff pre-rehab/2026-12-06 --why-only` (`0` violations), `comment_rules.ts --staged` (`0` violations).
- **CP4 Commit (`452475f` — 11 path-scoped files):**
  - Wave 1 (`4A` + `4B` + `4C` parallel):
    - `4A`: Extracted `_BASE_3D_CRITICAL_CAP_FLAGS`, `_BASE_3D_OTHER_CAP_FLAGS`, public `allowed_domains_for_role`, and `_qa_reject_result` in `scripts/grading_rubric.py` (`1538 -> 1528` LOC); replaced `_allowed_domains_for_gate_role` and extracted `_validate_attached_grading_report` across all 3 grading blocks in `scripts/web_quality_pipeline.py` (`778 -> 750` LOC); extracted `_motion_stage` and replaced `_allowed_domains_for_role` in `scripts/studio_orchestrator.py` (`2978 -> 2939` LOC).
    - `4B`: Extracted `_git_remote_error`, `_compare_pinned_commit_against_remote`, `_record_skill_check_failure`, and `_audit_mcp_registry_version` in `scripts/studio_curator.py` (`3520 -> 3485` LOC, preserving exact npm vs PyPI strings).
    - `4C`: Extracted local `scanTemplateSegment` closure in `scripts/comment_rules.ts` (`1936 -> 1919` LOC).
  - Wave 2 (`4D` serial): Created `scripts/skill_test_helpers.mjs` (`19` LOC, exporting `walkFiles`), updated `scripts/test_design_taste_frontend.mjs` (`182` LOC) and `scripts/test_unslop_anything.mjs` (`203` LOC) to import it, updated `wiki/SCRIPTS_AND_FUNCTIONS.md` (`allowed_domains_for_role` + `scripts/skill_test_helpers.mjs`), and added `scripts/skill_test_helpers.mjs` to `.github/workflows/studio-ci.yml:79`.
  - Raw CP4 Verification (all exit `0`): `anti_slop_lint.py --repo . --json` (`16 SLOP-002`, **`0 SLOP-001`**, **`0 SLOP-003`**), `check_repository.py` (`Repository checks passed`), `wiki_sync.py index --check` (`stale: false`), `model_efficiency.py audit` (`27` profiles, `0` errors), `sync-agents --check` (`0` drifted), `token-report` (`GEMINI.md: 1161`, `max_agent: 437`), `studio_orchestrator.py audit-roster` & `audit-pipelines` (`valid: true`), `grading_rubric.py anchors` (`5` domains OK), `claude_adapter.py check` (`31` generated, `0` drift), `studio_curator.py check` (`verdict: PASS`, `0` P0, `0` P1), `web_quality_pipeline.py audit-contrast` (`PASS`), `python -m unittest discover -s scripts -p "test_*.py" -v` (`161` tests OK in `85.484s`), `node scripts/comment_rules.ts --strict scripts` (`27` files, `0` violations), `node --test scripts/test_design_taste_frontend.mjs scripts/test_unslop_anything.mjs scripts/test_comment_rules.mjs` (`20/20` pass), `comment_rules.ts --diff pre-rehab/2026-12-06 --why-only` (`0` violations), `comment_rules.ts --staged` (`8` files, `0` violations).
  - Commit-Time Full-Repo Ratchet (`--ratchet-baseline` without `--changed-only`): `anti_slop_lint: PASS (0 error(s)) (baseline shrunk: 33 -> 16)`. Tightened `.rehab-baseline.json` `line_caps`: `scripts/comment_rules.ts: 1919`, `scripts/grading_rubric.py: 1528`, `scripts/studio_curator.py: 3485`, `scripts/studio_orchestrator.py: 2939`, `scripts/web_quality_pipeline.py: 750` (all `16` `SLOP-002` monoliths retained, `0 SLOP-003`).
- **Logged Future `/planner` Monolith Candidates (NOT split in CP4 per Non-Splitting Rule):**
  - `scripts/studio_curator.py` (`3,485` LOC), `scripts/studio_orchestrator.py` (`2,939` LOC), `scripts/comment_rules.ts` (`1,919` LOC), `scripts/check_repository.py` (`1,757` LOC), `scripts/grading_rubric.py` (`1,528` LOC), `scripts/model_efficiency.py` (`1,300` LOC).
- **Start State & First Action for Session 4 Fresh Lead:**
  - Branch `rehab/2026-12-06` at `452475f` above `pre-rehab/2026-12-06` (`ff02d1c`); working tree clean except untracked `rehab-plan.md` (Rule #7 2-checkpoint cap reached cleanly).
  - Execute **Checkpoint 5** strictly in fixed order: **5.1** dedicated verification worker (WITHOUT `REHAB_ROLE=lead`) runs mutation proofs M1–M4 and applies exact reverse edits -> **5.2** clean-context Blind Evaluator (command-enabled, zero edits to tracked files/baseline; writes only `.rehab-tmp/after/` and runs read-only `anti_slop_lint.py` + unrestricted full suites) emits Before vs. After scorecard -> **5.3** remove `.rehab-tmp/`, append scorecard to `rehab-plan.md`, move `rehab-plan.md` to `.archive/rehab-plans/2026-12-06-rehab-plan.md`, and commit path-scoped.

---

## 8. Session 4 Execution Log & Blind Evaluator Scorecard (2026-12-07)

### Step 5.1 — Dedicated Worker Mutation Proofs (M1–M5, Without `REHAB_ROLE=lead`)
- **Environment check:** `REHAB_ROLE=[]`, `REHAB_PROTECTED_PATHS=[]` (exit `0`).
- **Runner note:** PowerShell 5.1 `run_command` reports wrapper exit code `1` whenever a native command exits non-zero; post-suite diagnostic `Write-Output "PY_LASTEXITCODE=$LASTEXITCODE"` on M3 directly confirmed Python returned `$LASTEXITCODE=2` (matching `tools/rehab/anti_slop_lint.py:380` and `tools/rehab/guard_protected_paths.py:76`, which both write to `sys.stderr` and return `2`).

| # | Rule / Guard | Probe & Expected Failure | Observed Failure Output & Exit | Exact Reverse & Green Confirmation |
|---|---|---|---|---|
| **M1** | `SLOP-001` & `comment_rules.ts` | Prepend `# Initialize temporary value` to `scripts/test_l10n_pipeline.py` (`234` CRLF lines) | `anti_slop_lint.py --repo . --changed-only --baseline .rehab-baseline.json --hook-exit-2` -> native `2` (`run_command` `1`): `[SLOP-001] scripts/test_l10n_pipeline.py:1 -- AI comment slop (narration): # Initialize temporary value`; `node scripts/comment_rules.ts --strict scripts/test_l10n_pipeline.py` -> exit `1`: `[no-line-comment]` | Exact reverse `edit_file` restored `scripts/test_l10n_pipeline.py` (`234` CRLF, `0` LF, empty `git diff`); both commands re-ran with exit `0` |
| **M2** | `ARCH-001` (`layers` + `internal_prefixes`) | Create `src/types/_rehab_arch_probe.ts` with `import { x } from "@/ui/view";` | `anti_slop_lint.py --repo . --changed-only --baseline .rehab-baseline.json --hook-exit-2` -> native `2` (`run_command` `1`): `[ARCH-001] src/types/_rehab_arch_probe.ts:1 -- Backward layer import: 'types' imports higher layer 'ui' (@/ui/view)` | Deleted probe file and removed empty `src/types/` and `src/` (`Test-Path src` = `False`); re-running `anti_slop_lint.py` exited `0` |
| **M3** | `guard_protected_paths.py` (Locked Edit + Locked Bash) | Pipe Edit JSON on `GEMINI.md` and Bash JSON on `--ratchet-baseline` | Edit `GEMINI.md` -> `PY_LASTEXITCODE=2` (`run_command` `1`): `[RW-GUARD] Blocked write to protected path 'gemini.md' -- matched 'gemini.md'.`<br>Bash `--ratchet-baseline` -> `PY_LASTEXITCODE=2` (`run_command` `1`): `[RW-GUARD] Blocked shell mutation targeting protected path '.rehab-baseline.json' -- matched '.rehab-baseline.json'.` | Zero repo files mutated; `git status --porcelain` unchanged |
| **M4** | `guard_protected_paths.py` (Allowed Path) | Pipe Edit JSON on `scripts/test_l10n_pipeline.py` | Exit `0` with empty `stdout` and `stderr` | Zero repo files mutated |
| **M5** | `ARCH-002`, `GAME-001`–`GAME-004` | Read `.rehab-lint.json` `"game_prod": false` | N/A (`game_prod: false`) | Confirmed in `.rehab-lint.json` |

- **Lead Post-5.1 Audit:** `git status --porcelain` = `?? rehab-plan.md`; `git diff` empty; `git diff -- scripts/test_l10n_pipeline.py` empty; `Test-Path src` = `False`; `scripts/test_l10n_pipeline.py` = `CRLF: 234 LF_ONLY: 0`; `.rehab-baseline.json` SHA-256 = `C5ADFCB39C9E0C5AA5823D2F63AFAE97C8E58D00E25042FAF5B69B297C2CB4B8` (unchanged).

---

### Step 5.2 — Clean-Context Blind Evaluator Before vs. After Scorecard
- **Overall Evaluator Verdict:** **PASS** *(with explicit scope caveats, `16` grandfathered `SLOP-002` monoliths in `.rehab-baseline.json`, and `ruff`/`mypy`/`pre-commit` CLIs absent locally)*.
- **Baseline Immutability Confirmed:** Zero tracked edits and zero `--ratchet-baseline` calls; `.rehab-baseline.json` SHA-256 remained `C5ADFCB39C9E0C5AA5823D2F63AFAE97C8E58D00E25042FAF5B69B297C2CB4B8` before and after Step 5.2, and `git status --porcelain` remained `?? rehab-plan.md`.

#### Raw `repo_rehab_scan.py` Comparison Table
> **Scope Caveat:** The **Before** snapshot ran prior to `.rehab-lint.json`, scanning gitignored `product/web/` (including `.next-e2e/`) and vendored third-party skill packages. The **After** scan (`python tools/rehab/repo_rehab_scan.py . --out-dir .rehab-tmp/after`) honors `.rehab-lint.json` `exclude_paths` (`tools/rehab/**`, `tools/web-ecosystem/**`, `product/web/**`, `.agents/skills/{design-taste-frontend,unslop-anything,skill-creator,webapp-testing,mcp-builder,web-quality-audit/scripts}/**`, `**/*.generated.*`, `**/*.d.ts`, `**/*.min.*`). Raw count reductions reflect both exclusion scoping and studio remediation (isolated below).

| Metric | Before (Unfiltered) | After (`.rehab-lint.json` Scoped) | Delta / Notes |
|---|---:|---:|---|
| `file_count` | `1858` | `336` | `-1522` (excludes `product/web/**` & vendored packages) |
| `global_curated_skill_count` | `358` | `358` | `0` |
| `repo_skills_count` (`repo_skills` inventory) | `83` | `85` | `+2` (`54` skills + `1` rule + `3` commands + `27` `.claude/agents`) |
| `linters_found` | `["product/web/tsconfig.json"]` | `[".pre-commit-config.yaml", "pyproject.toml"]` | `product/web/**` excluded; root Python linter & pre-commit configs added |
| `hooks_found` | `[]` | `[".claude/settings.json", ".pre-commit-config.yaml"]` | `+2` deterministic guard/lint hook configs |
| `AGENTS.md` | `7` lines / `380` B / `95` est_tokens | `7` lines / `380` B / `95` est_tokens | Unchanged |
| `CLAUDE.md` | `1` line / `12` B / `3` est_tokens | `1` line / `12` B / `3` est_tokens | Unchanged (`@GEMINI.md`) |
| `GEMINI.md` (raw scanner) | `33` lines / `4794` B / `1198` est_tokens | `32` lines / `4681` B / `1170` est_tokens | `-1` line, `-113` B, `-28` est_tokens |
| `.cursorrules` | absent | `2` lines / `82` B / `20` est_tokens | Added thin shim pointing to `GEMINI.md` |
| `total_code_lines` | `73563` | `22714` | `-50849` (reflects `exclude_paths` + studio deduplication) |
| `total_slop_comments` | `151` | `0` | `-151` (`151` were in excluded `product/web/` or vendored code; `0` in studio) |
| `total_commented_code_lines` | `7` | `0` | `-7` |
| `monoliths_over_400_loc_total` | `41` | `16` | `-25` (studio `SLOP-002` count unchanged at `16`) |
| `cross_file_duplicate_clusters` | `48` | `0` | `-48` (excludes vendored/web + eliminates `2` studio cross-file clusters) |
| `game_prod_hazards_total` | `0` | `0` | `0` |

#### Apples-to-Apples Studio-Scoped Comparison Table

| Dimension | Before (Studio-Scoped) | After (Studio-Scoped) | Delta / Notes |
|---|---:|---:|---|
| `anti_slop_lint.py` (all tracked files pre-exclusion) | `289` (`221` SLOP-001, `37` SLOP-002, `31` SLOP-003, `0` SLOP-004/ARCH) | N/A (`256` vendored findings excluded via `.rehab-lint.json`) | Vendored third-party packages moved to `.rehab-lint.json` `exclude_paths` |
| `anti_slop_lint.py` (studio-scoped, no baseline) | `33` findings | `16` findings | **`-17` (`-51.5%`)** |
| — `SLOP-001` (narration / banner / commented code) | `0` | `0` | `0` (clean across all `27` files in `scripts/`) |
| — `SLOP-002` (>400 LOC monoliths in `scripts/`) | `16` (`21,112` LOC) | `16` (`20,986` LOC) | `0` count (`-126` net LOC; all `16` grandfathered with `line_caps`) |
| — `SLOP-003` (duplicate blocks: cross + intra-file) | `17` (`2` cross + `15` intra across `7` files) | `0` | **`-17` (`100%` eliminated)**; `scripts/skill_test_helpers.mjs` extracted |
| — `SLOP-004` / `ARCH-001` / `ARCH-002` / `GAME-*` | `0` | `0` | `0` |
| `.rehab-baseline.json` fingerprints | `33` | `16` | **`-17` ratcheted** (`16` `SLOP-002` fingerprints + `line_caps` only) |
| `GEMINI.md` (`model_efficiency.py` budget check) | `4757` norm. chars / `1190` est. tokens | `4643` LF chars / `1161` est. tokens | `-114` chars / `-29` tokens (`<= 1200` cap) |
| Context shims (`.cursorrules`, `AGENTS.md`, `CLAUDE.md`) | `AGENTS.md` (7L), `CLAUDE.md` (1L), `.cursorrules` absent | `AGENTS.md` (7L/94t), `CLAUDE.md` (1L/3t), `.cursorrules` (2L/20t) | `.cursorrules` shim added; `0` `SLOP-004` |
| Workspace skills / core shared workflows | `52` skills / `5` core workflows | `54` skills / `7` core workflows | `+2` (`planner`, `gc-sweeper`); `27` role + `7` core + `20` vendored |
| Linters & guardrails configured | `product/web/tsconfig.json` only; `0` hooks | `pyproject.toml`, `.pre-commit-config.yaml`, `.rehab-lint.json`, `.claude/settings.json` | Deterministic `PreToolUse` & `TaskCompleted` hooks active |
| `studio_curator.py check` | PASS (`0` P0, `0` P1, `3` P2) | PASS (`0` P0, `0` P1, `3` P2, `0` P3) | `27` agents, `54` skills, `12` submodules, `3` MCPs, `7` CI actions |
| Python unit test suite (`scripts/test_*.py`) | `161` passing | `161` passing | `0` regressions (`91.175s`) |
| Node.js test suite (`*.mjs`) | `20` passing | `20` passing | `0` regressions (`3084.68ms`) |

#### Blind Evaluator Verification Command Exit-Code Table

| # | Command | Exit Code | Key Observed Output / Counts |
|---:|---|---:|---|
| 1 | `python tools/rehab/repo_rehab_scan.py . --out-dir .rehab-tmp/after` | `0` | `file_count: 336`, `total_code_lines: 22714`, `monoliths_over_400_loc_total: 16`, `cross_file_duplicate_clusters: 0` |
| 2 | `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json` | `0` | `anti_slop_lint: PASS (0 error(s))` |
| 3 | `python tools/rehab/anti_slop_lint.py --repo . --json` | `1` | JSON array of `16` grandfathered `SLOP-002` monoliths (`0` `SLOP-001`, `0` `SLOP-003`, `0` `SLOP-004`, `0` `ARCH-001`, `0` `ARCH-002`, `0` `GAME-*`) |
| 4 | `python scripts/check_repository.py` | `0` | `Repository checks passed` |
| 5 | `python scripts/wiki_sync.py index --check` | `0` | `"page": "wiki/COMMANDS_AND_SKILL_CALLS.md"`, `"stale": false`, `"updated": false`, `"missing_blocks": []` |
| 6 | `python scripts/model_efficiency.py audit` | `0` | `"valid": true`, `"policy": "gemini_first_adaptive"`, `"profiles_audited": 27`, `"deprecated_pins": []`, `"errors": []` |
| 7 | `python scripts/model_efficiency.py sync-agents --check` | `0` | `"valid": true`, `"mode": "adaptive_inherit"`, `"profiles_checked": 27`, `"drifted_count": 0`, `"errors": []` |
| 8 | `python scripts/model_efficiency.py token-report --max-agent-tokens 800 --max-gemini-md-tokens 1200` | `0` | `"valid": true`, `GEMINI.md`: `1161` tokens (`<= 1200`), `AGENTS.md`: `94`, `CLAUDE.md`: `3`, max agent `437` (`<= 800`), `"errors": []` |
| 9 | `python scripts/studio_orchestrator.py audit-roster --format json` | `0` | `"valid": true`, `"total_agents": 27`, `"writer_agents": 20`, `"read_only_agents": 7`, `"errors": []` |
| 10 | `python scripts/studio_orchestrator.py audit-pipelines --format json` | `0` | `"valid": true`, `"unmapped_skills": []`, `"unreferenced_mcps": []`, `"errors": []`, `"warnings": []` |
| 11 | `python scripts/grading_rubric.py anchors --format json` | `0` | `"schema_version": "1.0.0"`, `5` domains, `31` `hard_cap_defects` |
| 12 | `python scripts/claude_adapter.py check` | `0` | `{"generated": 31, "drift": [], "stale": []}` |
| 13 | `python scripts/studio_curator.py check` | `0` | `"verdict": "PASS"`, `"p0_blocking": 0`, `"p1_high": 0`, `"p2_routine": 3`, `"p3_advisory": 0` |
| 14 | `python scripts/web_quality_pipeline.py audit-contrast --fg "#1a1a1a" --bg "#ffffff"` | `0` | `Verdict: PASS` (`ratio=17.4`, `minimum=4.5`) |
| 15 | `python -m unittest discover -s scripts -p "test_*.py" -v` | `0` | `Ran 161 tests in 91.175s` / `OK` |
| 16 | `node scripts/comment_rules.ts --strict scripts` | `0` | `comment_rules: OK (27 file(s) checked, 0 violations)` |
| 17 | `node scripts/comment_rules.ts --staged` | `0` | `comment_rules: OK (0 file(s) checked, 0 violations)` |
| 18 | `node --test scripts/test_design_taste_frontend.mjs scripts/test_unslop_anything.mjs scripts/test_comment_rules.mjs` | `0` | `tests 20`, `pass 20`, `fail 0`, `skipped 0` (`3084.68ms`) |
| 19 | `node scripts/comment_rules.ts --diff pre-rehab/2026-12-06 --why-only` | `0` | `comment_rules: OK (0 file(s) checked, 0 violations)` |
| 20 | `git branch --show-current`, `git tag -l "pre-rehab/*"`, `git submodule status`, `git status --porcelain` | `0` | Branch `rehab/2026-12-06`; tag `pre-rehab/2026-12-06`; `12` pinned submodules untouched; `?? rehab-plan.md` only |

*(Local CLI note: `ruff`, `mypy`, and `pre-commit` CLIs are not installed locally and exited `1`; `.claude/settings.json` hooks invoke `python tools/rehab/...` directly and work locally.)*

#### Residual `SLOP-002` Monolith Backlog (`16` Baselined Files, `20,986` LOC)
Logged for future dedicated `/planner` sessions (locked via `.rehab-baseline.json` `line_caps`):
`scripts/studio_curator.py` (`3485`), `scripts/studio_orchestrator.py` (`2939`), `scripts/comment_rules.ts` (`1919`), `scripts/check_repository.py` (`1757`), `scripts/test_studio_curator.py` (`1557`), `scripts/grading_rubric.py` (`1528`), `scripts/model_efficiency.py` (`1300`), `scripts/test_check_repository.py` (`1044`), `scripts/test_grading_rubric.py` (`986`), `scripts/skill_scout.py` (`814`), `scripts/web_quality_pipeline.py` (`750`), `scripts/l10n_pipeline.py` (`663`), `scripts/test_studio_orchestrator.py` (`647`), `scripts/wiki_sync.py` (`595`), `scripts/test_comment_rules.mjs` (`520`), `scripts/test_model_efficiency.py` (`482`).

### Step 5.3 — Cleanup & Archive
- Deleted `.rehab-tmp/` completely (`Test-Path .rehab-tmp` = `False`).
- Attached Section 8 to `rehab-plan.md`, moved `rehab-plan.md` to `.archive/rehab-plans/2026-12-06-rehab-plan.md`, verified `check_repository.py` + `anti_slop_lint.py` + `comment_rules.ts --staged`, and committed path-scoped on `rehab/2026-12-06`.

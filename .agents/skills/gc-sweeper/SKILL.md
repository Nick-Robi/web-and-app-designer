---
name: gc-sweeper
description: Bounded, non-destructive post-milestone garbage collection, anti-slop cleanup, deduplication, baseline ratcheting, and doc-gardening pass on a dedicated gc branch.
---

# Garbage Collection & Doc-Gardening Sweeper (OpenAI Harness Pattern)

Run after every 2–3 milestones (or on a recurring schedule) in a **fresh session** so codebase entropy never compounds into patterns future agents imitate.

## Raw Starting Material
- Clean working tree (`git status --porcelain` empty) on a dedicated `gc/<YYYY-MM-DD>` branch (never `main`, `master`, `develop`, `release/*`, or detached `HEAD`).
- Baseline scan and lint outputs captured before any edits: `python tools/rehab/repo_rehab_scan.py . --out-dir .rehab-tmp`, `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json`, `python scripts/check_repository.py`, `node scripts/comment_rules.ts --strict` (on studio `scripts/` and `product/`), and the repo's full native linter/typecheck/test suite.
- Current `studio/toolkit_catalog.json`, `.gemini/agents/*.md`, `GEMINI.md`, `AGENTS.md`, `CLAUDE.md`, and `.rehab-baseline.json` so every cleanup or quarantine candidate is checked against active contracts and inbound references.

## Hard Safety Rules
- **Dedicated Branch & Clean Tree Preflight (Mandatory):**
  1. Run `git status --porcelain`. If ANY dirty or untracked files exist, **STOP** and ask the user to commit or stash first.
  2. Run `git branch --show-current`. **Refuse to run directly on `main`, `master`, `develop`, or `release/*`.** If the output is empty (**detached `HEAD`**), do NOT edit detached — STOP and confirm the base commit with the user, or cleanly create the dedicated branch from `HEAD`: `git checkout -b gc/<YYYY-MM-DD>`.
  3. Ensure `.rehab-tmp/` is excluded in the path returned by `git rev-parse --git-path info/exclude` (worktree/submodule safe — never hardcode `.git/info/exclude` and never commit `.rehab-tmp/`), and remove `.rehab-tmp/` before the final commit.
- **Strict Non-Destruction Rule (Quarantine, Never Blind-Delete):**
  - **NEVER** autonomously delete "orphaned assets", dynamic `import()`, `import.meta.glob()`, bundler magic comments, shader chunks, public asset manifests, DI/reflection registries, vendored `LICENSE` / `NOTICE.md` files, `.gemini/*` <-> `.claude/*` adapter parity files, `wiki/*` generated blocks, `tools/web-ecosystem/*` submodule gitlinks, `product/web/`, Unity `.meta`/GUID sidecars or `[SerializeField]`/Inspector callbacks, UE5 UHT macros/`ToolTip` comments/Blueprint-exposed symbols, Godot `.tscn`/`.tres`/`.uid` sidecars or string-dispatch (`call`/`connect`) targets, or unreferenced files.
  - Move verified dead-code or unreferenced file candidates to `.archive/gc-quarantine/<YYYY-MM-DD>/` **outside engine and product asset roots** (never under `Assets/`, `Content/`, `res://`, `public/`, `product/`, etc.) and write a concise `QUARANTINE-MANIFEST.md` inside that folder recording each file's original path and reason for human sign-off.
- **No Ad-Hoc Monolith Splitting:** **NEVER** split `>400 LOC` monolith files ad-hoc during a GC pass — log them as a scoped refactor candidate for `/planner` instead!
- **Behavior-Preserving & Bounded:** Cap each GC session to `<=15` touched files in small, reviewable, atomic commits. Never alter public API contracts or weaken tests.
- **Path-Scoped Commits Only:** Stage files explicitly with `git add -- <file-1> <file-2> ...` — **NEVER** use `git add -A` or `git add .`.
- **Green Before & Green After:** Confirm the full test suite, native linters, and `python scripts/check_repository.py` pass BEFORE editing anything and AFTER every single commit; revert immediately if any check regresses.

## Unprompted Expert Practices
- Always prove baseline green BEFORE touching a single line, and run `tools/rehab/anti_slop_lint.py --ratchet-baseline` ONLY AFTER every test, native linter, and `scripts/check_repository.py` check passes at commit time (from a separate Lead/human terminal when `.rehab-baseline.json` is hook-locked).
- Audit every unreferenced candidate against inbound references in `studio/toolkit_catalog.json`, `.gemini/agents/*.md`, `wiki/*`, and `scripts/check_repository.py` before quarantining it under `.archive/gc-quarantine/<YYYY-MM-DD>/`.
- Enforce the repository's dual comment boundary cleanly: studio `scripts/` and `product/` must satisfy `scripts/comment_rules.ts --strict` (single-line `WHY(spec|platform|perf|invariant|compat): <fact>` only; zero docstrings or block comments), while brownfield multi-stack files outside strict studio paths preserve docstrings and UHT tooltips allowed by `tools/rehab/anti_slop_lint.py`.
- Keep passes tightly bounded (`<=15` files), never split `>400 LOC` monoliths inline, and graduate any recurring failure class into deterministic checks in `tools/rehab/anti_slop_lint.py`, `scripts/comment_rules.ts`, `scripts/check_repository.py`, or unit tests instead of adding prose to `GEMINI.md` or `AGENTS.md`.

## Execution Sequence

### 1. Run Deterministic Scanners & Baseline Check First
Run each command separately and confirm exit code `0` (PowerShell 5.1 & POSIX safe — do not chain with bare `&&`; use `python` on Windows and `python3` on macOS/Linux):
1. `python tools/rehab/repo_rehab_scan.py . --out-dir .rehab-tmp`
2. `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json` *(read-only pre-check — do NOT pass `--ratchet-baseline` yet)*
3. `python scripts/check_repository.py`
4. `node scripts/comment_rules.ts --strict` on studio `scripts/` and `product/`, plus native repo linters, typecheckers, and full test suite (verify green BEFORE making any edits).

### 2. Prioritize High-Signal Entropy Targets (Bounded `<=15` Files Per Pass)
Work strictly in this priority order:
1. **Comment Slop Purge:** Remove AI narration comments (`// Initialize...`, `# Loop through...`), ASCII banners, and commented-out code blocks. Studio `scripts/` and `product/` code MUST satisfy `scripts/comment_rules.ts --strict`: only single-line `WHY(spec|platform|perf|invariant|compat): <fact>` comments are allowed (zero docstrings, zero block comments, zero JSDoc, zero lint-suppression comments). In brownfield multi-stack files outside strict studio `scripts/` and `product/` enforcement, `tools/rehab/anti_slop_lint.py` also permits public docstrings (`///`, `/**`, `"""`, `##`), UE5 UHT tooltips directly above macros, and `WHY:` / `INVARIANT:` / `SAFETY:` tags alongside shebangs, type directives, generated banners, and legal notices.
2. **Copy-Paste Deduplication (GitClear Defense):** For flagged 10+ line duplicated logic clusters across files, extract ONE clean shared helper matching a Golden Exemplar and update callers (serialize tightly coupled edits per the Cognition Rule).
3. **Architectural Boundary & Type Leaks:** Fix backward layer imports (`ARCH-001`), shipping boundary leaks (`ARCH-002`), and untyped/`any` leaks. Log oversized monoliths (`>400 LOC`, `SLOP-002`) for a dedicated `/planner` session rather than splitting them inline.
4. **Dead Code & Unreferenced File Quarantine:** Quarantine verified unreferenced helpers/scripts/stale root plans (never engine assets, dynamic imports, or reflection-bound symbols!) into `.archive/gc-quarantine/<YYYY-MM-DD>/` (outside engine and product asset roots) with `QUARANTINE-MANIFEST.md` for human approval.
5. **Doc & Skill Gardening:**
   - Because canonical `AGENTS.md` (or `GEMINI.md` in studio repos) and `.rehab-baseline.json` are locked in `protected_paths` against worker hooks (and Claude Code `PreToolUse` hooks inherit session startup env rather than in-session `export`), perform doc-gardening edits to `AGENTS.md` / `GEMINI.md` and `--ratchet-baseline` from a **separate Lead/human terminal** (or a dedicated single-agent GC session started with `REHAB_ROLE=lead` that spawns zero workers).
   - Verify the repo's canonical context doc (`GEMINI.md` within its `<=1200` token ceiling via `scripts/model_efficiency.py`, or `AGENTS.md <=120` lines in standard repos) contains zero hardcoded personal paths and every listed CLI command and Golden Exemplar `file:line` resolves accurately.
   - Verify non-canonical harness files (`AGENTS.md`, `CLAUDE.md`, `.cursorrules`) remain thin shims (`<=10` lines).
   - Audit any newly added unvetted repo skill (including its inbound manifest references in `studio/toolkit_catalog.json`, `.gemini/agents/*.md`, workflows, or `scripts/check_repository.py`) and flag it for user review rather than letting skills accumulate silently.

### 3. Ratchet Baseline Strictly Downward & Graduate Repeated Mistakes
- **ONLY AFTER** cleanup passes all tests, native linters, and `scripts/check_repository.py`, run the baseline ratchet (from a Lead/human terminal when Claude Code `PreToolUse` locks `.rehab-baseline.json`; `python` on Windows, `python3` on macOS/Linux):
  `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json --ratchet-baseline`
  Verify exit code `0` and that the total baseline entry count **strictly decreased** (never commit a baseline increase and never run `--ratchet-baseline` before tests are green!).
- If you cleaned up the **same class of mistake twice**, do NOT add prose bloat to `GEMINI.md` or `AGENTS.md` — graduate it into a deterministic check in `tools/rehab/anti_slop_lint.py`, `scripts/comment_rules.ts`, `scripts/check_repository.py`, the native linter, or a structural unit test with a remediation-embedded message.

### 4. Final Verification, Cleanup & Report
1. Remove `.rehab-tmp/`.
2. Run build, unit/integration tests, native linters, `python scripts/check_repository.py`, `node scripts/comment_rules.ts --strict` (on studio `scripts/` and `product/`), and read-only `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json` (`python3` on macOS/Linux) independently and verify exit code `0`.
3. Stage and commit ONLY explicitly owned files via `git add -- <files>`.
4. Output a terse summary: branch name, files touched, baseline ratchet delta (`before -> after`), quarantined candidates (if any), logged monoliths for `/planner`, graduated lint rules, and exact verification outputs.

## Verify
- **External Ground-Truth Oracles**:
  - `python tools/rehab/anti_slop_lint.py --repo . --baseline .rehab-baseline.json` exits `0` before edits and after final cleanup, and commit-time `--ratchet-baseline` exits `0` with a strictly decreased entry count in `.rehab-baseline.json`.
  - `python scripts/check_repository.py` prints `Repository checks passed` and exits `0` (verifying `studio/toolkit_catalog.json`, agent profiles, skill references, and doc links).
  - `node scripts/comment_rules.ts --strict` (on studio `scripts/` and `product/` diffs), native repo linters, typecheckers, and full test suites exit `0` after `.rehab-tmp/` cleanup.
  - Every quarantined candidate is recorded in `QUARANTINE-MANIFEST.md` inside `.archive/gc-quarantine/<YYYY-MM-DD>/` outside engine and product asset roots, and `git status --porcelain` shows only path-scoped commits on `gc/<YYYY-MM-DD>`.

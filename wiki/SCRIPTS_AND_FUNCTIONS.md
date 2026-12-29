# Scripts & Functions

Zero-dependency Python 3.12+ CLIs and Node 24 tooling under [`scripts/`](../scripts/). Every CLI returns `0` on pass, `1` on a failed check, and `2` on bad input; output is JSON by default (`--format markdown` where supported) so it can be pasted into Default-FAIL handoffs.

## `scripts/check_repository.py`

Public API: `strip_fenced_code`, `has_unrendered_template`, `parse_markdown_sections_detailed`, `parse_markdown_sections`, `parse_frontmatter`, `roster_entries`, `validate_versions`, `validate_web_ecosystem_manifest`, `validate_settings_json`, `validate_model_catalog`, `validate_wiki_docs`, `validate_commands_toml`, `validate`

## `scripts/ci_local.py`

Runs the pull-request CI jobs from `.github/workflows` on the local machine by reading the workflow files directly, so local runs match GitHub. GitHub skips these jobs for the repository owner, who runs them here instead (Linux jobs from Linux/WSL/macOS, Windows jobs from PowerShell). Usage: `python scripts/ci_local.py [--list] [--job ID] [--base BRANCH] [--keep-going]`.

Public API: `parse_jobs`, `gating_workflows`, `expand`, `main`

## `scripts/claude_adapter.py`

Generates the Claude Code adapter from the read-only Gemini sources: one subagent per `.gemini/agents/*.md` role in `.claude/agents/`, one slash command per `.gemini/commands/*.toml` in `.claude/commands/`, and `.mcp.json` from `.gemini/settings.json`. Generated files carry an `@generated` banner and point back to their Gemini source; never edit them by hand.

| Subcommand | Flags |
|---|---|
| `check` | `--root` |
| `sync` | `--root` |

Public API: `claude_name`, `load_roles`, `load_commands`, `render_agent`, `render_command`, `render_mcp`, `build_outputs`, `sync`, `build_parser`, `main`

## `scripts/comment_rules.ts`

Node 24 tool (no build step). Run `node scripts/comment_rules.ts --help`.

## `scripts/grading_rubric.py`

| Subcommand | Flags |
|---|---|
| `anchors` | `--domain`, `--format` |
| `audit-qa-json` | `--domain`, `--format` |
| `evaluate` | `--format`, `--pass-threshold`, `--require-cross-family` |
| `scaffold` | `--author`, `--domain`, `--output`, `--reviewer` |

Public API: `HARD_CAP_DEFECTS`, `DOMAIN_ANCHORS`, `detect_model_family`, `allowed_domains_for_role`, `evaluate_grading_report`, `map_blender_qa_to_defect_flags`, `scaffold_grading_report`, `format_evaluation_markdown`, `format_anchors_markdown`, `build_parser`, `main`

## `scripts/l10n_pipeline.py`

| Subcommand | Flags |
|---|---|
| `audit-font-rfn` | `--reserved-name` |
| `audit-kinsoku` | `--duration-ms`, `--max-cjk-cps` |
| `audit-l10n` | — |
| `pseudo-l10n` | `--expansion-pct`, `--mode`, `--output` |

Public API: `audit_l10n_catalogs`, `audit_font_rfn`, `audit_kinsoku`, `generate_pseudo_locale`, `build_parser`, `main`

## `scripts/model_efficiency.py`

| Subcommand | Flags |
|---|---|
| `audit` | `--available-models`, `--available-models-file`, `--catalog`, `--fail-on-stale`, `--json`, `--max-age-days`, `--root`, `--today` |
| `resolve` | `--all`, `--available-models`, `--available-models-file`, `--catalog`, `--model`, `--prompt`, `--provider`, `--role`, `--root`, `--tier` |
| `sync-agents` | `--apply`, `--available-models`, `--available-models-file`, `--catalog`, `--check`, `--pin-models`, `--root` |
| `sync-gemini` | `--apply`, `--catalog`, `--mock-response`, `--output`, `--pin-models`, `--root` |
| `token-report` | `--catalog`, `--json`, `--max-agent-tokens`, `--max-gemini-md-tokens`, `--root` |

Public API: `estimate_tokens`, `load_catalog`, `build_role_routing_map`, `parse_available_models`, `normalize_gemini_model_name`, `is_adaptive_policy`, `prompt_allows_any_model`, `clamp_thinking_level`, `select_available_gemini_model`, `resolve_role_model`, `extract_generate_content_gemini_models`, `fetch_gemini_models_live`, `render_updated_profile_text`, `sync_agents_from_catalog`, `audit_model_efficiency`, `build_token_report`, `cmd_audit`, `cmd_resolve`, `cmd_sync_gemini`, `cmd_sync_agents`, `cmd_token_report`, `build_parser`, `main`

## `scripts/skill_routing.py`

Dynamic skill-to-agent resolution and multi-provider dispatch helpers imported by `scripts/studio_orchestrator.py` (supports `.agents/skills/*/SKILL.md`, mounted `.agents/skills.json` skills, `studio/toolkit_catalog.json`, custom skills/agents, negative `"Not for ..."` disclaimer stripping, and Gemini/Claude/OpenAI tool mapping).

Public API: `strip_negative_clauses`, `load_skill_index`, `match_skills_for_prompt`, `cross_harness_tool_map`, `resolve_skill_owners`, `resolve_brief_skills`, `format_route_skill_markdown`

## `scripts/skill_scout.py`

| Subcommand | Flags |
|---|---|
| `audit` | `--timeout` |
| `discover` | `--audit-top`, `--format`, `--limit`, `--offline`, `--root`, `--timeout` |
| `inspect` | `--dest`, `--format`, `--offline-audit`, `--ref`, `--timeout`, `--today` |
| `vendor` | `--accept-hold`, `--apply`, `--commit`, `--format`, `--rename`, `--root`, `--timeout`, `--today` |

Public API: `tokenize`, `http_get_json`, `parse_skill_ref`, `load_local_skills`, `load_linked_skill_repos`, `match_local_skills`, `classify_local_coverage`, `search_registry`, `annotate_candidates`, `summarize_audits`, `fetch_audit`, `discover`, `fetch_quarantine`, `locate_skill_dir`, `detect_license_text`, `detect_license`, `scan_skill_dir`, `decide_verdict`, `inspect_skill`, `build_notice_md`, `vendor_skill`, `format_discover_markdown`, `format_inspect_markdown`, `build_parser`, `main`

## `scripts/skill_test_helpers.mjs`

Shared Node test helpers (`walkFiles`) imported by the vendored skill test suites.

## `scripts/studio_curator.py`

| Subcommand | Flags |
|---|---|
| `briefing` | `--fail-on-stale`, `--fail-on-updates`, `--format`, `--max-age-days`, `--mock-remotes`, `--online`, `--output`, `--root`, `--scope`, `--timeout`, `--today`, `--workers` |
| `check` | `--fail-on-stale`, `--fail-on-updates`, `--format`, `--max-age-days`, `--mock-remotes`, `--online`, `--output`, `--root`, `--scope`, `--timeout`, `--today`, `--workers` |
| `check-agents` | `--fail-on-stale`, `--fail-on-updates`, `--format`, `--max-age-days`, `--mock-remotes`, `--online`, `--output`, `--root`, `--timeout`, `--today`, `--workers` |
| `check-repos` | `--fail-on-stale`, `--fail-on-updates`, `--format`, `--max-age-days`, `--mock-remotes`, `--online`, `--output`, `--root`, `--timeout`, `--today`, `--workers` |
| `check-skills` | `--fail-on-stale`, `--fail-on-updates`, `--format`, `--max-age-days`, `--mock-remotes`, `--online`, `--output`, `--root`, `--timeout`, `--today`, `--workers` |

Public API: `normalize_repo_url`, `validate_https_repo_url`, `parse_semver_tuple`, `compare_semver_strings`, `compare_version_strings`, `git_head_sha`, `parse_ls_remote_output`, `query_git_remote`, `query_git_remotes_parallel`, `query_npm_latest`, `query_pypi_latest`, `classify_license_risk`, `audit_agents`, `audit_skills`, `audit_linked_repos`, `audit_mcp_and_ci`, `run_curator_audit`, `format_markdown_report`, `build_curator_briefing`, `build_parser`, `main`

## `scripts/studio_orchestrator.py`

| Subcommand | Flags |
|---|---|
| `audit-pipelines` | `--format`, `--project-root`, `--strict` |
| `audit-roster` | `--format`, `--project-root` |
| `build-brief` | `--allow-any-model`, `--commit-sha`, `--effort-tier`, `--extra-constraints`, `--format`, `--objective`, `--project-root`, `--reviewer`, `--role`, `--skills` |
| `capability-map` | `--format`, `--global-skills-dir`, `--include-global`, `--project-root` |
| `check-wave` | `--fail-on-conflict`, `--format`, `--project-root`, `--roles` |
| `route` | `--allow-any-model`, `--format`, `--max-roles`, `--milestone`, `--platform`, `--project-root`, `--prompt`, `--prompt-file`, `--skills` |
| `route-pipeline` | `--format`, `--pipeline`, `--project-root` |
| `route-skill` | `--format`, `--platform`, `--project-root`, `--query`, `--skill`, `--skills` |
| `validate-handoff` | `--format`, `--project-root`, `--require-pass` |

Public API: `head_role_for`, `AgentRecord`, `pod_for_role`, `parse_roster_reviewers`, `load_studio_agents`, `globs_overlap`, `find_write_conflicts`, `schedule_wave`, `route_prompt`, `build_delegation_brief`, `validate_handoff_payload`, `audit_studio_roster`, `build_capability_map`, `audit_pipelines`, `route_pipeline`, `format_route_markdown`, `format_wave_markdown`, `format_brief_markdown`, `format_audit_markdown`, `format_capability_map_markdown`, `format_pipeline_audit_markdown`, `format_route_pipeline_markdown`, `build_parser`, `main`

## `scripts/web_quality_pipeline.py`

| Subcommand | Flags |
|---|---|
| `audit-budget` | `--css-kb`, `--format`, `--image-kb`, `--js-kb`, `--total-kb` |
| `audit-contrast` | `--bg`, `--fg`, `--format`, `--tokens`, `--usage` |
| `audit-gate` | `--format` |
| `audit-html` | `--format`, `--no-seo`, `--strict` |
| `audit-manifest` | `--format` |
| `audit-usability` | `--format` |

Public API: `Finding`, `audit_html_text`, `parse_color`, `contrast_ratio`, `audit_contrast_pairs`, `audit_bundle_budget`, `audit_web_manifest`, `validate_usability_report`, `validate_gate`, `cmd_audit_html`, `cmd_audit_contrast`, `cmd_audit_budget`, `cmd_audit_manifest`, `cmd_audit_usability`, `cmd_audit_gate`, `build_parser`, `main`

## `scripts/wiki_sync.py`

| Subcommand | Flags |
|---|---|
| `build-github` | `--branch`, `--out`, `--project-url`, `--root` |
| `build-gitlab` | `--branch`, `--out`, `--project-url`, `--root` |
| `index` | `--check`, `--root` |
| `publish-github` | `--branch`, `--fail-on-drift`, `--message`, `--project-url`, `--prune`, `--push`, `--root`, `--wiki-url` |
| `publish-gitlab` | `--branch`, `--fail-on-drift`, `--message`, `--project-url`, `--prune`, `--push`, `--root`, `--wiki-url` |

Public API: `summarize`, `load_agents`, `load_commands`, `load_skills`, `skill_category`, `load_cli_commands`, `load_ci_entry_points`, `build_index_blocks`, `render_index`, `update_index`, `build_agent_catalog_block`, `page_name_for`, `rewrite_link`, `rewrite_markdown_links`, `build_sidebar`, `render_gitlab_pages`, `render_github_pages`, `normalize_project_url`, `detect_project_url`, `detect_commit`, `commit_label`, `publish_gitlab`, `publish_github`, `build_parser`, `main`

## Shared modules

The tools import these modules directly. Use the calling tool to run a check.

| File | Purpose |
|---|---|
| [`scripts/comment_rules_paths.ts`](../scripts/comment_rules_paths.ts) | Select files from the Git index or a commit comparison for the comment checker. |
| [`scripts/model_availability.py`](../scripts/model_availability.py) | Normalize Gemini model names when reading model availability. |
| [`scripts/pipeline_css_colors.py`](../scripts/pipeline_css_colors.py) | Parse CSS colors and convert OKLCH values to sRGB for quality checks. |
| [`scripts/pipeline_message_syntax.py`](../scripts/pipeline_message_syntax.py) | Match nested braces and extract MessageFormat variables in localization checks. |
| [`scripts/studio_shell_commands.py`](../scripts/studio_shell_commands.py) | Parse shell segments to determine which scripts a command invokes. |

## Regression checks

Run the Python checks with `python -m unittest discover -s scripts` and the Node checks with `node --test scripts/test_audit_studio_comments.mjs`.

| File | Purpose |
|---|---|
| [`scripts/test_audit_gates.py`](../scripts/test_audit_gates.py) | Check how precision, skipped checks and errors affect delivery decisions. |
| [`scripts/test_audit_studio_comments.mjs`](../scripts/test_audit_studio_comments.mjs) | Exercise staged snapshots, repeated rationale comments, anchors and PowerShell quoting. |
| [`scripts/test_audit_studio_curator.py`](../scripts/test_audit_studio_curator.py) | Verify offline sources, model selection and catalog validation. |
| [`scripts/test_audit_studio_model.py`](../scripts/test_audit_studio_model.py) | Check key selection and pagination when listing models. |
| [`scripts/test_audit_studio_orchestration.py`](../scripts/test_audit_studio_orchestration.py) | Check write conflicts, empty assignments, placeholders and required brief fields. |
| [`scripts/test_audit_studio_repository.py`](../scripts/test_audit_studio_repository.py) | Exercise tool quarantine, Git submodule state and documentation links. |
| [`scripts/test_audit_studio_scout.py`](../scripts/test_audit_studio_scout.py) | Validate the full license declaration for a proposed skill. |
| [`scripts/test_audit_studio_wiki.py`](../scripts/test_audit_studio_wiki.py) | Check generated sections, CI jobs, merge queues, Markdown fences and displayed repository URLs. |
| [`scripts/test_pipeline_audit_l10n.py`](../scripts/test_pipeline_audit_l10n.py) | Cover time limits, locale files, line breaks and font metadata. |
| [`scripts/test_pipeline_audit_web_quality.py`](../scripts/test_pipeline_audit_web_quality.py) | Check revision identity, process results, numerical thresholds and accessible labels. |
| [`scripts/test_studio_browser.py`](../scripts/test_studio_browser.py) | Check form isolation, screenshot retention and browser profile ownership. |
| [`scripts/test_studio_gate.py`](../scripts/test_studio_gate.py) | Verify selected pages, fresh reports, viewport coverage and cache invalidation. |
| [`scripts/test_studio_history.py`](../scripts/test_studio_history.py) | Preserve picker history and outputs after malformed input or publication failure. |
| [`scripts/test_studio_servers.py`](../scripts/test_studio_servers.py) | Exercise server readiness, output handling and shutdown on both process models. |
| [`scripts/test_studio_tiles.py`](../scripts/test_studio_tiles.py) | Protect existing photos during repeated and failed section captures. |
| [`scripts/test_studio_skill_io.py`](../scripts/test_studio_skill_io.py) | Check viewer startup, report rendering and skill archive integrity offline with Python and Node. |
| [`scripts/test_template_milestone_gate.py`](../scripts/test_template_milestone_gate.py) | Require evidence and a passing grade in milestone data. |
| [`scripts/test_wiki_pipeline_helpers.py`](../scripts/test_wiki_pipeline_helpers.py) | Keep library modules out of the list of runnable commands. |

## Test suites

| Suite | Runner |
|---|---|
| `scripts/test_check_repository.py` | `python -m unittest` |
| `scripts/test_claude_adapter.py` | `python -m unittest` |
| `scripts/test_comment_rules.mjs` | `node --test` |
| `scripts/test_design_taste_frontend.mjs` | `node --test` |
| `scripts/test_grading_rubric.py` | `python -m unittest` |
| `scripts/test_guard_protected_paths.py` | `python -m unittest` |
| `scripts/test_l10n_pipeline.py` | `python -m unittest` |
| `scripts/test_model_efficiency.py` | `python -m unittest` |
| `scripts/test_skill_routing.py` | `python -m unittest` |
| `scripts/test_skill_scout.py` | `python -m unittest` |
| `scripts/test_studio_curator.py` | `python -m unittest` |
| `scripts/test_studio_orchestrator.py` | `python -m unittest` |
| `scripts/test_unslop_anything.mjs` | `node --test` |
| `scripts/test_web_quality_pipeline.py` | `python -m unittest` |
| `scripts/test_wiki_sync.py` | `python -m unittest` |

```bash
python -m unittest discover -s scripts -p "test_*.py" -v
node --test scripts/test_comment_rules.mjs scripts/test_design_taste_frontend.mjs scripts/test_unslop_anything.mjs
```

## Skill-local helpers

- `.agents/skills/design-taste-frontend/scripts/*.mjs`: headless-Chromium layout, consistency, performance, and gate checks.
- `.agents/skills/unslop-anything/scripts/*`: anti-slop static checks.
- `.agents/skills/web-quality-audit/scripts/analyze.sh`: read-only static web-quality scan.
- `.agents/skills/webapp-testing/scripts/with_server.py`: Playwright server harness.

import ast
import json
import posixpath
import re
import subprocess
import sys
import tomllib
from collections import deque
from pathlib import Path
from typing import Any
from urllib.parse import unquote

GIT_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")

SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$"
)

PINNED_MODEL_RE = re.compile(r"^gemini-\d+(?:\.\d+)?-[a-z0-9][a-z0-9.-]*$")
GENERIC_MODEL_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$")
DEPRECATED_GEMINI_RE = re.compile(r"^gemini-(?:1(?:\.\d+)?|2\.0|2\.5)-")
VALID_CAPABILITY_TIERS = frozenset(
    {
        "frontier_reasoning",
        "frontier_coding",
        "frontier_multimodal",
        "balanced_workhorse",
        "fast_throughput",
    }
)
VALID_PROVIDER_POLICIES = frozenset({"gemini_first_adaptive", "gemini_only"})
VALID_THINKING_LEVELS = frozenset({"low", "medium", "high", "xhigh"})
ALLOWED_SWARM_PROVIDERS = frozenset({"claude", "openai", "xai"})

REQUIRED_ROLE_SKILL_SECTIONS = (
    "Scope",
    "Raw Starting Material",
    "Core Frameworks & Mental Models",
    "Unprompted Expert Practices",
    "Workflow & Processes",
    "Industry Tools & Standards",
    "Studio Standards",
    "Verify",
)

CORE_SHARED_STUDIO_SKILLS = (
    "app-data-architecture",
    "deep-research",
    "gc-sweeper",
    "gemini-frontend-design",
    "planner",
    "skill-scout",
    "web-app-stack",
)

VENDORED_STUDIO_SKILLS = (
    "accessibility",
    "core-web-vitals",
    "design-taste-frontend",
    "emil-design-eng",
    "impeccable",
    "make-interfaces-feel-better",
    "mcp-builder",
    "mobile-ios-design", "monid",
    "nodejs-backend-patterns",
    "pci-compliance",
    "react-native-architecture",
    "seo",
    "skill-creator",
    "stripe-best-practices",
    "supabase-postgres-best-practices",
    "unslop-anything",
    "web-design-guidelines",
    "web-perf",
    "web-quality-audit",
    "webapp-testing",
)

RAW_MATERIAL_RE = re.compile(r"raw\s+starting\s+material", re.IGNORECASE)
UNPROMPTED_PRACTICES_RE = re.compile(r"unprompted\s+expert\s+practices", re.IGNORECASE)
EXTERNAL_ORACLE_RE = re.compile(r"external\s+ground[- ]truth\s+oracle", re.IGNORECASE)
SCRIPT_REF_RE = re.compile(r"(?<![A-Za-z0-9_./-])scripts/([A-Za-z0-9_-]+\.py)\b")
NODE_SCRIPT_REF_RE = re.compile(r"(?<![A-Za-z0-9_./-])scripts/([A-Za-z0-9_-]+\.ts|test_[A-Za-z0-9_-]+\.mjs)\b")
CLI_INVOCATION_RE = re.compile(
    r"(?P<py>(?:python3?|py)(?:[ \t]+-[A-Za-z0-9]+)*[ \t]+)?(?<![A-Za-z0-9_./-])(?:\./)?scripts/(?P<script>[A-Za-z0-9_-]+\.py)(?=[ \t])"
)
CLI_FLAG_RE = re.compile(r"(?:(?<=^)|(?<=[ \t\[({|]))(--[A-Za-z][A-Za-z0-9_-]*|-[A-Za-z])(?=$|[ \t=\])}|,;.:])")
MD_FILENAME_RE = re.compile(r"(?<![A-Za-z0-9_./-])((?:(?:\.\.?/)+|\.)?[A-Za-z0-9_][A-Za-z0-9_./-]*\.md)\b")
INLINE_CODE_MD_LINK_RE = re.compile(r"^\s*!?\[[^\n]+\]\([^\n]+\)\s*$")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)

_EXTERNAL_MD_FILENAMES = frozenset({
    "AGENTS.md", "ASSETS.md", "BRIEF.md", "CHANGELOG.md", "CLAUDE.md", "CODE_OF_CONDUCT.md",
    "CONTRIBUTING.md", "DESIGN.md", "DEVOPS.md", "GEMINI.md", "LICENSE.md", "NOTICE.md",
    "PRODUCT.md", "PRODUCTION.md", "QUARANTINE-MANIFEST.md", "README.md", "ROSTER.md", "SECURITY.md", "SKILL.md",
    "THIRD_PARTY_NOTICES.md", "WORKBOARD.md", "handoff.md", "plan.md", "rehab-plan.md",
})

_PROSE_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "before", "by", "can", "checks", "confirming",
    "confirms", "enforces", "exits", "fails", "for", "from", "if", "in", "into", "is", "it",
    "logs", "must", "not", "of", "on", "or", "parses", "passes", "proves", "proving", "rejects",
    "reports", "requires", "returns", "runs", "scans", "should", "supports", "tests", "that",
    "the", "to", "uses", "validates", "verifies", "via", "vs", "when", "where", "which", "while",
    "will", "with", "without", "writes",
})

REQUIRED_STUDIO_FILES = (
    "GEMINI.md",
    "PRODUCTION.md",
    "handoff.md",
    "studio/ROSTER.md",
    "studio/WORKBOARD.md",
    "studio/ASSETS.md",
    "studio/DEVOPS.md",
    "studio/SECURITY.md",
)

UNRENDERED_TEMPLATE_RE = re.compile(r"\{%|%\}|\{\{|\}\}")
PERSONAL_PATH_RE = re.compile(r"(?:[A-Za-z]:\\Users\\|/Users/[^/\s]+|/home/[^/\s]+)")


def _fence_transition(line: str, fence_char: str | None, fence_len: int) -> tuple[bool, str | None, int]:
    fence_match = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
    if not fence_match:
        return False, fence_char, fence_len
    marker = fence_match.group(1)
    rest = line[fence_match.end():]
    if fence_char is None:
        if marker[0] == "`" and "`" in rest:
            return False, None, 0
        return True, marker[0], len(marker)
    if marker[0] == fence_char and len(marker) >= fence_len and not rest.strip():
        return True, None, 0
    return False, fence_char, fence_len


def strip_fenced_code(text: str) -> str:
    out: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    for line in text.replace("\r\n", "\n").splitlines():
        toggled, fence_char, fence_len = _fence_transition(line, fence_char, fence_len)
        if toggled or fence_char is not None:
            continue
        out.append(line)
    return "\n".join(out)


def has_unrendered_template(text: str) -> bool:
    stripped = strip_fenced_code(text)
    return bool(UNRENDERED_TEMPLATE_RE.search(stripped))


def _strip_comments(text: str) -> str:
    return HTML_COMMENT_RE.sub("", text).strip()


def _has_substantive_prose(text: str) -> bool:
    return bool(re.search(r"[A-Za-z0-9]", _strip_comments(text)))


def parse_markdown_sections_detailed(text: str) -> tuple[dict[str, str], dict[str, str], list[str]]:
    normalized = text.replace("\r\n", "\n")
    raw_sections: dict[str, list[str]] = {}
    prose_sections: dict[str, list[str]] = {}
    duplicates: list[str] = []
    current: str | None = None
    fence_char: str | None = None
    fence_len = 0
    for line in normalized.splitlines():
        toggled, fence_char, fence_len = _fence_transition(line, fence_char, fence_len)
        if toggled or fence_char is not None:
            if current is not None:
                raw_sections[current].append(line)
            continue
        match = re.match(r"^##\s+(.+)$", line)
        if match:
            heading = match.group(1).strip()
            if heading in raw_sections:
                duplicates.append(heading)
            else:
                raw_sections[heading] = []
                prose_sections[heading] = []
            current = heading
            continue
        if current is not None:
            raw_sections[current].append(line)
            prose_sections[current].append(line)
    return (
        {h: "\n".join(lines).strip() for h, lines in raw_sections.items()},
        {h: _strip_comments("\n".join(lines)) for h, lines in prose_sections.items()},
        duplicates,
    )


def parse_markdown_sections(text: str) -> dict[str, str]:
    raw_sections, _, _ = parse_markdown_sections_detailed(text)
    return raw_sections


def _extract_flag_literals(call: ast.Call) -> set[str]:
    flags = {
        arg.value
        for arg in call.args
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.startswith("-")
    }
    is_bool_opt = any(
        kw.arg == "action"
        and (
            (isinstance(kw.value, ast.Attribute) and kw.value.attr == "BooleanOptionalAction")
            or (isinstance(kw.value, ast.Name) and kw.value.id == "BooleanOptionalAction")
        )
        for kw in call.keywords
    )
    if is_bool_opt:
        flags.update(f"--no-{f[2:]}" for f in list(flags) if f.startswith("--") and not f.startswith("--no-"))
    return flags


def _is_argparser_call(expr: ast.AST) -> bool:
    if not isinstance(expr, ast.Call):
        return False
    func = expr.func
    return (
        (isinstance(func, ast.Attribute) and func.attr == "ArgumentParser")
        or (isinstance(func, ast.Name) and func.id == "ArgumentParser")
    )


def _is_add_help_false(call: ast.Call) -> bool:
    return any(
        kw.arg == "add_help" and isinstance(kw.value, ast.Constant) and kw.value.value is False
        for kw in call.keywords
    )


def _resolve_loop_subcmds(stmt: ast.For) -> tuple[str | None, list[str]]:
    loop_var: str | None = None
    if isinstance(stmt.target, ast.Name):
        loop_var = stmt.target.id
    elif isinstance(stmt.target, ast.Tuple) and stmt.target.elts and isinstance(stmt.target.elts[0], ast.Name):
        loop_var = stmt.target.elts[0].id
    if not loop_var or not isinstance(stmt.iter, (ast.Tuple, ast.List)):
        return loop_var, []
    vals: list[str] = []
    for elt in stmt.iter.elts:
        if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
            vals.append(elt.value)
        elif isinstance(elt, (ast.Tuple, ast.List)) and elt.elts:
            first = elt.elts[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                vals.append(first.value)
    return loop_var, vals


def _scan_helper_stmts(
    stmts: list[ast.stmt],
    param_idx: dict[str, int],
    group_to_idx: dict[str, int],
    found: dict[int, set[str]],
) -> None:
    for s in stmts:
        if isinstance(s, ast.Assign) and isinstance(s.value, ast.Call):
            c = s.value
            if (
                isinstance(c.func, ast.Attribute)
                and c.func.attr in ("add_argument_group", "add_mutually_exclusive_group")
                and isinstance(c.func.value, ast.Name)
            ):
                src = c.func.value.id
                owner_idx = group_to_idx.get(src, param_idx.get(src))
                if owner_idx is not None:
                    for t in s.targets:
                        if isinstance(t, ast.Name):
                            group_to_idx[t.id] = owner_idx
        elif isinstance(s, ast.Expr) and isinstance(s.value, ast.Call):
            c = s.value
            if (
                isinstance(c.func, ast.Attribute)
                and c.func.attr == "add_argument"
                and isinstance(c.func.value, ast.Name)
            ):
                src = c.func.value.id
                owner_idx = group_to_idx.get(src, param_idx.get(src))
                if owner_idx is not None:
                    flags = _extract_flag_literals(c)
                    if flags:
                        found.setdefault(owner_idx, set()).update(flags)
        elif isinstance(s, (ast.If, ast.For, ast.While)):
            _scan_helper_stmts(s.body, param_idx, group_to_idx, found)
            _scan_helper_stmts(s.orelse, param_idx, group_to_idx, found)
        elif isinstance(s, (ast.With, ast.AsyncWith)):
            _scan_helper_stmts(s.body, param_idx, group_to_idx, found)
        elif isinstance(s, ast.Try):
            _scan_helper_stmts(s.body, param_idx, group_to_idx, found)
            for h in s.handlers:
                _scan_helper_stmts(h.body, param_idx, group_to_idx, found)
            _scan_helper_stmts(s.orelse, param_idx, group_to_idx, found)
            _scan_helper_stmts(s.finalbody, param_idx, group_to_idx, found)


def _collect_parser_helper_flags(tree: ast.AST) -> dict[str, dict[int, set[str]]]:
    helper_flags: dict[str, dict[int, set[str]]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        pos_params = [a.arg for a in node.args.posonlyargs] + [a.arg for a in node.args.args]
        param_idx = {name: idx for idx, name in enumerate(pos_params)}
        group_to_idx: dict[str, int] = {}
        found: dict[int, set[str]] = {}
        _scan_helper_stmts(node.body, param_idx, group_to_idx, found)
        if found:
            helper_flags[node.name] = found
    return helper_flags


def _walk_cli_scope(
    stmts: list[ast.stmt],
    subcmd_flags: dict[str, set[str]],
    top_flags: set[str],
    helper_flags: dict[str, dict[int, set[str]]],
) -> None:
    parser_flags_by_var: dict[str, set[str]] = {}
    group_to_parser: dict[str, str] = {}
    parent_only_vars: set[str] = set()
    var_to_subcmds: dict[str, list[str]] = {}

    def _apply_flags_to_var(target: str, flags: set[str]) -> None:
        if not flags:
            return
        if target in var_to_subcmds:
            for cmd in var_to_subcmds[target]:
                subcmd_flags.setdefault(cmd, {"-h", "--help"}).update(flags)
        else:
            owner = group_to_parser.get(target, target)
            if owner in parser_flags_by_var:
                parser_flags_by_var[owner].update(flags)

    def _register_add_parser(call: ast.Call, loop_bindings: dict[str, list[str]]) -> list[str]:
        arg0 = call.args[0]
        cmds: list[str] = []
        if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
            cmds = [arg0.value]
        elif isinstance(arg0, ast.Name) and arg0.id in loop_bindings:
            cmds = list(loop_bindings[arg0.id])
        inherited = set() if _is_add_help_false(call) else {"-h", "--help"}
        for kw in call.keywords:
            if kw.arg == "aliases" and isinstance(kw.value, (ast.List, ast.Tuple)):
                for a_elt in kw.value.elts:
                    if isinstance(a_elt, ast.Constant) and isinstance(a_elt.value, str):
                        cmds.append(a_elt.value)
            elif kw.arg == "parents" and isinstance(kw.value, (ast.List, ast.Tuple)):
                for p_elt in kw.value.elts:
                    if isinstance(p_elt, ast.Name):
                        parent_only_vars.add(p_elt.id)
                        if p_elt.id in parser_flags_by_var:
                            inherited |= parser_flags_by_var[p_elt.id]
        for cmd in cmds:
            subcmd_flags.setdefault(cmd, set()).update(inherited)
        return cmds

    def _walk_block(block: list[ast.stmt], loop_bindings: dict[str, list[str]]) -> None:
        for stmt in block:
            if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Call):
                call = stmt.value
                tgt_names = [t.id for t in stmt.targets if isinstance(t, ast.Name)]
                if _is_argparser_call(call):
                    no_help = _is_add_help_false(call)
                    for name in tgt_names:
                        parser_flags_by_var.setdefault(name, set() if no_help else {"-h", "--help"})
                        if no_help:
                            parent_only_vars.add(name)
                elif isinstance(call.func, ast.Attribute) and call.func.attr == "add_parser" and call.args:
                    cmds = _register_add_parser(call, loop_bindings)
                    for name in tgt_names:
                        var_to_subcmds[name] = cmds
                elif (
                    isinstance(call.func, ast.Attribute)
                    and call.func.attr in ("add_argument_group", "add_mutually_exclusive_group")
                    and isinstance(call.func.value, ast.Name)
                ):
                    src = call.func.value.id
                    if src in var_to_subcmds:
                        for name in tgt_names:
                            var_to_subcmds[name] = var_to_subcmds[src]
                    else:
                        owner = group_to_parser.get(src, src)
                        if owner in parser_flags_by_var:
                            for name in tgt_names:
                                group_to_parser[name] = owner
            elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                call = stmt.value
                if isinstance(call.func, ast.Attribute):
                    if call.func.attr == "add_parser" and call.args:
                        _register_add_parser(call, loop_bindings)
                    elif call.func.attr == "add_argument":
                        flags = _extract_flag_literals(call)
                        if isinstance(call.func.value, ast.Name):
                            _apply_flags_to_var(call.func.value.id, flags)
                        elif (
                            isinstance(call.func.value, ast.Call)
                            and isinstance(call.func.value.func, ast.Attribute)
                            and call.func.value.func.attr == "add_parser"
                            and call.func.value.args
                        ):
                            cmds = _register_add_parser(call.func.value, loop_bindings)
                            for cmd in cmds:
                                subcmd_flags.setdefault(cmd, {"-h", "--help"}).update(flags)
                elif isinstance(call.func, ast.Name) and call.func.id in helper_flags:
                    param_map = helper_flags[call.func.id]
                    for idx, arg in enumerate(call.args):
                        if idx in param_map and isinstance(arg, ast.Name):
                            _apply_flags_to_var(arg.id, param_map[idx])
            elif isinstance(stmt, ast.For):
                loop_var, vals = _resolve_loop_subcmds(stmt)
                next_bindings = dict(loop_bindings)
                if loop_var and vals:
                    next_bindings[loop_var] = vals
                _walk_block(stmt.body, next_bindings)
                _walk_block(stmt.orelse, loop_bindings)
            elif isinstance(stmt, (ast.If, ast.While)):
                _walk_block(stmt.body, loop_bindings)
                _walk_block(stmt.orelse, loop_bindings)
            elif isinstance(stmt, (ast.With, ast.AsyncWith)):
                _walk_block(stmt.body, loop_bindings)
            elif isinstance(stmt, ast.Try):
                _walk_block(stmt.body, loop_bindings)
                for handler in stmt.handlers:
                    _walk_block(handler.body, loop_bindings)
                _walk_block(stmt.orelse, loop_bindings)
                _walk_block(stmt.finalbody, loop_bindings)

    _walk_block(stmts, {})
    for p_var, p_flags in parser_flags_by_var.items():
        if p_var not in parent_only_vars:
            top_flags.update(p_flags)


def _discover_script_cli_specs(scripts_dir: Path) -> dict[str, tuple[dict[str, set[str]], set[str]]]:
    specs: dict[str, tuple[dict[str, set[str]], set[str]]] = {}
    for py_path in sorted(scripts_dir.glob("*.py")):
        if py_path.name.startswith("test_") or py_path.name == "__init__.py":
            continue
        try:
            tree = ast.parse(py_path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            continue
        subcmd_flags: dict[str, set[str]] = {}
        top_flags: set[str] = {"-h", "--help"}
        helper_flags = _collect_parser_helper_flags(tree)

        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef)):
                _walk_cli_scope(node.body, subcmd_flags, top_flags, helper_flags)

        if subcmd_flags or len(top_flags) > 2:
            specs[py_path.name] = (subcmd_flags, top_flags)
    return specs


def _join_shell_continuations(text: str) -> list[tuple[str, bool]]:
    logical: list[tuple[str, bool]] = []
    buf = ""
    buf_in_fence = False
    fence_char: str | None = None
    fence_len = 0
    for line in text.replace("\r\n", "\n").splitlines():
        toggled, fence_char, fence_len = _fence_transition(line, fence_char, fence_len)
        if toggled:
            if buf:
                logical.append((buf, buf_in_fence))
                buf = ""
            continue
        in_fence = fence_char is not None
        if buf:
            buf = f"{buf} {line.lstrip()}"
        else:
            buf = line
            buf_in_fence = in_fence
        if buf.rstrip().endswith("\\"):
            buf = buf.rstrip()[:-1]
        else:
            logical.append((buf, buf_in_fence))
            buf = ""
    if buf:
        logical.append((buf, buf_in_fence))
    return logical


def _enclosing_code_span_end(line: str, pos: int) -> int | None:
    i = 0
    n = len(line)
    while i < n:
        if line[i] == "`":
            j = i
            while j < n and line[j] == "`":
                j += 1
            run_len = j - i
            k = j
            close_start = -1
            while k < n:
                if line[k] == "`":
                    m = k
                    while m < n and line[m] == "`":
                        m += 1
                    if m - k == run_len:
                        close_start = k
                        k = m
                        break
                    k = m
                else:
                    k += 1
            if close_start != -1:
                if j <= pos < close_start:
                    return close_start
                i = k
                continue
            i = j
        else:
            i += 1
    return None


def _isolate_cli_tail(tail: str, code_span_rel_end: int | None, in_fence: bool) -> str:
    if code_span_rel_end is not None:
        tail = tail[:code_span_rel_end]
    elif not in_fence:
        for prose_sep in ("`", "(", ")", ", ", ". "):
            idx = tail.find(prose_sep)
            if idx != -1:
                tail = tail[:idx]
    for sep in (" && ", " || ", ";", " | ", " #"):
        idx = tail.find(sep)
        if idx != -1:
            tail = tail[:idx]
    nxt = re.search(r"\b(?:(?:python3?|py)(?:\s+-[A-Za-z0-9]+)*\s+)?(?:\./)?scripts/", tail)
    if nxt:
        tail = tail[: nxt.start()]
    bare = re.search(r"(?:^|\s)--(?:\s|$)", tail)
    if bare:
        tail = tail[: bare.start()]
    return re.sub(r'"[^"]*"|(?<![A-Za-z0-9_])\'[^\']*\'', ' "" ', tail)


def _extract_leading_flag(token: str) -> str | None:
    stripped = token.lstrip("[({|")
    m = re.match(r"^(--[A-Za-z][A-Za-z0-9_-]*|-[A-Za-z])(?=$|[=\])}|,;.:])", stripped)
    return m.group(1) if m else None


def _validate_script_refs(
    text: str,
    rel_label: str,
    scripts_dir: Path,
    cli_specs: dict[str, tuple[dict[str, set[str]], set[str]]],
    skill_dir: Path | None = None,
) -> list[str]:
    errors: list[str] = []
    local_scripts_dir = (skill_dir / "scripts") if skill_dir is not None else None
    for script_name in sorted(set(SCRIPT_REF_RE.findall(text))):
        if not (scripts_dir / script_name).is_file() and not (
            local_scripts_dir is not None and (local_scripts_dir / script_name).is_file()
        ):
            errors.append(f"{rel_label}: references missing script 'scripts/{script_name}'")
    if any(scripts_dir.glob("*.ts")) or any(scripts_dir.glob("*.mjs")):
        for node_script in sorted(set(NODE_SCRIPT_REF_RE.findall(text))):
            if not (scripts_dir / node_script).is_file() and not (
                local_scripts_dir is not None and (local_scripts_dir / node_script).is_file()
            ):
                errors.append(f"{rel_label}: references missing script 'scripts/{node_script}'")

    if not cli_specs:
        return errors

    reported_cli: set[tuple[str, str, str]] = set()
    for line, in_fence in _join_shell_continuations(text):
        for match in CLI_INVOCATION_RE.finditer(line):
            script_name = match.group("script")
            if script_name not in cli_specs:
                continue
            subcmd_flags, top_flags = cli_specs[script_name]
            is_python_cmd = bool(match.group("py"))
            code_end = None if in_fence else _enclosing_code_span_end(line, match.start())
            if not (is_python_cmd or code_end is not None or in_fence):
                continue

            code_rel_end = None if code_end is None else max(0, code_end - match.end())
            unquoted = _isolate_cli_tail(line[match.end() :], code_rel_end, in_fence)
            tokens = unquoted.strip().split()
            if not tokens:
                continue

            if subcmd_flags:
                first_flag = _extract_leading_flag(tokens[0])
                if first_flag is not None:
                    if first_flag not in top_flags:
                        key = (script_name, "", first_flag)
                        if key not in reported_cli:
                            reported_cli.add(key)
                            errors.append(
                                f"{rel_label}: 'scripts/{script_name}' requires a subcommand before '{first_flag}'"
                            )
                        continue
                    active_subcmd: str | None = None
                    for tok in tokens:
                        tok_flag = _extract_leading_flag(tok)
                        if active_subcmd is None:
                            if tok_flag is not None:
                                if tok_flag not in top_flags:
                                    key = (script_name, "", tok_flag)
                                    if key not in reported_cli:
                                        reported_cli.add(key)
                                        errors.append(
                                            f"{rel_label}: invalid flag '{tok_flag}' for 'scripts/{script_name}'"
                                        )
                            else:
                                cand = tok.rstrip(",;.:")
                                if cand in subcmd_flags:
                                    active_subcmd = cand
                        elif tok_flag is not None and tok_flag not in subcmd_flags[active_subcmd]:
                            key = (script_name, active_subcmd, tok_flag)
                            if key not in reported_cli:
                                reported_cli.add(key)
                                errors.append(
                                    f"{rel_label}: invalid flag '{tok_flag}' for 'scripts/{script_name} {active_subcmd}'"
                                )
                    continue

                subcmd_cand = tokens[0].rstrip(",;.:")
                if subcmd_cand in subcmd_flags:
                    allowed = subcmd_flags[subcmd_cand]
                    first_end = unquoted.find(tokens[0]) + len(tokens[0])
                    for flag in CLI_FLAG_RE.findall(unquoted[first_end:]):
                        key = (script_name, subcmd_cand, flag)
                        if flag not in allowed and key not in reported_cli:
                            reported_cli.add(key)
                            errors.append(
                                f"{rel_label}: invalid flag '{flag}' for 'scripts/{script_name} {subcmd_cand}'"
                            )
                elif (
                    re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", subcmd_cand)
                    and subcmd_cand.lower() not in _PROSE_STOPWORDS
                ):
                    key = (script_name, subcmd_cand, "")
                    if key not in reported_cli:
                        reported_cli.add(key)
                        errors.append(f"{rel_label}: invalid subcommand '{subcmd_cand}' for 'scripts/{script_name}'")
            else:
                for flag in CLI_FLAG_RE.findall(unquoted):
                    key = (script_name, "", flag)
                    if flag not in top_flags and key not in reported_cli:
                        reported_cli.add(key)
                        errors.append(f"{rel_label}: invalid flag '{flag}' for 'scripts/{script_name}'")
    return errors


def _scan_markdown_links_line(line: str) -> tuple[list[tuple[str, str]], str]:
    n = len(line)
    bt_runs: list[tuple[int, int, int]] = []
    i = 0
    while i < n:
        if line[i] == "\\" and i + 1 < n:
            i += 2
            continue
        if line[i] == "`":
            j = i
            while j < n and line[j] == "`":
                j += 1
            bt_runs.append((i, j, j - i))
            i = j
        else:
            i += 1
    runs_by_len: dict[int, deque[tuple[int, int]]] = {}
    for start, end, rlen in bt_runs:
        runs_by_len.setdefault(rlen, deque()).append((start, end))
    disjoint_code: dict[int, tuple[int, int]] = {}
    cursor = 0
    for start, end, rlen in bt_runs:
        if start < cursor:
            continue
        q = runs_by_len[rlen]
        while q and q[0][0] <= start:
            q.popleft()
        if q:
            _, c_end = q.popleft()
            disjoint_code[start] = (end, c_end)
            cursor = c_end

    paren_end: dict[int, int] = {}
    pstack: list[int] = []
    i = 0
    while i < n:
        if i in disjoint_code:
            i = disjoint_code[i][1]
            continue
        ch = line[i]
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch == "(":
            pstack.append(i)
        elif ch == ")" and pstack:
            paren_end[pstack.pop()] = i
        i += 1

    links: list[tuple[str, str]] = []
    strip_ranges: list[tuple[int, int]] = []
    brackets: list[tuple[int, bool]] = []
    i = 0
    while i < n:
        if i in disjoint_code:
            content_s, close_e = disjoint_code[i]
            delim_len = content_s - i
            inner = line[content_s : close_e - delim_len]
            if not brackets and INLINE_CODE_MD_LINK_RE.match(inner):
                strip_ranges.append((i, close_e))
            i = close_e
            continue
        ch = line[i]
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch == "[":
            is_img = i > 0 and line[i - 1] == "!"
            brackets.append((i, is_img))
            i += 1
        elif ch == "]" and brackets:
            open_idx, is_img = brackets.pop()
            if i + 1 < n and line[i + 1] == "(" and (i + 1) in paren_end:
                close_p = paren_end[i + 1]
                span_start = open_idx - 1 if is_img else open_idx
                if not is_img:
                    links.append((line[open_idx + 1 : i], line[i + 2 : close_p]))
                strip_ranges.append((span_start, close_p + 1))
                brackets.clear()
                i = close_p + 1
            else:
                i += 1
        else:
            i += 1

    if not strip_ranges:
        return links, line
    strip_ranges.sort()
    parts: list[str] = []
    pos = 0
    for s, e in strip_ranges:
        if s > pos:
            parts.append(line[pos:s])
        if e > pos:
            parts.append(" ")
            pos = e
    if pos < n:
        parts.append(line[pos:])
    return links, "".join(parts)


def _companion_md_exists(ref: str, md_dir: Path, skill_dir: Path, root: Path) -> bool:
    candidates = [md_dir / ref, skill_dir / ref, root / ref]
    if "/" not in ref:
        candidates.extend([skill_dir / "references" / ref, skill_dir / "reference" / ref])
    for candidate in candidates:
        try:
            if candidate.is_file():
                return True
        except OSError:
            continue
    return False


def _validate_skill_links_and_refs(
    skill_dir: Path,
    root: Path,
    scripts_dir: Path | None = None,
    cli_specs: dict[str, tuple[dict[str, set[str]], set[str]]] | None = None,
) -> list[str]:
    errors: list[str] = []
    for md_path in sorted(skill_dir.rglob("*.md")):
        if md_path.name == "NOTICE.md":
            continue
        try:
            raw_text = md_path.read_text(encoding="utf-8")
        except OSError:
            continue
        rel_label = md_path.relative_to(root).as_posix()
        if scripts_dir is not None and cli_specs is not None and md_path.name != "SKILL.md":
            errors.extend(_validate_script_refs(raw_text, rel_label, scripts_dir, cli_specs, skill_dir=skill_dir))
        non_fenced = strip_fenced_code(raw_text)
        reported_links: set[str] = set()
        reported_refs: set[str] = set()
        prose_lines: list[str] = []

        for line in non_fenced.splitlines():
            line_links, stripped_line = _scan_markdown_links_line(line)
            prose_lines.append(stripped_line)
            for raw_label, raw_target_str in line_links:
                label = raw_label.strip().strip("`").strip()
                raw_target = raw_target_str.strip()
                target_part = re.split(r'\s+["\']', raw_target, maxsplit=1)[0].strip()
                target_clean = unquote(target_part.split("#", 1)[0].split("?", 1)[0].strip("<>"))
                if not target_clean or target_clean.startswith(("http://", "https://", "mailto:", "file:", "tel:", "data:", "#")):
                    continue
                if any(ch in target_clean for ch in ("<", ">", "{", "}")):
                    continue
                candidate = (root / target_clean.lstrip("/")) if target_clean.startswith("/") else (md_path.parent / target_clean)
                try:
                    exists = candidate.exists()
                except OSError:
                    exists = False
                if not exists:
                    if raw_target not in reported_links:
                        reported_links.add(raw_target)
                        errors.append(f"{rel_label}: broken relative markdown link '{raw_target}'")
                    continue

                if re.fullmatch(r"[A-Za-z0-9_./-]+\.md", label):
                    if (
                        label not in _EXTERNAL_MD_FILENAMES
                        and not _companion_md_exists(label, md_path.parent, skill_dir, root)
                    ):
                        if label not in reported_refs:
                            reported_refs.add(label)
                            errors.append(
                                f"{rel_label}: link label references missing companion doc '{label}' (target is '{target_clean}')"
                            )
                    elif (
                        target_clean.lower().endswith(".md")
                        and Path(label).name != Path(target_clean).name
                        and label not in reported_refs
                    ):
                        reported_refs.add(label)
                        errors.append(
                            f"{rel_label}: link label '{label}' does not match target '{target_clean}'"
                        )
                else:
                    label_clean = re.sub(r"https?://[^\s)>`\"']+", "", raw_label)
                    label_clean = re.sub(r"\{[A-Za-z0-9_.-]+\}", "", label_clean)
                    for m in MD_FILENAME_RE.finditer(label_clean):
                        ref = m.group(1)
                        if (
                            ref not in _EXTERNAL_MD_FILENAMES
                            and not ref.startswith((".impeccable/", ".unslop-anything/", ".unslopovich/", "PROJECT_ROOT/", "NNN-"))
                            and not _companion_md_exists(ref, md_path.parent, skill_dir, root)
                            and ref not in reported_refs
                        ):
                            reported_refs.add(ref)
                            errors.append(
                                f"{rel_label}: link label references missing companion doc '{ref}' (target is '{target_clean}')"
                            )

        cleaned = re.sub(r"https?://[^\s)>`\"']+", "", "\n".join(prose_lines))
        cleaned = re.sub(r"\{[A-Za-z0-9_.-]+\}", "", cleaned)
        for match in MD_FILENAME_RE.finditer(cleaned):
            ref = match.group(1)
            if ref in _EXTERNAL_MD_FILENAMES:
                continue
            if ref.startswith((".impeccable/", ".unslop-anything/", ".unslopovich/", "PROJECT_ROOT/", "NNN-")):
                continue
            if ref.endswith("/README.md") and not ref.startswith(("references/", "reference/")):
                continue
            if not _companion_md_exists(ref, md_path.parent, skill_dir, root) and ref not in reported_refs:
                reported_refs.add(ref)
                errors.append(f"{rel_label}: references missing companion doc '{ref}'")
    return errors


def _strip_inline_comment(value: str) -> str:
    value = value.strip()
    if not value:
        return value
    if value[0] in ('"', "'"):
        quote = value[0]
        end = value.find(quote, 1)
        if end != -1:
            return value[: end + 1]
        return value
    return re.sub(r"\s+#.*$", "", value).strip()


def _unquote(value: str) -> str:
    value = _strip_inline_comment(value)
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str] | None:
    normalized = text.replace("\r\n", "\n")
    match = re.match(r"^---\n(.*?)\n---(?:\n(.*)|$)", normalized, re.DOTALL)
    if not match:
        return None
    fields: dict[str, Any] = {}
    current_key: str | None = None
    block_mode: str | None = None
    block_lines: list[str] = []

    def _flush_block() -> None:
        nonlocal block_mode, block_lines
        if current_key is not None and block_mode is not None:
            sep = " " if block_mode == ">" else "\n"
            fields[current_key] = sep.join(line.strip() if block_mode == ">" else line for line in block_lines).strip()
        block_mode = None
        block_lines = []

    for line in match[1].splitlines():
        if block_mode is not None:
            if not line.strip():
                block_lines.append("")
                continue
            if line[0].isspace():
                block_lines.append(line.lstrip())
                continue
            _flush_block()

        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0].isspace():
            if current_key is None:
                return None
            stripped = line.strip()
            if stripped.startswith("- "):
                item = _unquote(stripped[2:])
                existing = fields.get(current_key)
                if not isinstance(existing, list):
                    fields[current_key] = [item]
                else:
                    existing.append(item)
            elif ":" in stripped:
                sub_k, sub_v = stripped.split(":", 1)
                existing = fields.get(current_key)
                if not isinstance(existing, dict):
                    fields[current_key] = {sub_k.strip(): _unquote(sub_v)}
                else:
                    existing[sub_k.strip()] = _unquote(sub_v)
            else:
                return None
            continue

        if ":" not in line:
            return None
        key, raw_value = line.split(":", 1)
        key = key.strip()
        value = _strip_inline_comment(raw_value)
        current_key = key
        if value in (">", ">-", ">+", "|", "|-", "|+"):
            block_mode = value[0]
            block_lines = []
            fields[key] = ""
        elif not value:
            fields[key] = ""
        elif value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            fields[key] = [_unquote(part) for part in inner.split(",") if part.strip()] if inner else []
        else:
            fields[key] = _unquote(value)

    _flush_block()
    return fields, (match[2] or "")


def roster_entries(roster: str) -> list[tuple[str, str]]:
    lines = iter(roster.splitlines())
    for line in lines:
        if re.match(r"^\s*\|\s*Role ID\s*\|", line):
            break

    entries: list[tuple[str, str]] = []
    for line in lines:
        if not line.lstrip().startswith("|"):
            break
        match = re.match(r"^\s*\|\s*\[([^\]]+)\]\(([^)]+)\)\s*\|", line)
        if match:
            entries.append((match[1], match[2].strip()))
    return entries


PRODUCT_VERSION_SOURCES = (
    ("product/package.json", ("version",)),
    ("product/web/package.json", ("version",)),
    ("product/api/package.json", ("version",)),
    ("product/mobile/package.json", ("version",)),
    ("product/mobile/app.json", ("expo", "version")),
    ("product/desktop/package.json", ("version",)),
    ("product/desktop/src-tauri/tauri.conf.json", ("version",)),
)


def _dig(doc: Any, keys: tuple[str, ...]) -> Any:
    for key in keys:
        if not isinstance(doc, dict):
            return None
        doc = doc.get(key)
    return doc


def validate_versions(root: Path) -> list[str]:
    errors: list[str] = []
    for rel, keys in PRODUCT_VERSION_SOURCES:
        manifest = root / rel
        if not manifest.is_file():
            continue
        try:
            doc = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            errors.append(f"{rel}: invalid JSON")
            continue
        if not isinstance(doc, dict):
            errors.append(f"{rel}: root must be a JSON object")
            continue
        version = _dig(doc, keys)
        if version is None and rel.endswith("package.json") and doc.get("private") is True:
            continue
        if not isinstance(version, str) or not SEMVER_RE.match(version):
            errors.append(f"{rel}: missing or invalid semver {'.'.join(keys)}")
    pubspec = root / "product/mobile/pubspec.yaml"
    if pubspec.is_file():
        match = re.search(r"^version:\s*([^\s+#]+)(?:\+\d+)?\s*$", pubspec.read_text(encoding="utf-8"), re.MULTILINE)
        if not match:
            errors.append("product/mobile/pubspec.yaml: missing version")
        elif not SEMVER_RE.match(match[1]):
            errors.append(f"product/mobile/pubspec.yaml: invalid semver version ({match[1]})")
    return errors


def _is_valid_model(model: Any) -> bool:
    if not isinstance(model, str):
        return False
    cleaned = model.strip()
    if not cleaned:
        return False
    if cleaned == "inherit":
        return True
    return bool(GENERIC_MODEL_ID_RE.match(cleaned)) and not bool(DEPRECATED_GEMINI_RE.match(cleaned))


def _norm_repo_relpath(raw: str) -> str:
    return posixpath.normpath(raw.strip().strip('"').replace("\\", "/")).lstrip("/")


def _parse_gitmodules(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    if not path.is_file():
        return result
    in_submodule = False
    cur_path: str | None = None
    cur_url: str | None = None
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            if in_submodule and cur_path:
                result[cur_path] = (cur_url or "").strip().strip('"').rstrip("/").removesuffix(".git")
            cur_path = None
            cur_url = None
            in_submodule = line.lower().startswith("[submodule ")
            continue
        if in_submodule and "=" in line:
            k, v = (part.strip() for part in line.split("=", 1))
            key_low = k.lower()
            if key_low == "path":
                cur_path = _norm_repo_relpath(v)
            elif key_low == "url":
                cur_url = v
    if in_submodule and cur_path:
        result[cur_path] = (cur_url or "").strip().strip('"').rstrip("/").removesuffix(".git")
    return result


def _read_gitlink_commits(root: Path, tools_prefix: str = "tools/web-ecosystem") -> dict[str, str] | None:
    if not (root / ".git").exists():
        return None
    try:
        proc = subprocess.run(
            ["git", "ls-files", "--stage", tools_prefix],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    gitlinks: dict[str, str] = {}
    for line in proc.stdout.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4 and parts[0] == "160000":
            gitlinks[_norm_repo_relpath(parts[3])] = parts[1].lower()
    return gitlinks


def _validate_tool_manifest(
    root: Path,
    manifest_rel: str,
    tools_prefix: str,
    *,
    require_license_conditions: bool = False,
    mcp_label: str = "web ecosystem",
) -> list[str]:
    manifest_path = root / manifest_rel
    if not manifest_path.is_file():
        return []
    errors: list[str] = []
    try:
        doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{manifest_rel}: invalid JSON ({exc})"]
    if not isinstance(doc, dict):
        return [f"{manifest_rel}: root must be a JSON object"]

    boundary = doc.get("boundary_policy")
    if not isinstance(boundary, dict) or boundary.get("never_ship_in_product") is not True:
        errors.append(f"{manifest_rel}: boundary_policy.never_ship_in_product must be true")

    repos = doc.get("repositories")
    if not isinstance(repos, list) or not repos:
        return errors + [f"{manifest_rel}: repositories must be a non-empty list"]

    manifest_submodules: dict[str, str] = {}
    manifest_commits: dict[str, str] = {}
    seen_ids: set[str] = set()
    for idx, entry in enumerate(repos):
        if not isinstance(entry, dict):
            errors.append(f"{manifest_rel}: repositories[{idx}] must be an object")
            continue
        rid = str(entry.get("id", "")).strip()
        if not rid:
            errors.append(f"{manifest_rel}: repositories[{idx}] missing id")
        elif rid in seen_ids:
            errors.append(f"{manifest_rel}: duplicate repository id '{rid}'")
        else:
            seen_ids.add(rid)
        for req_key in ("upstream", "clone_mode", "spdx_license", "commit"):
            val = entry.get(req_key)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"{manifest_rel}: repository '{rid or idx}' missing {req_key}")
        if require_license_conditions:
            lc = entry.get("license_conditions")
            if not isinstance(lc, dict) or not isinstance(lc.get("conditions"), list) or not lc.get("conditions"):
                errors.append(f"{manifest_rel}: repository '{rid or idx}' missing license_conditions.conditions")
        sub_guards = entry.get("embedded_subcomponent_guards")
        if sub_guards is not None:
            if not isinstance(sub_guards, list):
                errors.append(f"{manifest_rel}: repository '{rid or idx}' embedded_subcomponent_guards must be a list")
            else:
                for g_idx, g_obj in enumerate(sub_guards):
                    if not isinstance(g_obj, dict):
                        errors.append(
                            f"{manifest_rel}: repository '{rid or idx}' embedded_subcomponent_guards[{g_idx}] must be an object"
                        )
                        continue
                    for g_key in ("id", "spdx_license", "risk_class", "safe_staging_rule"):
                        g_val = g_obj.get(g_key)
                        if not isinstance(g_val, str) or not g_val.strip():
                            errors.append(
                                f"{manifest_rel}: repository '{rid or idx}' embedded_subcomponent_guards[{g_idx}] missing {g_key}"
                            )
                    if not isinstance(g_obj.get("allowed_in_product"), bool):
                        errors.append(
                            f"{manifest_rel}: repository '{rid or idx}' embedded_subcomponent_guards[{g_idx}] missing boolean allowed_in_product"
                        )
        commit_val = entry.get("commit")
        if isinstance(commit_val, str) and commit_val.strip() and not GIT_SHA_RE.fullmatch(commit_val.strip()):
            errors.append(
                f"{manifest_rel}: repository '{rid or idx}' has invalid hex commit SHA '{commit_val.strip()}'"
            )
        local_path = entry.get("local_path")
        if local_path is not None:
            if not isinstance(local_path, str) or not local_path.strip():
                errors.append(f"{manifest_rel}: repository '{rid or idx}' has invalid local_path")
            else:
                norm_lp = _norm_repo_relpath(local_path)
                if norm_lp in ("", ".", "..") or norm_lp.startswith("../"):
                    errors.append(
                        f"{manifest_rel}: repository '{rid or idx}' local_path '{local_path}' escapes repository root"
                    )
                elif norm_lp == "product" or norm_lp.startswith("product/"):
                    errors.append(
                        f"{manifest_rel}: authoring tool '{rid}' local_path '{norm_lp}' must live outside product/"
                    )
                if entry.get("clone_mode") == "git_submodule":
                    if norm_lp in manifest_submodules:
                        errors.append(
                            f"{manifest_rel}: duplicate submodule local_path '{norm_lp}'"
                        )
                    else:
                        upstream_norm = str(entry.get("upstream", "")).strip().rstrip("/").removesuffix(".git")
                        manifest_submodules[norm_lp] = upstream_norm
                        if isinstance(commit_val, str) and commit_val.strip():
                            manifest_commits[norm_lp] = commit_val.strip().lower()
        elif entry.get("clone_mode") == "git_submodule":
            errors.append(f"{manifest_rel}: git_submodule '{rid}' must declare local_path")

    prefix_slash = tools_prefix.rstrip("/") + "/"
    all_gitmodules = _parse_gitmodules(root / ".gitmodules")
    for gm_path in sorted(all_gitmodules):
        if gm_path == "product" or gm_path.startswith("product/"):
            errors.append(f".gitmodules: authoring submodule '{gm_path}' must live outside product/")
    gitmodules = {p: u for p, u in all_gitmodules.items() if p.startswith(prefix_slash)}
    for sub_path, upstream_url in sorted(manifest_submodules.items()):
        if sub_path not in gitmodules:
            errors.append(f"{manifest_rel}: submodule '{sub_path}' missing from .gitmodules")
        elif gitmodules[sub_path] != upstream_url:
            errors.append(
                f"{manifest_rel}: submodule '{sub_path}' URL mismatch (.gitmodules={gitmodules[sub_path]!r} vs manifest={upstream_url!r})"
            )
    for gm_path in sorted(gitmodules):
        if gm_path not in manifest_submodules:
            errors.append(f".gitmodules: submodule '{gm_path}' missing from {manifest_rel}")

    gitlinks = _read_gitlink_commits(root, tools_prefix)
    if gitlinks is not None:
        for sub_path, expected_sha in sorted(manifest_commits.items()):
            actual_sha = gitlinks.get(sub_path)
            if actual_sha is None:
                errors.append(f"{manifest_rel}: submodule '{sub_path}' is not recorded as a Git gitlink")
            elif actual_sha != expected_sha and not actual_sha.startswith(expected_sha):
                errors.append(
                    f"{manifest_rel}: submodule '{sub_path}' commit mismatch (gitlink={actual_sha} vs manifest={expected_sha})"
                )

    settings_path = root / ".gemini/settings.json"
    if settings_path.is_file():
        try:
            sdoc = json.loads(settings_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            sdoc = None
        servers = sdoc.get("mcpServers") if isinstance(sdoc, dict) else None
        if isinstance(servers, dict):
            for sname, scfg in servers.items():
                if not isinstance(scfg, dict):
                    continue
                args = scfg.get("args")
                if not isinstance(args, list):
                    continue
                for arg in args:
                    if isinstance(arg, str):
                        norm_arg = _norm_repo_relpath(arg)
                        if norm_arg.startswith(prefix_slash):
                            matched = any(
                                norm_arg == sp or norm_arg.startswith(sp + "/")
                                for sp in manifest_submodules
                            )
                            if not matched:
                                errors.append(
                                    f".gemini/settings.json: MCP server '{sname}' references undeclared {mcp_label} path '{norm_arg}'"
                                )
    return errors


WEB_ECOSYSTEM_MANIFEST = "tools/web-ecosystem/manifest.json"


def validate_web_ecosystem_manifest(root: Path) -> list[str]:
    return _validate_tool_manifest(
        root,
        WEB_ECOSYSTEM_MANIFEST,
        "tools/web-ecosystem",
        require_license_conditions=True,
        mcp_label="web ecosystem",
    )


def validate_settings_json(root: Path) -> list[str]:
    settings_path = root / ".gemini/settings.json"
    if not settings_path.is_file():
        return []
    try:
        doc = json.loads(settings_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f".gemini/settings.json: invalid JSON ({exc})"]
    if not isinstance(doc, dict):
        return [".gemini/settings.json: root must be a JSON object"]
    servers = doc.get("mcpServers")
    if servers is not None and not isinstance(servers, dict):
        return [".gemini/settings.json: mcpServers must be an object"]
    return []


def _load_mcp_server_names(root: Path) -> set[str] | None:
    settings_path = root / ".gemini/settings.json"
    if not settings_path.is_file():
        return None
    try:
        doc = json.loads(settings_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    servers = doc.get("mcpServers") if isinstance(doc, dict) else None
    return set(servers.keys()) if isinstance(servers, dict) else None


def validate_model_catalog(root: Path, profile_ids: set[str] | None = None) -> list[str]:
    catalog_path = root / "studio/model_catalog.json"
    if not catalog_path.is_file():
        return []
    errors: list[str] = []
    try:
        doc = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"studio/model_catalog.json: invalid JSON ({exc})"]
    if not isinstance(doc, dict):
        return ["studio/model_catalog.json: root must be a JSON object"]
    policy = doc.get("default_provider_policy")
    if not isinstance(policy, str) or policy not in VALID_PROVIDER_POLICIES:
        errors.append(
            f"studio/model_catalog.json: default_provider_policy must be one of {sorted(VALID_PROVIDER_POLICIES)}"
        )
    capability_tiers = doc.get("capability_tiers")
    if capability_tiers is not None:
        if not isinstance(capability_tiers, dict) or not capability_tiers:
            errors.append("studio/model_catalog.json: capability_tiers must be a non-empty object")
        else:
            for tier_name, tier_cfg in capability_tiers.items():
                if not isinstance(tier_name, str) or not tier_name.strip():
                    errors.append("studio/model_catalog.json: capability_tiers keys must be non-empty strings")
                    continue
                if tier_name not in VALID_CAPABILITY_TIERS:
                    errors.append(
                        f"studio/model_catalog.json: capability_tiers.{tier_name} must be one of {sorted(VALID_CAPABILITY_TIERS)}"
                    )
                if not isinstance(tier_cfg, dict):
                    errors.append(f"studio/model_catalog.json: capability_tiers.{tier_name} must be an object")
                    continue
                def_tl = tier_cfg.get("default_thinking_level")
                if def_tl is not None and str(def_tl).strip() not in VALID_THINKING_LEVELS:
                    errors.append(
                        f"studio/model_catalog.json: capability_tiers.{tier_name}.default_thinking_level must be one of {sorted(VALID_THINKING_LEVELS)}"
                    )
    gemini_models = doc.get("gemini_models")
    if gemini_models is not None and not isinstance(gemini_models, dict):
        errors.append("studio/model_catalog.json: gemini_models must be an object when provided")
    task_profiles = doc.get("task_profiles")
    if not isinstance(task_profiles, dict) or not task_profiles:
        errors.append("studio/model_catalog.json: task_profiles must be a non-empty object")
        return errors
    assigned_roles: set[str] = set()
    for tname, tcfg in task_profiles.items():
        if not isinstance(tcfg, dict):
            errors.append(f"studio/model_catalog.json: task_profiles.{tname} must be an object")
            continue
        tier = tcfg.get("capability_tier")
        if tier is not None and str(tier).strip() not in VALID_CAPABILITY_TIERS:
            errors.append(
                f"studio/model_catalog.json: task_profiles.{tname}.capability_tier must be one of {sorted(VALID_CAPABILITY_TIERS)}"
            )
        for mkey in ("default_gemini_model", "fallback_gemini_model"):
            if mkey in tcfg and tcfg[mkey] is not None and str(tcfg[mkey]).strip() != "":
                mval = str(tcfg[mkey]).strip()
                if not GENERIC_MODEL_ID_RE.match(mval) or DEPRECATED_GEMINI_RE.match(mval):
                    errors.append(
                        f"studio/model_catalog.json: task_profiles.{tname}.{mkey} must be a valid non-deprecated model ID (got {mval!r})"
                    )
        for role in tcfg.get("roles") or []:
            if isinstance(role, str) and role.strip():
                if role in assigned_roles:
                    errors.append(f"studio/model_catalog.json: duplicate role assignment '{role}'")
                assigned_roles.add(role)
    if profile_ids is not None:
        for missing in sorted(profile_ids - assigned_roles):
            errors.append(f"studio/model_catalog.json: missing role '{missing}'")
        for extra in sorted(assigned_roles - profile_ids):
            errors.append(f"studio/model_catalog.json: unknown role '{extra}'")
    return errors


def validate_wiki_docs(
    root: Path,
    scripts_dir: Path | None = None,
    cli_specs: dict[str, tuple[dict[str, set[str]], set[str]]] | None = None,
    *,
    profile_ids: set[str] | None = None,
    skill_names: set[str] | None = None,
    configured_mcps: set[str] | None = None,
) -> list[str]:
    wiki_dir = root / "wiki"
    if not wiki_dir.is_dir():
        return []
    errors: list[str] = []
    wiki_texts: dict[str, str] = {}
    for md_path in sorted(wiki_dir.rglob("*.md")):
        rel_label = md_path.relative_to(root).as_posix()
        try:
            raw_text = md_path.read_text(encoding="utf-8")
        except OSError:
            continue
        wiki_texts[md_path.relative_to(wiki_dir).as_posix()] = raw_text
        non_fenced = strip_fenced_code(raw_text)
        if PERSONAL_PATH_RE.search(non_fenced):
            errors.append(f"{rel_label}: contains leaked personal workstation path")
        if has_unrendered_template(raw_text):
            errors.append(f"{rel_label}: contains unrendered template syntax")
        if scripts_dir is not None and cli_specs is not None:
            errors.extend(_validate_script_refs(raw_text, rel_label, scripts_dir, cli_specs))
        reported_links: set[str] = set()
        for line in non_fenced.splitlines():
            line_links, _ = _scan_markdown_links_line(line)
            for _, raw_target_str in line_links:
                raw_target = raw_target_str.strip()
                target_part = re.split(r'\s+["\']', raw_target, maxsplit=1)[0].strip()
                target_clean = unquote(target_part.split("#", 1)[0].split("?", 1)[0].strip("<>"))
                if not target_clean or target_clean.startswith(("http://", "https://", "mailto:", "file:", "tel:", "data:", "#")):
                    continue
                if any(ch in target_clean for ch in ("<", ">", "{", "}")):
                    continue
                candidate = (root / target_clean.lstrip("/")) if target_clean.startswith("/") else (md_path.parent / target_clean)
                try:
                    exists = candidate.exists()
                except OSError:
                    exists = False
                if not exists and raw_target not in reported_links:
                    reported_links.add(raw_target)
                    errors.append(f"{rel_label}: broken relative markdown link '{raw_target}'")

    if (wiki_dir / "AGENTS.md").exists():
        errors.append("wiki/AGENTS.md: deprecated; use wiki/AGENT_CATALOG.md")

    if profile_ids is not None and "AGENT_CATALOG.md" in wiki_texts:
        agents_text = wiki_texts["AGENT_CATALOG.md"]
        for role_id in sorted(profile_ids):
            if f"`{role_id}`" not in agents_text:
                errors.append(f"wiki/AGENT_CATALOG.md: missing documentation entry for agent '{role_id}'")

    if skill_names is not None and "SKILLS.md" in wiki_texts:
        skills_text = wiki_texts["SKILLS.md"]
        for sk_name in sorted(skill_names):
            if f"`{sk_name}`" not in skills_text:
                errors.append(f"wiki/SKILLS.md: missing documentation entry for skill '{sk_name}'")

    if scripts_dir is not None and scripts_dir.is_dir() and "SCRIPTS_AND_FUNCTIONS.md" in wiki_texts:
        scripts_text = wiki_texts["SCRIPTS_AND_FUNCTIONS.md"]
        for script_file in sorted(scripts_dir.iterdir()):
            if script_file.is_file() and script_file.suffix in (".py", ".ts", ".mjs") and script_file.name != "__init__.py":
                if f"`scripts/{script_file.name}`" not in scripts_text:
                    errors.append(
                        f"wiki/SCRIPTS_AND_FUNCTIONS.md: missing documentation entry for 'scripts/{script_file.name}'"
                    )

    if "TOOLS_AND_MCP.md" in wiki_texts:
        tools_text = wiki_texts["TOOLS_AND_MCP.md"]
        if configured_mcps is not None:
            for mcp_name in sorted(configured_mcps):
                if f"`{mcp_name}`" not in tools_text:
                    errors.append(f"wiki/TOOLS_AND_MCP.md: missing documentation entry for MCP server '{mcp_name}'")
        for manifest_rel in (WEB_ECOSYSTEM_MANIFEST,):
            mpath = root / manifest_rel
            if not mpath.is_file():
                continue
            try:
                mdoc = json.loads(mpath.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            for repo_entry in mdoc.get("repositories") or []:
                if isinstance(repo_entry, dict):
                    rid = str(repo_entry.get("id", "")).strip()
                    if rid and f"`{rid}`" not in tools_text:
                        errors.append(
                            f"wiki/TOOLS_AND_MCP.md: missing documentation entry for tool '{rid}' ({manifest_rel})"
                        )
    return errors


def validate_commands_toml(
    root: Path,
    scripts_dir: Path | None = None,
    cli_specs: dict[str, tuple[dict[str, set[str]], set[str]]] | None = None,
) -> list[str]:
    cmd_dir = root / ".gemini/commands"
    if not cmd_dir.is_dir():
        return []
    errors: list[str] = []
    shell_inject_re = re.compile(r"!\{[^}]*\{\{args\}\}[^}]*\}")
    for toml_path in sorted(cmd_dir.glob("*.toml")):
        rel_label = toml_path.relative_to(root).as_posix()
        try:
            doc = tomllib.loads(toml_path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            errors.append(f"{rel_label}: invalid TOML ({exc})")
            continue
        desc = doc.get("description")
        prompt = doc.get("prompt")
        if not isinstance(desc, str) or not desc.strip():
            errors.append(f"{rel_label}: missing non-empty description")
        if not isinstance(prompt, str) or not prompt.strip():
            errors.append(f"{rel_label}: missing non-empty prompt")
            continue
        if shell_inject_re.search(prompt):
            errors.append(f"{rel_label}: must not interpolate {{{{args}}}} inside shell block !{{...}}")
        if PERSONAL_PATH_RE.search(prompt):
            errors.append(f"{rel_label}: contains leaked personal workstation path")
        if scripts_dir is not None and cli_specs is not None:
            errors.extend(_validate_script_refs(prompt, rel_label, scripts_dir, cli_specs))
    return errors


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    profiles = sorted((root / ".gemini/agents").glob("*.md"))
    if not profiles:
        errors.append("No agent profiles found")
    profile_ids = {profile.stem for profile in profiles}

    roster_path = root / "studio/ROSTER.md"
    roster = roster_path.read_text(encoding="utf-8") if roster_path.is_file() else ""
    entries = roster_entries(roster)
    roster_ids = {role for role, _ in entries}
    if len(roster_ids) != len(entries):
        errors.append("studio/ROSTER.md: duplicate role entry")

    for role in sorted(roster_ids - profile_ids):
        errors.append(f"studio/ROSTER.md: missing profile for {role}")
    for role in sorted(profile_ids - roster_ids):
        errors.append(f"{role}.md: role missing from roster")
    for role, link in entries:
        expected_link = f"../.agents/skills/{role.replace('_', '-')}/SKILL.md"
        if link != expected_link:
            errors.append(
                f"studio/ROSTER.md: invalid skill link for {role} (expected {expected_link}, got {link})"
            )

    skills_root = root / ".agents/skills"
    skill_dirs = sorted(p for p in skills_root.iterdir() if p.is_dir()) if skills_root.is_dir() else []
    existing_skill_names = {p.name for p in skill_dirs}
    expected_skills = {role.replace("_", "-") for role in profile_ids}
    referenced_skills: set[str] = set()
    configured_mcps = _load_mcp_server_names(root)
    scripts_dir = root / "scripts"
    has_scripts_dir = scripts_dir.is_dir()
    cli_specs = _discover_script_cli_specs(scripts_dir) if has_scripts_dir else {}

    for profile in profiles:
        parsed = parse_frontmatter(profile.read_text(encoding="utf-8"))
        if parsed is None:
            errors.append(f"{profile.name}: invalid or missing frontmatter")
            continue
        data, body = parsed
        referenced_skills.update(re.findall(r"\.agents/skills/([a-z0-9-]+)/SKILL\.md", body))
        if isinstance(data.get("skills"), list):
            for sk in data["skills"]:
                if isinstance(sk, str) and sk.strip():
                    sk_clean = sk.strip()
                    referenced_skills.add(sk_clean)
                    if sk_clean not in existing_skill_names:
                        errors.append(f"{profile.name}: references missing skill '{sk_clean}'")

        role = profile.stem
        for key in ("name", "description", "kind", "model"):
            val = data.get(key)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"{profile.name}: missing {key}")
        if data.get("name") != role:
            errors.append(f"{profile.name}: role name must match filename")
        if data.get("kind") and data.get("kind") != "local":
            errors.append(f"{profile.name}: kind must be local")
        if data.get("model") and not _is_valid_model(data.get("model")):
            errors.append(
                f"{profile.name}: model must be 'inherit' or a valid non-deprecated model ID (got {data.get('model')!r})"
            )
        if "capability_tier" in data and data["capability_tier"] != "":
            ct = str(data["capability_tier"]).strip()
            if ct not in VALID_CAPABILITY_TIERS:
                errors.append(
                    f"{profile.name}: capability_tier must be one of {sorted(VALID_CAPABILITY_TIERS)} (got {ct!r})"
                )
        if "fallback_model" in data and data["fallback_model"] != "":
            fb = data["fallback_model"]
            if not _is_valid_model(fb):
                errors.append(
                    f"{profile.name}: fallback_model must be 'inherit' or a valid non-deprecated model ID (got {fb!r})"
                )
        if "thinking_level" in data and data["thinking_level"] != "":
            tl = str(data["thinking_level"]).strip()
            if tl not in VALID_THINKING_LEVELS:
                errors.append(
                    f"{profile.name}: thinking_level must be one of {sorted(VALID_THINKING_LEVELS)} (got {tl!r})"
                )
        if "swarm_alternatives" in data and data["swarm_alternatives"] != "":
            alts = data["swarm_alternatives"]
            if not isinstance(alts, dict):
                errors.append(f"{profile.name}: swarm_alternatives must be a YAML mapping")
            else:
                for prov, alt_val in alts.items():
                    if prov not in ALLOWED_SWARM_PROVIDERS:
                        errors.append(f"{profile.name}: unsupported swarm_alternatives provider '{prov}'")
                    elif not isinstance(alt_val, str) or not alt_val.strip():
                        errors.append(f"{profile.name}: swarm_alternatives.{prov} must be a non-empty model ID")
        if "read_only" in data and str(data["read_only"]).lower() not in ("true", "false"):
            errors.append(f"{profile.name}: read_only must be true or false")
        for list_key in ("tools", "write_globs", "mcp", "skills"):
            if list_key in data and data[list_key] != "" and not isinstance(data[list_key], list):
                errors.append(f"{profile.name}: {list_key} must be a YAML list")
        if str(data.get("read_only", "")).lower() == "true":
            tools_list = data.get("tools") if isinstance(data.get("tools"), list) else []
            if any(t in ("write_file", "edit_file", "replace") for t in tools_list):
                errors.append(f"{profile.name}: read_only=true profile must not declare write tools")
            wg_list = data.get("write_globs") if isinstance(data.get("write_globs"), list) else []
            if wg_list:
                errors.append(f"{profile.name}: read_only=true profile must declare empty write_globs []")
        if (
            isinstance(data.get("skills"), list)
            and "deep-research" in data["skills"]
            and isinstance(data.get("tools"), list)
            and "search_web" not in data["tools"]
        ):
            errors.append(f"{profile.name}: declares skill 'deep-research' without 'search_web' tool")
        if configured_mcps is not None and isinstance(data.get("mcp"), list):
            for m in data["mcp"]:
                if isinstance(m, str) and m.strip() and m.strip() not in configured_mcps:
                    errors.append(f"{profile.name}: references unconfigured MCP server '{m.strip()}' (not in .gemini/settings.json)")
        if has_unrendered_template(body):
            errors.append(f"{profile.name}: contains unrendered template syntax")
        if has_scripts_dir:
            errors.extend(_validate_script_refs(body, profile.name, scripts_dir, cli_specs))

        skill_name = role.replace("_", "-")
        skill_path = Path(".agents/skills") / skill_name / "SKILL.md"
        if not (root / skill_path).is_file():
            errors.append(f"{profile.name}: missing {skill_path}")
        if skill_path.as_posix() not in body:
            errors.append(f"{profile.name}: missing skill routing")

    valid_skills = expected_skills | referenced_skills
    for skill_dir in skill_dirs:
        if skill_dir.name not in valid_skills:
            errors.append(f".agents/skills/{skill_dir.name}: orphan skill directory")
            continue
        skill_path = Path(".agents/skills") / skill_dir.name / "SKILL.md"
        if not (root / skill_path).is_file():
            if skill_dir.name not in expected_skills:
                errors.append(f"{skill_path}: missing SKILL.md")
            continue
        parsed_skill = parse_frontmatter((root / skill_path).read_text(encoding="utf-8"))
        if not parsed_skill or parsed_skill[0].get("name") != skill_dir.name:
            errors.append(f"{skill_path}: missing matching skill name")
            continue
        desc = parsed_skill[0].get("description")
        if not isinstance(desc, str) or not desc.strip():
            errors.append(f"{skill_path}: missing description")
        skill_body = parsed_skill[1]
        if has_unrendered_template(skill_body):
            errors.append(f"{skill_path}: contains unrendered template syntax")
        if skill_dir.name in expected_skills:
            raw_sections, prose_sections, dup_headings = parse_markdown_sections_detailed(skill_body)
            for dup in dup_headings:
                errors.append(f"{skill_path}: duplicate section '## {dup}'")
            for section in REQUIRED_ROLE_SKILL_SECTIONS:
                if section not in raw_sections:
                    errors.append(f"{skill_path}: missing section '## {section}'")
                elif not _has_substantive_prose(prose_sections[section]):
                    errors.append(f"{skill_path}: empty section '## {section}'")
            if (
                "Verify" in prose_sections
                and _has_substantive_prose(prose_sections["Verify"])
                and not EXTERNAL_ORACLE_RE.search(prose_sections["Verify"])
            ):
                errors.append(f"{skill_path}: '## Verify' must declare External Ground-Truth Oracles")
        elif skill_dir.name in CORE_SHARED_STUDIO_SKILLS:
            raw_sections, prose_sections, dup_headings = parse_markdown_sections_detailed(skill_body)
            for dup in dup_headings:
                errors.append(f"{skill_path}: duplicate section '## {dup}'")
            for section in ("Raw Starting Material", "Unprompted Expert Practices"):
                if section not in raw_sections:
                    errors.append(f"{skill_path}: missing section '## {section}'")
                elif not _has_substantive_prose(prose_sections[section]):
                    errors.append(f"{skill_path}: empty section '## {section}'")
            non_fenced_prose = _strip_comments(strip_fenced_code(skill_body))
            if not EXTERNAL_ORACLE_RE.search(non_fenced_prose):
                errors.append(f"{skill_path}: must declare External Ground-Truth Oracles")
        else:
            non_fenced_prose = _strip_comments(strip_fenced_code(skill_body))
            if not RAW_MATERIAL_RE.search(non_fenced_prose):
                errors.append(f"{skill_path}: must declare Raw Starting Material")
            if not UNPROMPTED_PRACTICES_RE.search(non_fenced_prose):
                errors.append(f"{skill_path}: must declare Unprompted Expert Practices")
            if not EXTERNAL_ORACLE_RE.search(non_fenced_prose):
                errors.append(f"{skill_path}: must declare External Ground-Truth Oracles")
        errors.extend(
            _validate_skill_links_and_refs(
                skill_dir,
                root,
                scripts_dir=scripts_dir if has_scripts_dir else None,
                cli_specs=cli_specs if has_scripts_dir else None,
            )
        )
        if has_scripts_dir:
            errors.extend(_validate_script_refs(skill_body, str(skill_path), scripts_dir, cli_specs, skill_dir=skill_dir))

    for path in REQUIRED_STUDIO_FILES:
        if not (root / path).is_file():
            errors.append(f"Missing {path}")

    has_gitlab = (root / ".gitlab-ci.yml").is_file()
    gh_dir = root / ".github/workflows"
    has_github = gh_dir.is_dir() and any(
        p.suffix.lower() in (".yml", ".yaml") for p in gh_dir.iterdir() if p.is_file()
    )
    if not (has_gitlab or has_github):
        errors.append("Missing CI pipeline config (.gitlab-ci.yml or .github/workflows/*.yml)")

    for gov_rel in (*REQUIRED_STUDIO_FILES, "README.md", "AGENTS.md", "CLAUDE.md"):
        gov_path = root / gov_rel
        if gov_path.is_file():
            gov_raw = gov_path.read_text(encoding="utf-8")
            gov_text = strip_fenced_code(gov_raw)
            if PERSONAL_PATH_RE.search(gov_text):
                errors.append(f"{gov_rel}: contains leaked personal workstation path")
            if has_unrendered_template(gov_raw):
                errors.append(f"{gov_rel}: contains unrendered template syntax")
            if has_scripts_dir:
                errors.extend(_validate_script_refs(gov_raw, gov_rel, scripts_dir, cli_specs))
            if gov_rel in ("AGENTS.md", "CLAUDE.md"):
                for line in gov_text.splitlines():
                    line_links, _ = _scan_markdown_links_line(line)
                    for _, raw_target_str in line_links:
                        target_clean = unquote(re.split(r'\s+["\']', raw_target_str.strip(), maxsplit=1)[0].split("#", 1)[0].split("?", 1)[0].strip("<>"))
                        if not target_clean or target_clean.startswith(("http://", "https://", "mailto:", "#")):
                            continue
                        candidate = (root / target_clean.lstrip("/")) if target_clean.startswith("/") else (gov_path.parent / target_clean)
                        if not candidate.exists():
                            errors.append(f"{gov_rel}: broken relative markdown link '{raw_target_str.strip()}'")
                    for at_ref in re.findall(r"(?:^|\s)@([^\s`]+)", line):
                        ref_path = root / at_ref.strip()
                        if not ref_path.exists():
                            errors.append(f"{gov_rel}: broken @include target '{at_ref.strip()}'")

    errors.extend(validate_settings_json(root))
    errors.extend(
        validate_commands_toml(
            root,
            scripts_dir=scripts_dir if has_scripts_dir else None,
            cli_specs=cli_specs if has_scripts_dir else None,
        )
    )
    errors.extend(validate_web_ecosystem_manifest(root))
    errors.extend(validate_model_catalog(root, profile_ids=profile_ids))
    errors.extend(
        validate_wiki_docs(
            root,
            scripts_dir=scripts_dir if has_scripts_dir else None,
            cli_specs=cli_specs if has_scripts_dir else None,
            profile_ids=profile_ids,
            skill_names=existing_skill_names,
            configured_mcps=configured_mcps,
        )
    )
    errors.extend(validate_versions(root))
    return errors


if __name__ == "__main__":
    problems = validate(Path(__file__).resolve().parents[1])
    if problems:
        sys.exit("\n".join(problems))
    print("Repository checks passed")

#!/usr/bin/env python3
from __future__ import annotations

import argparse
import gzip
import json
import math
import re
import sys
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import grading_rubric as gr

SCHEMA_VERSION = "1.0.0"
GIT_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
MILESTONE_RE = re.compile(r"^M[0-6]$")
VALID_VERDICTS = ("PASS", "FAIL", "HOLD")
USABILITY_PERSONAS = (
    "usability_tester_newcomer",
    "usability_tester_chaos_breaker",
    "usability_tester_accessibility",
)
SEVERITIES = ("blocker", "critical", "major", "minor", "cosmetic")
EVIDENCE_TYPES = ("screenshot", "trace", "video", "console_log", "har", "axe_report", "repro_steps", "metric")
FINDING_STATUSES = ("open", "fixed", "wont_fix", "needs_human")
CONTRAST_MINIMUMS = {"text": 4.5, "large-text": 3.0, "ui": 3.0, "aaa-text": 7.0}
NAMED_COLORS = {"black": "#000000", "white": "#ffffff", "transparent": "#00000000"}
REQUIRED_MANIFEST_KEYS = ("name", "short_name", "start_url", "display", "icons")
VALID_DISPLAY_MODES = ("fullscreen", "standalone", "minimal-ui", "browser")
VOID_TAGS = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"})


@dataclass
class Finding:
    rule: str
    severity: str
    message: str
    location: str = ""

    def as_dict(self) -> dict[str, str]:
        return {"rule": self.rule, "severity": self.severity, "message": self.message, "location": self.location}


@dataclass
class _Element:
    tag: str
    attrs: dict[str, str]
    line: int
    text: list[str] = field(default_factory=list)
    children: list["_Element"] = field(default_factory=list)


class _DocumentScanner(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.elements: list[_Element] = []
        self.stack: list[_Element] = []
        self.title_text: list[str] = []
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        element = self._open(tag, attrs)
        if element.tag == "title":
            self._in_title = True
        if element.tag not in VOID_TAGS:
            self.stack.append(element)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._open(tag, attrs)

    def _open(self, tag: str, attrs: list[tuple[str, str | None]]) -> _Element:
        element = _Element(tag=tag.lower(), attrs={k.lower(): (v or "") for k, v in attrs}, line=self.getpos()[0])
        self.elements.append(element)
        if self.stack:
            self.stack[-1].children.append(element)
        return element

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title":
            self._in_title = False
        for idx in range(len(self.stack) - 1, -1, -1):
            if self.stack[idx].tag == tag:
                del self.stack[idx:]
                break

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_text.append(data)
        for element in self.stack:
            element.text.append(data)


def _accessible_text(element: _Element, scanner: _DocumentScanner | None = None) -> str:
    for attr in ("aria-label", "title"):
        if element.attrs.get(attr, "").strip():
            return element.attrs[attr].strip()
    if element.attrs.get("aria-labelledby", "").strip():
        return element.attrs["aria-labelledby"].strip()
    text = " ".join("".join(element.text).split())
    if text:
        return text
    for child in _descendants(element):
        if child.tag in ("img", "area") and child.attrs.get("alt", "").strip():
            return child.attrs["alt"].strip()
        if child.tag == "svg" and child.attrs.get("aria-label", "").strip():
            return child.attrs["aria-label"].strip()
    return ""


def _descendants(element: _Element) -> list[_Element]:
    found: list[_Element] = []
    pending = list(element.children)
    while pending:
        child = pending.pop(0)
        found.append(child)
        pending.extend(child.children)
    return found


def audit_html_text(text: str, source: str = "<memory>", *, require_seo: bool = True) -> list[Finding]:
    scanner = _DocumentScanner()
    scanner.feed(text)
    scanner.close()
    findings: list[Finding] = []

    def add(rule: str, severity: str, message: str, element: _Element | None = None) -> None:
        loc = f"{source}:{element.line}" if element else source
        findings.append(Finding(rule, severity, message, loc))

    html_tags = [e for e in scanner.elements if e.tag == "html"]
    if not html_tags or not html_tags[0].attrs.get("lang", "").strip():
        add("html-lang", "error", "<html> must declare a non-empty lang attribute (WCAG 3.1.1)", html_tags[0] if html_tags else None)
    if not "".join(scanner.title_text).strip():
        add("document-title", "error", "Document needs a non-empty <title> (WCAG 2.4.2)")

    metas = [e for e in scanner.elements if e.tag == "meta"]
    viewport = next((m for m in metas if m.attrs.get("name", "").lower() == "viewport"), None)
    if viewport is None:
        add("meta-viewport", "error", "Missing <meta name=\"viewport\"> for responsive layout")
    else:
        content = viewport.attrs.get("content", "").replace(" ", "").lower()
        if "user-scalable=no" in content or "user-scalable=0" in content:
            add("viewport-zoom", "error", "Viewport must not disable zoom (WCAG 1.4.4)", viewport)
        match = re.search(r"maximum-scale=([0-9.]+)", content)
        if match and float(match.group(1)) < 2:
            add("viewport-zoom", "error", "maximum-scale below 2 blocks text resize (WCAG 1.4.4)", viewport)
    if require_seo:
        description = next((m for m in metas if m.attrs.get("name", "").lower() == "description"), None)
        if description is None or not description.attrs.get("content", "").strip():
            add("meta-description", "warning", "Missing meta description for search snippets")
        elif not 50 <= len(description.attrs["content"].strip()) <= 160:
            add("meta-description", "warning", "Meta description should be 50-160 characters", description)
        links = [e for e in scanner.elements if e.tag == "link"]
        if not any("canonical" in e.attrs.get("rel", "").lower().split() for e in links):
            add("canonical", "warning", "Missing <link rel=\"canonical\">")

    headings = [e for e in scanner.elements if re.fullmatch(r"h[1-6]", e.tag)]
    h1s = [h for h in headings if h.tag == "h1"]
    if len(h1s) != 1:
        add("single-h1", "error" if not h1s else "warning", f"Expected exactly one <h1>, found {len(h1s)}")
    previous = 0
    for heading in headings:
        level = int(heading.tag[1])
        if previous and level > previous + 1:
            add("heading-order", "warning", f"Heading level skips from h{previous} to h{level}", heading)
        previous = level
    for heading in headings:
        if not _accessible_text(heading, scanner):
            add("empty-heading", "error", f"<{heading.tag}> has no text", heading)

    if not any(e.tag == "main" or e.attrs.get("role") == "main" for e in scanner.elements):
        add("landmark-main", "warning", "Page has no <main> landmark (WCAG 1.3.1)")

    seen_ids: dict[str, _Element] = {}
    for element in scanner.elements:
        element_id = element.attrs.get("id", "").strip()
        if element_id:
            if element_id in seen_ids:
                add("duplicate-id", "error", f"Duplicate id '{element_id}'", element)
            seen_ids[element_id] = element
        tabindex = element.attrs.get("tabindex", "").strip()
        if tabindex.lstrip("-").isdigit() and int(tabindex) > 0:
            add("positive-tabindex", "error", "tabindex > 0 breaks natural focus order (WCAG 2.4.3)", element)
        if element.tag == "img" and "alt" not in element.attrs and element.attrs.get("role") != "presentation":
            add("img-alt", "error", "<img> missing alt attribute (WCAG 1.1.1)", element)
        if element.tag == "img" and element.attrs.get("src") and not (element.attrs.get("width") and element.attrs.get("height")):
            add("img-dimensions", "warning", "<img> without width/height risks layout shift (CLS)", element)
        if element.tag == "button" and not _accessible_text(element, scanner):
            add("button-name", "error", "<button> has no accessible name (WCAG 4.1.2)", element)
        if element.tag == "a" and "href" in element.attrs and not _accessible_text(element, scanner):
            add("link-name", "error", "<a href> has no accessible name (WCAG 2.4.4)", element)
        if element.tag == "a" and element.attrs.get("target") == "_blank" and "noopener" not in element.attrs.get("rel", ""):
            add("target-blank", "warning", "target=_blank link should set rel=\"noopener\"", element)

    labelled_ids = {e.attrs.get("for", "").strip() for e in scanner.elements if e.tag == "label"}
    for element in scanner.elements:
        if element.tag in ("input", "select", "textarea"):
            input_type = element.attrs.get("type", "text").lower()
            if input_type in ("hidden", "submit", "button", "reset", "image"):
                continue
            has_label = (
                element.attrs.get("id", "") in labelled_ids
                or element.attrs.get("aria-label", "").strip()
                or element.attrs.get("aria-labelledby", "").strip()
                or element.attrs.get("title", "").strip()
            )
            if not has_label:
                add("form-label", "error", f"<{element.tag}> has no associated label (WCAG 1.3.1/4.1.2)", element)
            if input_type in ("email", "tel", "password") and not element.attrs.get("autocomplete"):
                add("autocomplete", "warning", f"{input_type} input should declare autocomplete (WCAG 1.3.5)", element)
    return findings


def _parse_hex(value: str) -> tuple[float, float, float, float]:
    raw = value.lstrip("#")
    if len(raw) in (3, 4):
        raw = "".join(ch * 2 for ch in raw)
    if len(raw) not in (6, 8) or not re.fullmatch(r"[0-9a-fA-F]+", raw):
        raise ValueError(f"invalid hex color {value!r}")
    r, g, b = (int(raw[i : i + 2], 16) / 255 for i in (0, 2, 4))
    a = int(raw[6:8], 16) / 255 if len(raw) == 8 else 1.0
    return r, g, b, a


def _linear_to_srgb(channel: float) -> float:
    channel = min(max(channel, 0.0), 1.0)
    if channel <= 0.0031308:
        return 12.92 * channel
    return 1.055 * channel ** (1 / 2.4) - 0.055


def _oklch_to_srgb(lightness: float, chroma: float, hue_deg: float) -> tuple[float, float, float]:
    hue = math.radians(hue_deg)
    a = chroma * math.cos(hue)
    b = chroma * math.sin(hue)
    l_ = lightness + 0.3963377774 * a + 0.2158037573 * b
    m_ = lightness - 0.1055613458 * a - 0.0638541728 * b
    s_ = lightness - 0.0894841775 * a - 1.2914855480 * b
    l3, m3, s3 = l_ ** 3, m_ ** 3, s_ ** 3
    r = 4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3
    g = -1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3
    bl = -0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3
    return _linear_to_srgb(r), _linear_to_srgb(g), _linear_to_srgb(bl)


def parse_color(value: str) -> tuple[float, float, float, float]:
    text = value.strip().lower()
    text = NAMED_COLORS.get(text, text)
    if text.startswith("#"):
        return _parse_hex(text)
    match = re.fullmatch(r"rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)", text)
    if match:
        r, g, b = (float(match.group(i)) / 255 for i in (1, 2, 3))
        alpha = match.group(4)
        a = 1.0 if alpha is None else (float(alpha[:-1]) / 100 if alpha.endswith("%") else float(alpha))
        return r, g, b, a
    match = re.fullmatch(r"oklch\(\s*([\d.]+%?)\s+([\d.]+)\s+([\d.]+)(?:deg)?(?:\s*/\s*([\d.]+%?))?\s*\)", text)
    if match:
        raw_l = match.group(1)
        lightness = float(raw_l[:-1]) / 100 if raw_l.endswith("%") else float(raw_l)
        r, g, b = _oklch_to_srgb(lightness, float(match.group(2)), float(match.group(3)))
        alpha = match.group(4)
        a = 1.0 if alpha is None else (float(alpha[:-1]) / 100 if alpha.endswith("%") else float(alpha))
        return r, g, b, a
    raise ValueError(f"unsupported color {value!r}")


def _relative_luminance(rgb: tuple[float, float, float]) -> float:
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(foreground: str, background: str) -> float:
    fr, fg, fb, fa = parse_color(foreground)
    br, bg, bb, ba = parse_color(background)
    if ba < 1:
        raise ValueError("background color must be opaque")
    blended = (fr * fa + br * (1 - fa), fg * fa + bg * (1 - fa), fb * fa + bb * (1 - fa))
    lum_fg = _relative_luminance(blended)
    lum_bg = _relative_luminance((br, bg, bb))
    lighter, darker = max(lum_fg, lum_bg), min(lum_fg, lum_bg)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def audit_contrast_pairs(pairs: list[dict[str, Any]]) -> dict[str, Any]:
    results = []
    failures = 0
    for idx, pair in enumerate(pairs):
        usage = str(pair.get("usage", "text"))
        minimum = CONTRAST_MINIMUMS.get(usage)
        name = str(pair.get("name", f"pair[{idx}]"))
        if minimum is None:
            results.append({"name": name, "status": "error", "message": f"unknown usage {usage!r}"})
            failures += 1
            continue
        try:
            ratio = contrast_ratio(str(pair["fg"]), str(pair["bg"]))
        except (KeyError, ValueError) as exc:
            results.append({"name": name, "status": "error", "message": str(exc)})
            failures += 1
            continue
        ok = ratio >= minimum
        failures += 0 if ok else 1
        results.append({"name": name, "fg": pair["fg"], "bg": pair["bg"], "usage": usage, "ratio": ratio, "minimum": minimum, "status": "pass" if ok else "fail"})
    return {"schema_version": SCHEMA_VERSION, "pairs": results, "failures": failures, "verdict": "PASS" if failures == 0 else "FAIL"}


def audit_bundle_budget(dist: Path, js_kb: float, css_kb: float, total_kb: float, image_kb: float) -> dict[str, Any]:
    totals = {"js": 0, "css": 0, "image": 0, "other": 0}
    largest_images: list[tuple[int, str]] = []
    for path in sorted(p for p in dist.rglob("*") if p.is_file()):
        suffix = path.suffix.lower()
        data = path.read_bytes()
        if suffix in (".js", ".mjs", ".css", ".html", ".svg", ".json"):
            size = len(gzip.compress(data, compresslevel=9, mtime=0))
        else:
            size = len(data)
        if suffix in (".js", ".mjs"):
            totals["js"] += size
        elif suffix == ".css":
            totals["css"] += size
        elif suffix in (".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".svg"):
            totals["image"] += size
            largest_images.append((size, path.relative_to(dist).as_posix()))
        else:
            totals["other"] += size
    budgets = {"js": js_kb, "css": css_kb, "total": total_kb}
    total = sum(totals.values())
    violations = []
    for key in ("js", "css"):
        if totals[key] / 1024 > budgets[key]:
            violations.append(f"{key} {totals[key] / 1024:.1f} KB > {budgets[key]} KB budget")
    if total / 1024 > total_kb:
        violations.append(f"total {total / 1024:.1f} KB > {total_kb} KB budget")
    for size, rel in sorted(largest_images, reverse=True):
        if size / 1024 > image_kb:
            violations.append(f"image {rel} {size / 1024:.1f} KB > {image_kb} KB per-image budget")
    return {
        "schema_version": SCHEMA_VERSION,
        "dist": dist.as_posix(),
        "kb": {k: round(v / 1024, 1) for k, v in {**totals, "total": total}.items()},
        "budgets_kb": {**budgets, "image_each": image_kb},
        "violations": violations,
        "verdict": "PASS" if not violations else "FAIL",
    }


def audit_web_manifest(doc: Any) -> list[str]:
    if not isinstance(doc, dict):
        return ["manifest root must be a JSON object"]
    errors = [f"missing {key}" for key in REQUIRED_MANIFEST_KEYS if key not in doc]
    if "short_name" in doc and len(str(doc["short_name"])) > 12:
        errors.append("short_name should be 12 characters or fewer to avoid truncation")
    if "display" in doc and doc["display"] not in VALID_DISPLAY_MODES:
        errors.append(f"display must be one of {list(VALID_DISPLAY_MODES)}")
    icons = doc.get("icons")
    if isinstance(icons, list):
        sizes = {size for icon in icons if isinstance(icon, dict) for size in str(icon.get("sizes", "")).split()}
        for required in ("192x192", "512x512"):
            if required not in sizes:
                errors.append(f"icons must include {required}")
        if not any(isinstance(icon, dict) and "maskable" in str(icon.get("purpose", "")) for icon in icons):
            errors.append("icons should include a maskable purpose icon")
    elif "icons" in doc:
        errors.append("icons must be a list")
    if not doc.get("theme_color"):
        errors.append("missing theme_color")
    return errors


def _require(cond: bool, errors: list[str], message: str) -> None:
    if not cond:
        errors.append(message)


def _validate_attached_grading_report(
    grading_report: Any,
    errors: list[str],
    *,
    error_prefix: str,
    verdict_pass: bool,
    reject_label: str,
    pass_threshold: float | None = None,
    allow_single_family: bool = False,
    expected_author_role: str | None = None,
    expected_artifacts: list[Any] | None = None,
    expected_commit_sha: str | None = None,
    allowed_domains: set[str] | None = None,
    expected_reviewer_model: str | None = None,
) -> None:
    g_res = gr.evaluate_grading_report(
        grading_report,
        pass_threshold=pass_threshold,
        require_cross_family=not allow_single_family,
        allow_single_family=allow_single_family,
        expected_reviewer_model=expected_reviewer_model,
    )
    if not g_res["valid"]:
        for g_err in g_res["errors"]:
            errors.append(f"{error_prefix}: {g_err}")
    b_errs = gr.validate_grading_binding(
        grading_report,
        expected_author_role=expected_author_role,
        expected_artifacts=expected_artifacts,
        expected_commit_sha=expected_commit_sha,
        allowed_domains=allowed_domains,
        expected_reviewer_model=expected_reviewer_model,
    )
    for b_err in b_errs:
        errors.append(f"{error_prefix} binding: {b_err}")
    if verdict_pass and (not g_res["valid"] or g_res["action"] != "ACCEPT"):
        errors.append(
            f"{reject_label} rejected by grading_report (action={g_res['action']}, final_score={g_res['final_score']}/10)"
        )


def validate_usability_report(
    doc: Any,
    *,
    require_grading: bool = False,
    pass_threshold: float | None = None,
    allow_single_family: bool = False,
    expected_reviewer_model: str | None = None,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["report root must be a JSON object"]
    sessions = doc.get("sessions") if "sessions" in doc else [doc]
    if not isinstance(sessions, list) or not sessions:
        return ["sessions must be a non-empty list"]
    for idx, session in enumerate(sessions):
        prefix = f"sessions[{idx}]"
        if not isinstance(session, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        _require(session.get("schema_version") == SCHEMA_VERSION, errors, f"{prefix}: schema_version must be {SCHEMA_VERSION}")
        _require(session.get("persona_id") in USABILITY_PERSONAS, errors, f"{prefix}: persona_id must be one of {list(USABILITY_PERSONAS)}")
        _require(isinstance(session.get("build"), str) and bool(session.get("build")), errors, f"{prefix}: build is required")
        _require(isinstance(session.get("commit_sha"), str) and bool(GIT_SHA_RE.match(session.get("commit_sha", ""))), errors, f"{prefix}: commit_sha must be a 7-40 char hex SHA")
        viewports = session.get("viewports")
        _require(isinstance(viewports, list) and bool(viewports), errors, f"{prefix}: viewports must be a non-empty list")
        tasks = session.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            errors.append(f"{prefix}: tasks must be a non-empty list")
            tasks = []
        for t_idx, task in enumerate(tasks):
            t_prefix = f"{prefix}.tasks[{t_idx}]"
            if not isinstance(task, dict):
                errors.append(f"{t_prefix}: must be an object")
                continue
            _require(bool(task.get("id")), errors, f"{t_prefix}: id is required")
            _require(task.get("outcome") in ("success", "assisted", "failed", "abandoned"), errors, f"{t_prefix}: outcome must be success|assisted|failed|abandoned")
            _require(isinstance(task.get("duration_s"), (int, float)) and task.get("duration_s", -1) >= 0, errors, f"{t_prefix}: duration_s must be >= 0")
        if session.get("persona_id") == "usability_tester_accessibility":
            constraints = session.get("constraints_tested")
            _require(isinstance(constraints, list) and bool(constraints), errors, f"{prefix}: accessibility sessions must list constraints_tested")
        findings = session.get("findings")
        if not isinstance(findings, list):
            errors.append(f"{prefix}: findings must be a list")
            findings = []
        for f_idx, finding in enumerate(findings):
            f_prefix = f"{prefix}.findings[{f_idx}]"
            if not isinstance(finding, dict):
                errors.append(f"{f_prefix}: must be an object")
                continue
            for key in ("id", "title", "repro_or_evidence"):
                _require(isinstance(finding.get(key), str) and bool(finding.get(key, "").strip()), errors, f"{f_prefix}: {key} is required")
            _require(finding.get("severity") in SEVERITIES, errors, f"{f_prefix}: severity must be one of {list(SEVERITIES)}")
            _require(finding.get("evidence_type") in EVIDENCE_TYPES, errors, f"{f_prefix}: evidence_type must be one of {list(EVIDENCE_TYPES)}")
            _require(finding.get("status") in FINDING_STATUSES, errors, f"{f_prefix}: status must be one of {list(FINDING_STATUSES)}")
        verdict = session.get("verdict")
        _require(verdict in VALID_VERDICTS, errors, f"{prefix}: verdict must be PASS|FAIL|HOLD")
        blocking = [f for f in findings if isinstance(f, dict) and f.get("severity") in ("blocker", "critical") and f.get("status") == "open"]
        if verdict == "PASS" and blocking:
            errors.append(f"{prefix}: verdict PASS is contradicted by {len(blocking)} open blocker/critical finding(s)")
        open_majors = [f for f in findings if isinstance(f, dict) and f.get("severity") == "major" and f.get("status") == "open"]
        if verdict == "PASS" and len(open_majors) >= 3:
            errors.append(f"{prefix}: verdict PASS is contradicted by {len(open_majors)} open major findings (threshold < 3)")
        has_panel_grading = "sessions" in doc and "grading_report" in doc and doc["grading_report"] is not None
        if "grading_report" in session and session["grading_report"] is not None:
            build_ref = session.get("build_ref")
            sha = build_ref if isinstance(build_ref, str) and GIT_SHA_RE.match(build_ref) else None
            _validate_attached_grading_report(
                session["grading_report"], errors,
                error_prefix=f"{prefix}.grading_report", verdict_pass=verdict == "PASS",
                reject_label=f"{prefix}: verdict PASS", pass_threshold=pass_threshold,
                allow_single_family=allow_single_family, expected_commit_sha=sha,
                allowed_domains={"web_app_ui"}, expected_reviewer_model=expected_reviewer_model,
            )
        elif require_grading and verdict == "PASS" and not has_panel_grading:
            errors.append(f"{prefix}: --require-grading failed: verdict PASS requires grading_report with cross-family verification")
    if "sessions" in doc and "grading_report" in doc and doc["grading_report"] is not None:
        panel_pass = all(isinstance(s, dict) and s.get("verdict") == "PASS" for s in sessions)
        _validate_attached_grading_report(
            doc["grading_report"], errors,
            error_prefix="grading_report", verdict_pass=panel_pass,
            reject_label="panel verdict PASS", pass_threshold=pass_threshold,
            allow_single_family=allow_single_family, allowed_domains={"web_app_ui"},
            expected_reviewer_model=expected_reviewer_model,
        )
    return errors


def validate_gate(
    doc: Any,
    *,
    require_grading: bool = True,
    pass_threshold: float | None = None,
    allow_single_family: bool = False,
    expected_reviewer_model: str | None = None,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["gate root must be a JSON object"]
    _require(doc.get("schema_version") == SCHEMA_VERSION, errors, f"schema_version must be {SCHEMA_VERSION}")
    _require(isinstance(doc.get("commit_sha"), str) and bool(GIT_SHA_RE.match(doc.get("commit_sha", ""))), errors, "commit_sha must be a 7-40 char hex SHA")
    if "milestone" in doc:
        _require(isinstance(doc["milestone"], str) and bool(MILESTONE_RE.match(doc["milestone"])), errors, "milestone must match M0-M6")
    if doc.get("role_id") and doc.get("reviewer_role_id"):
        _require(doc["role_id"] != doc["reviewer_role_id"], errors, "reviewer_role_id must differ from role_id")
    verdict = doc.get("verdict")
    _require(verdict in VALID_VERDICTS, errors, "verdict must be PASS|FAIL|HOLD")
    checks = doc.get("checks")
    if not isinstance(checks, list) or not checks:
        return errors + ["checks must be a non-empty list"]
    failing = 0
    for idx, check in enumerate(checks):
        if not isinstance(check, dict):
            errors.append(f"checks[{idx}]: must be an object")
            continue
        _require(isinstance(check.get("command"), str) and bool(check.get("command", "").strip()), errors, f"checks[{idx}]: command is required")
        _require(isinstance(check.get("exit_code"), int), errors, f"checks[{idx}]: exit_code must be an integer")
        _require(isinstance(check.get("evidence"), str) and bool(check.get("evidence", "").strip()), errors, f"checks[{idx}]: evidence (raw output excerpt or artifact path) is required")
        if isinstance(check.get("exit_code"), int) and check["exit_code"] != 0:
            failing += 1
    if verdict == "PASS" and failing:
        errors.append(f"verdict PASS is contradicted by {failing} check(s) with non-zero exit_code")
    if "grading_report" in doc and doc["grading_report"] is not None:
        _validate_attached_grading_report(
            doc["grading_report"], errors,
            error_prefix="grading_report", verdict_pass=verdict == "PASS",
            reject_label="verdict PASS", pass_threshold=pass_threshold,
            allow_single_family=allow_single_family,
            expected_author_role=doc.get("role_id") if isinstance(doc.get("role_id"), str) else None,
            expected_artifacts=doc.get("artifacts") if isinstance(doc.get("artifacts"), list) else None,
            expected_commit_sha=doc.get("commit_sha") if isinstance(doc.get("commit_sha"), str) else None,
            allowed_domains=gr.allowed_domains_for_role(doc.get("role_id")),
            expected_reviewer_model=expected_reviewer_model,
        )
    elif require_grading and verdict == "PASS":
        errors.append("verdict PASS requires grading_report evaluated via scripts/grading_rubric.py with cross-family verification")
    return errors


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _html_files(paths: list[str]) -> list[Path]:
    found: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found.extend(sorted(path.rglob("*.html")))
        elif path.is_file():
            found.append(path)
    return found


def _emit(payload: dict[str, Any], fmt: str, title: str) -> None:
    if fmt == "json":
        print(json.dumps(payload, indent=2))
        return
    print(f"# {title}\n")
    print(f"**Verdict:** `{payload.get('verdict')}`\n")
    for key in ("findings", "pairs", "violations", "errors"):
        items = payload.get(key)
        if not isinstance(items, list) or not items:
            continue
        for item in items:
            if isinstance(item, dict):
                print("- " + ", ".join(f"{k}={v}" for k, v in item.items()))
            else:
                print(f"- {item}")


def cmd_audit_html(args: argparse.Namespace) -> int:
    files = _html_files(args.paths)
    if not files:
        print("No HTML files found", file=sys.stderr)
        return 2
    findings: list[Finding] = []
    for path in files:
        findings.extend(audit_html_text(path.read_text(encoding="utf-8", errors="replace"), path.as_posix(), require_seo=not args.no_seo))
    errors = [f for f in findings if f.severity == "error"]
    warnings = [f for f in findings if f.severity == "warning"]
    failed = bool(errors) or (args.strict and bool(warnings))
    payload = {
        "schema_version": SCHEMA_VERSION,
        "files": [p.as_posix() for p in files],
        "errors": len(errors),
        "warnings": len(warnings),
        "findings": [f.as_dict() for f in findings],
        "verdict": "FAIL" if failed else "PASS",
    }
    _emit(payload, args.format, "HTML accessibility & SEO audit")
    return 1 if failed else 0


def cmd_audit_contrast(args: argparse.Namespace) -> int:
    pairs: list[dict[str, Any]] = []
    if args.tokens:
        doc = _load_json(Path(args.tokens))
        pairs = doc.get("pairs", []) if isinstance(doc, dict) else []
    if args.fg and args.bg:
        pairs.append({"name": "cli", "fg": args.fg, "bg": args.bg, "usage": args.usage})
    if not pairs:
        print("Provide --tokens <file> with a 'pairs' list or --fg/--bg", file=sys.stderr)
        return 2
    payload = audit_contrast_pairs(pairs)
    _emit(payload, args.format, "WCAG contrast audit")
    return 0 if payload["verdict"] == "PASS" else 1


def cmd_audit_budget(args: argparse.Namespace) -> int:
    dist = Path(args.dist)
    if not dist.is_dir():
        print(f"{dist} is not a directory", file=sys.stderr)
        return 2
    payload = audit_bundle_budget(dist, args.js_kb, args.css_kb, args.total_kb, args.image_kb)
    _emit(payload, args.format, "Bundle budget audit")
    return 0 if payload["verdict"] == "PASS" else 1


def _validate_file(path_str: str, validator: Any, fmt: str, title: str) -> int:
    try:
        doc = _load_json(Path(path_str))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read {path_str}: {exc}", file=sys.stderr)
        return 2
    errors = validator(doc)
    payload = {"schema_version": SCHEMA_VERSION, "file": path_str, "errors": errors, "verdict": "PASS" if not errors else "FAIL"}
    _emit(payload, fmt, title)
    return 0 if not errors else 1


def cmd_audit_manifest(args: argparse.Namespace) -> int:
    return _validate_file(args.manifest, audit_web_manifest, args.format, "Web app manifest audit")


def cmd_audit_usability(args: argparse.Namespace) -> int:
    return _validate_file(
        args.report,
        lambda doc: validate_usability_report(
            doc,
            require_grading=args.require_grading,
            pass_threshold=args.pass_threshold,
            allow_single_family=args.allow_single_family,
            expected_reviewer_model=args.expected_reviewer_model,
        ),
        args.format,
        "Usability report audit",
    )


def cmd_audit_gate(args: argparse.Namespace) -> int:
    return _validate_file(
        args.gate,
        lambda doc: validate_gate(
            doc,
            require_grading=True,
            pass_threshold=args.pass_threshold,
            allow_single_family=args.allow_single_family,
            expected_reviewer_model=args.expected_reviewer_model,
        ),
        args.format,
        "Milestone gate audit",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Zero-dependency web & app quality oracles: HTML a11y/SEO, WCAG contrast, bundle budgets, PWA manifests, usability reports, and milestone gates.")
    sub = parser.add_subparsers(dest="command", required=True)

    html = sub.add_parser("audit-html", help="Static WCAG 2.2 / SEO audit of built HTML files or directories.")
    html.add_argument("paths", nargs="+")
    html.add_argument("--no-seo", action="store_true", help="Skip SEO checks (authenticated app screens).")
    html.add_argument("--strict", action="store_true", help="Fail on warnings too.")
    html.add_argument("--format", choices=("json", "markdown"), default="markdown")
    html.set_defaults(func=cmd_audit_html)

    contrast = sub.add_parser("audit-contrast", help="WCAG 2.x contrast ratios for hex/rgb/oklch token pairs.")
    contrast.add_argument("--tokens", help="JSON file with {\"pairs\": [{name, fg, bg, usage}]}")
    contrast.add_argument("--fg")
    contrast.add_argument("--bg")
    contrast.add_argument("--usage", choices=tuple(CONTRAST_MINIMUMS), default="text")
    contrast.add_argument("--format", choices=("json", "markdown"), default="markdown")
    contrast.set_defaults(func=cmd_audit_contrast)

    budget = sub.add_parser("audit-budget", help="Gzip-weighted JS/CSS/image budget audit of a build output directory.")
    budget.add_argument("dist")
    budget.add_argument("--js-kb", type=float, default=170.0)
    budget.add_argument("--css-kb", type=float, default=50.0)
    budget.add_argument("--total-kb", type=float, default=1000.0)
    budget.add_argument("--image-kb", type=float, default=200.0)
    budget.add_argument("--format", choices=("json", "markdown"), default="markdown")
    budget.set_defaults(func=cmd_audit_budget)

    manifest = sub.add_parser("audit-manifest", help="Validate a PWA web app manifest.")
    manifest.add_argument("manifest")
    manifest.add_argument("--format", choices=("json", "markdown"), default="markdown")
    manifest.set_defaults(func=cmd_audit_manifest)

    usability = sub.add_parser("audit-usability", help="Validate a usability tester session or panel report.")
    usability.add_argument("report")
    usability.add_argument("--require-grading", action="store_true", help="Require cross-family grading_report for PASS verdicts.")
    usability.add_argument("--pass-threshold", type=float, default=None, help="Override caller grading pass threshold (8.5-10.0).")
    usability.add_argument("--allow-single-family", action="store_true", help="Allow attested single-family review when cross-family models are unavailable.")
    usability.add_argument("--expected-reviewer-model", default=None, help="Enforce runtime reviewer_model identity against grading_report.")
    usability.add_argument("--format", choices=("json", "markdown"), default="markdown")
    usability.set_defaults(func=cmd_audit_usability)

    gate = sub.add_parser("audit-gate", help="Validate a Default-FAIL milestone gate payload and mandatory grading_report.")
    gate.add_argument("gate")
    gate.add_argument("--pass-threshold", type=float, default=None, help="Override caller grading pass threshold (8.5-10.0).")
    gate.add_argument("--allow-single-family", action="store_true", help="Allow attested single-family review when cross-family models are unavailable.")
    gate.add_argument("--expected-reviewer-model", default=None, help="Enforce runtime reviewer_model identity against grading_report.")
    gate.add_argument("--format", choices=("json", "markdown"), default="markdown")
    gate.set_defaults(func=cmd_audit_gate)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())

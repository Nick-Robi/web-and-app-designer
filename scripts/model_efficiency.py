import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.check_repository import (
    DEPRECATED_GEMINI_RE,
    GENERIC_MODEL_ID_RE,
    PINNED_MODEL_RE,
    VALID_CAPABILITY_TIERS,
    VALID_PROVIDER_POLICIES,
    parse_frontmatter,
)

DEFAULT_CATALOG_REL = Path("studio/model_catalog.json")
DEFAULT_AVAILABLE_CACHE_REL = Path(".gemini/available_models.json")
THINKING_LEVEL_ORDER = ("low", "medium", "high", "xhigh")
VALID_THINKING_LEVELS = frozenset(THINKING_LEVEL_ORDER)
ALLOWED_SWARM_PROVIDERS = ("claude", "openai", "xai")
MANAGED_FRONTMATTER_KEYS = frozenset(
    {"model", "capability_tier", "fallback_model", "thinking_level", "swarm_alternatives"}
)
NEGATION_CUE_RE = re.compile(
    r"\b(?:not|never|no|without|don'?t|do\s+not|cannot|can'?t|won'?t|mustn'?t|shouldn'?t|avoid|disable|disallow|disallowing|forbid|prohibit|prevent|stop|refuse|decline|reject|refrain\s+from)\b(?:\s+[a-z']+){0,3}\s*$"
)
POLICY_QUOTE_CUE_RE = re.compile(
    r"\b(?:unless|except(?:\s+(?:when|if))?|only\s+(?:when|if)\s+(?:the\s+)?(?:user|owner|caller)?\s*(?:explicitly\s+)?(?:prompt(?:s|ed)?|ask(?:s|ed)?|instruct(?:s|ed)?|says?|said))\b(?:\s+[a-z'\"-]+){0,6}\s*$"
)
GEMINI_ONLY_RESTRICT_RE = re.compile(
    r"\b(?:gemini[- ]only|strictly\s+gemini|only\s+(?:use\s+)?(?:google/)?gemini|no\s+non[- ]gemini)\b",
    re.IGNORECASE,
)
GEMINI_ONLY_PROMPT_RE = GEMINI_ONLY_RESTRICT_RE
GEMINI_ONLY_NEGATION_RE = re.compile(
    r"\b(?:not|never|don'?t|do\s+not|no\s+need(?:\s+(?:to|for))?|avoid|stop|without|lift(?:ing)?|drop(?:ping)?|remove)\b"
    r"(?:\s+(?:restrict(?:ed|ing)?|limit(?:ed|ing)?|stick(?:ing)?|stay(?:ing)?|lock(?:ed|ing)?|force|forcing|use|using|be|to|for|with|on)){0,4}\s*$",
    re.IGNORECASE,
)
ANY_MODEL_NEGATED_RE = re.compile(
    r"\b(?:not|never|don'?t|do\s+not|avoid|forbid|prohibit|cannot|can'?t|won'?t)\s+"
    r"(?:use|pick|select|route\s+to|switch\s+to|allow|unlock)\s+"
    r"(?:any\s+model(?:\s+available)?|non[- ]gemini|other\s+(?:models?|providers?)|cross[- ]family)",
    re.IGNORECASE,
)

PROFILE_TO_DEFAULT_TIER: dict[str, str] = {
    "orchestration": "frontier_reasoning",
    "ecosystem_curation": "frontier_reasoning",
    "deep_reasoning_security": "frontier_reasoning",
    "frontier_coding": "frontier_coding",
    "multimodal_visual_design": "frontier_multimodal",
    "agentic_workhorse": "balanced_workhorse",
    "terminal_cli_workhorse": "balanced_workhorse",
    "high_throughput_lite": "fast_throughput",
}

BROWSER_MCP_SERVERS = ("playwright", "chrome_devtools")


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def load_catalog(root: Path, catalog_path: Path | None = None) -> dict[str, Any]:
    path = catalog_path if catalog_path is not None else (root / DEFAULT_CATALOG_REL)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: catalog root must be a JSON object")
    return data


def _infer_capability_tier(profile_name: str, cfg: dict[str, Any]) -> str:
    raw = str(cfg.get("capability_tier", "")).strip()
    if raw in VALID_CAPABILITY_TIERS:
        return raw
    return PROFILE_TO_DEFAULT_TIER.get(profile_name, "balanced_workhorse")


def build_role_routing_map(catalog: dict[str, Any]) -> dict[str, dict[str, Any]]:
    role_map: dict[str, dict[str, Any]] = {}
    profiles = catalog.get("task_profiles")
    if not isinstance(profiles, dict):
        return role_map
    for profile_name, cfg in profiles.items():
        if not isinstance(cfg, dict):
            continue
        roles = cfg.get("roles")
        if not isinstance(roles, list):
            continue
        tier = _infer_capability_tier(profile_name, cfg)
        for role_id in roles:
            if not isinstance(role_id, str) or not role_id.strip():
                continue
            role_map[role_id.strip()] = {
                "task_profile": profile_name,
                "capability_tier": tier,
                "model": str(cfg.get("default_gemini_model", "")).strip(),
                "fallback_model": str(cfg.get("fallback_gemini_model", "")).strip(),
                "thinking_level": str(cfg.get("thinking_level", "medium")).strip() or "medium",
                "swarm_alternatives": dict(cfg.get("swarm_alternatives") or {}),
            }
    return role_map


def parse_available_models(
    root: Path,
    available_csv: str | None = None,
    available_file: Path | None = None,
) -> set[str] | None:
    if available_csv is not None:
        return {
            normalize_gemini_model_name(part)
            for part in available_csv.split(",")
            if part.strip()
        }
    if available_file is not None:
        if not available_file.is_file():
            raise FileNotFoundError(f"Available models file not found: {available_file}")
        target: Path | None = available_file
    else:
        default_cache = root / DEFAULT_AVAILABLE_CACHE_REL
        target = default_cache if default_cache.is_file() else None
    if target is None:
        return None
    try:
        doc = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{target}: invalid JSON ({exc})") from exc
    if isinstance(doc, list):
        return {normalize_gemini_model_name(x) for x in doc if isinstance(x, str) and x.strip()}
    if isinstance(doc, dict):
        if "available_gemini_models" in doc:
            raw_list = doc["available_gemini_models"]
        elif "models" in doc:
            raw_list = doc["models"]
        else:
            raise ValueError(f"{target}: missing 'available_gemini_models' or 'models' list")
        if not isinstance(raw_list, list):
            raise ValueError(f"{target}: models field must be a JSON list")
        out: set[str] = set()
        for item in raw_list:
            if isinstance(item, str) and item.strip():
                out.add(normalize_gemini_model_name(item))
            elif isinstance(item, dict) and isinstance(item.get("name"), str) and item["name"].strip():
                out.add(normalize_gemini_model_name(item["name"]))
        return out
    raise ValueError(f"{target}: root must be a JSON list or object")


def normalize_gemini_model_name(raw_name: str) -> str:
    cleaned = raw_name.strip()
    if cleaned.startswith("models/"):
        cleaned = cleaned[len("models/") :]
    return cleaned


def is_adaptive_policy(catalog: dict[str, Any]) -> bool:
    if catalog.get("default_provider_policy") == "gemini_first_adaptive":
        return True
    return bool(catalog.get("autonomous_cross_family_routing") is True)


def prompt_requests_gemini_only(prompt: str | None) -> bool:
    if not prompt:
        return False
    normalized = " ".join(prompt.lower().split())
    if ANY_MODEL_NEGATED_RE.search(normalized):
        return True
    for match in GEMINI_ONLY_RESTRICT_RE.finditer(normalized):
        before = normalized[: match.start()]
        clause = re.split(r"[.;:!?\n,]", before)[-1].rstrip(" \"'([{:-")
        if not GEMINI_ONLY_NEGATION_RE.search(clause):
            return True
    return False


def prompt_allows_any_model(prompt: str | None, catalog: dict[str, Any]) -> bool:
    if is_adaptive_policy(catalog):
        if prompt_requests_gemini_only(prompt):
            return False
        return True
    if not prompt:
        return False
    trigger = " ".join(str(catalog.get("override_trigger_phrase", "use any model available")).lower().split())
    if not trigger:
        return False
    normalized = " ".join(prompt.lower().split())
    pattern = re.compile(rf"(?<![a-z0-9_]){re.escape(trigger)}(?![a-z0-9_])")
    for match in pattern.finditer(normalized):
        before = normalized[: match.start()]
        clause = re.split(r"[.;:!?\n,]", before)[-1].rstrip(" \"'([{:-")
        if not NEGATION_CUE_RE.search(clause) and not POLICY_QUOTE_CUE_RE.search(clause):
            return True
    return False


def clamp_thinking_level(level: str, model_id: str, catalog: dict[str, Any]) -> str:
    gemini_models = catalog.get("gemini_models") if isinstance(catalog.get("gemini_models"), dict) else {}
    info = gemini_models.get(model_id)
    if not isinstance(info, dict):
        return level
    allowed = info.get("thinking_levels")
    if not isinstance(allowed, list) or not allowed or level in allowed:
        return level
    allowed_set = {str(x) for x in allowed}
    if level in THINKING_LEVEL_ORDER:
        req_idx = THINKING_LEVEL_ORDER.index(level)
        for cand in reversed(THINKING_LEVEL_ORDER[: req_idx + 1]):
            if cand in allowed_set:
                return cand
    for cand in THINKING_LEVEL_ORDER:
        if cand in allowed_set:
            return cand
    return str(allowed[0])


def _is_deprecated_gemini_model(model_id: str, gemini_models: dict[str, Any], catalog: dict[str, Any] | None = None) -> bool:
    if not model_id or model_id == "inherit":
        return False
    if DEPRECATED_GEMINI_RE.match(model_id):
        return True
    if isinstance(catalog, dict):
        for prefix in catalog.get("deprecated_model_prefixes") or []:
            if isinstance(prefix, str) and prefix and model_id.startswith(prefix):
                return True
        dep_ids = catalog.get("deprecated_model_ids") or []
        if model_id in dep_ids:
            return True
    info = gemini_models.get(model_id)
    if isinstance(info, dict) and info.get("status") == "deprecated":
        return True
    for dep_id, dep_info in gemini_models.items():
        if isinstance(dep_info, dict) and dep_info.get("status") == "deprecated":
            if model_id == dep_id or model_id.startswith(f"{dep_id}-"):
                return True
    return False


def _gemini_version_sort_key(model_id: str) -> tuple[int, int, str]:
    match = re.match(r"^gemini-(\d+)(?:\.(\d+))?-", model_id)
    if not match:
        return (0, 0, model_id)
    major = int(match.group(1))
    minor = int(match.group(2) or 0)
    return (major, minor, model_id)


def select_available_gemini_model(
    preferred: str,
    fallback: str,
    catalog: dict[str, Any],
    available_gemini: set[str] | None,
    *,
    exclude: set[str] | None = None,
    catalog_only: bool = False,
    capability_tier: str | None = None,
) -> tuple[str, str]:
    gemini_models = catalog.get("gemini_models") if isinstance(catalog.get("gemini_models"), dict) else {}
    excluded = exclude or set()

    def is_active_gemini(model_id: str) -> bool:
        if not model_id or not PINNED_MODEL_RE.match(model_id):
            return False
        if _is_deprecated_gemini_model(model_id, gemini_models, catalog):
            return False
        if catalog_only and not isinstance(gemini_models.get(model_id), dict):
            return False
        return True

    def is_usable(model_id: str) -> bool:
        if model_id in excluded or not is_active_gemini(model_id):
            return False
        if available_gemini is None:
            return True
        return model_id in available_gemini

    if preferred == "inherit":
        if available_gemini is None:
            return "inherit", "adaptive_runtime_inherit"
        tier_cfgs = catalog.get("capability_tiers") if isinstance(catalog.get("capability_tiers"), dict) else {}
        if capability_tier and isinstance(tier_cfgs.get(capability_tier), dict):
            for candidate in tier_cfgs[capability_tier].get("preferred_gemini_examples") or []:
                if isinstance(candidate, str) and is_usable(candidate):
                    return candidate, "tier_available_gemini"
        if is_usable(fallback):
            return fallback, "fallback_gemini"
        fallback_order = catalog.get("gemini_fallback_order")
        if isinstance(fallback_order, list):
            for candidate in fallback_order:
                if isinstance(candidate, str) and is_usable(candidate):
                    return candidate, "catalog_available_gemini"
        if available_gemini and not catalog_only:
            for candidate in sorted(available_gemini, key=_gemini_version_sort_key, reverse=True):
                if is_usable(candidate):
                    return candidate, "account_available_gemini"
        return "inherit", "adaptive_runtime_inherit"

    if is_usable(preferred):
        return preferred, "primary_gemini"
    if is_usable(fallback):
        return fallback, "fallback_gemini"

    fallback_order = catalog.get("gemini_fallback_order")
    if isinstance(fallback_order, list):
        for candidate in fallback_order:
            if isinstance(candidate, str) and is_usable(candidate):
                return candidate, "catalog_available_gemini"

    if available_gemini and not catalog_only:
        for candidate in sorted(available_gemini, key=_gemini_version_sort_key, reverse=True):
            if is_usable(candidate):
                return candidate, "account_available_gemini"

    return "inherit", "inherit_no_catalog_gemini_available"


def resolve_role_model(
    role_id: str,
    catalog: dict[str, Any],
    *,
    prompt: str | None = None,
    preferred_provider: str = "gemini",
    available_gemini: set[str] | None = None,
    profile_meta: dict[str, Any] | None = None,
    capability_tier_override: str | None = None,
    model_override: str | None = None,
) -> dict[str, Any]:
    role_map = build_role_routing_map(catalog)
    spec = role_map.get(role_id)
    if spec is None and profile_meta is None:
        raise KeyError(f"Unknown role_id: {role_id}")

    policy = str(catalog.get("default_provider_policy", "gemini_first_adaptive"))
    adaptive = is_adaptive_policy(catalog)

    tier = (
        capability_tier_override.strip()
        if isinstance(capability_tier_override, str) and capability_tier_override.strip()
        else (
            str(profile_meta.get("capability_tier", "")).strip()
            if isinstance(profile_meta, dict) and profile_meta.get("capability_tier")
            else str(spec["capability_tier"] if spec else "balanced_workhorse")
        )
    )
    advisory_gemini = str(spec["model"] if spec else "")
    primary = (
        str(model_override).strip()
        if isinstance(model_override, str) and model_override.strip()
        else (
            str(profile_meta.get("model", "")).strip()
            if isinstance(profile_meta, dict) and profile_meta.get("model")
            else ("inherit" if adaptive else advisory_gemini)
        )
    )
    fallback = (
        str(profile_meta.get("fallback_model", "")).strip()
        if isinstance(profile_meta, dict) and profile_meta.get("fallback_model")
        else str(spec["fallback_model"] if spec else "")
    )
    thinking = (
        str(profile_meta.get("thinking_level", "")).strip()
        if isinstance(profile_meta, dict) and profile_meta.get("thinking_level")
        else str(spec["thinking_level"] if spec else "medium")
    )
    swarm_alts = (
        dict(profile_meta.get("swarm_alternatives") or {})
        if isinstance(profile_meta, dict) and isinstance(profile_meta.get("swarm_alternatives"), dict)
        else dict(spec["swarm_alternatives"] if spec else {})
    )

    provider = preferred_provider.strip().lower() if preferred_provider else "gemini"
    if provider != "gemini" and provider not in ALLOWED_SWARM_PROVIDERS:
        raise ValueError(f"Unsupported provider '{provider}'; allowed: gemini, claude, openai, xai")

    override_active = prompt_allows_any_model(prompt, catalog)
    alt_missing = False

    if provider != "gemini" and override_active:
        tier_cfgs = catalog.get("capability_tiers") if isinstance(catalog.get("capability_tiers"), dict) else {}
        tier_cross = (tier_cfgs.get(tier) or {}).get("cross_family_examples") or {}
        suggested = model_override or swarm_alts.get(provider) or tier_cross.get(provider)
        if adaptive:
            chosen = str(suggested).strip() if isinstance(suggested, str) and suggested.strip() else "inherit"
            return {
                "role_id": role_id,
                "policy": policy,
                "capability_tier": tier,
                "provider": provider,
                "selected_model": chosen,
                "advisory_gemini_model": advisory_gemini,
                "thinking_level": thinking,
                "selection_reason": "autonomous_cross_family_selection",
                "override_active": True,
                "gemini_default": advisory_gemini or primary,
                "fallback_gemini": fallback,
                "swarm_alternatives": swarm_alts,
            }
        alt_providers = catalog.get("swarm_alternative_providers") or {}
        provider_models = (alt_providers.get(provider) or {}).get("models") or {}
        if isinstance(suggested, str) and suggested in provider_models:
            return {
                "role_id": role_id,
                "policy": policy,
                "capability_tier": tier,
                "provider": provider,
                "selected_model": suggested,
                "advisory_gemini_model": advisory_gemini,
                "thinking_level": thinking,
                "selection_reason": "explicit_any_model_override",
                "override_active": True,
                "gemini_default": advisory_gemini or primary,
                "fallback_gemini": fallback,
                "swarm_alternatives": swarm_alts,
            }
        alt_missing = True

    if primary == "inherit" and available_gemini is None and adaptive and provider == "gemini":
        return {
            "role_id": role_id,
            "policy": policy,
            "capability_tier": tier,
            "provider": "gemini",
            "selected_model": "inherit",
            "advisory_gemini_model": advisory_gemini,
            "thinking_level": thinking,
            "selection_reason": "adaptive_gemini_first_inherit",
            "override_active": override_active,
            "gemini_default": advisory_gemini or "inherit",
            "fallback_gemini": fallback,
            "swarm_alternatives": swarm_alts,
        }

    selected_gemini, reason = select_available_gemini_model(
        primary,
        fallback,
        catalog,
        available_gemini,
        capability_tier=tier,
    )
    if selected_gemini != "inherit":
        thinking = clamp_thinking_level(thinking, selected_gemini, catalog)
    if provider != "gemini" and not override_active:
        reason = f"{reason}_gemini_only_policy_enforced"
    elif alt_missing:
        reason = f"{reason}_swarm_alternative_unavailable"

    return {
        "role_id": role_id,
        "policy": policy,
        "capability_tier": tier,
        "provider": "gemini",
        "selected_model": selected_gemini,
        "advisory_gemini_model": advisory_gemini,
        "thinking_level": thinking,
        "selection_reason": reason,
        "override_active": override_active,
        "gemini_default": advisory_gemini or primary,
        "fallback_gemini": fallback,
        "swarm_alternatives": swarm_alts,
    }


def extract_generate_content_gemini_models(api_payload: dict[str, Any]) -> list[str]:
    models_raw = api_payload.get("models")
    if not isinstance(models_raw, list):
        raise ValueError("Gemini API response missing 'models' list")
    found: set[str] = set()
    for entry in models_raw:
        if not isinstance(entry, dict):
            continue
        raw_name = entry.get("name")
        if not isinstance(raw_name, str) or not raw_name.strip():
            continue
        methods = entry.get("supportedGenerationMethods")
        if isinstance(methods, list) and "generateContent" not in methods:
            continue
        model_id = normalize_gemini_model_name(raw_name)
        if PINNED_MODEL_RE.match(model_id):
            found.add(model_id)
    return sorted(found)


def fetch_gemini_models_live(
    endpoint: str,
    api_key: str,
    timeout_s: int = 20,
    max_pages: int = 20,
) -> dict[str, Any]:
    parsed_ep = urllib.parse.urlsplit(endpoint)
    base_params = [(k, v) for k, v in urllib.parse.parse_qsl(parsed_ep.query, keep_blank_values=True) if k != "pageToken"]
    if not any(k == "pageSize" for k, _ in base_params):
        base_params.append(("pageSize", "200"))

    all_models: list[Any] = []
    seen_tokens: set[str] = set()
    page_token: str | None = None
    pages = 0

    while pages < max_pages:
        params = list(base_params)
        if page_token:
            params.append(("pageToken", page_token))
        url = urllib.parse.urlunsplit(
            (parsed_ep.scheme, parsed_ep.netloc, parsed_ep.path, urllib.parse.urlencode(params), "")
        )
        req = urllib.request.Request(
            url,
            headers={
                "x-goog-api-key": api_key,
                "Accept": "application/json",
            },
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read().decode("utf-8")
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("Gemini API returned non-object payload")
        page_models = payload.get("models")
        if not isinstance(page_models, list):
            raise ValueError("Gemini API response missing 'models' list")
        all_models.extend(page_models)
        pages += 1

        next_tok = payload.get("nextPageToken")
        if not isinstance(next_tok, str) or not next_tok.strip() or next_tok in seen_tokens:
            break
        seen_tokens.add(next_tok)
        page_token = next_tok

    return {"models": all_models, "pages_fetched": pages}


def render_updated_profile_text(text: str, routing: dict[str, Any], *, pin_models: bool = False) -> str:
    newline = "\r\n" if "\r\n" in text else "\n"
    normalized = text.replace("\r\n", "\n")
    match = re.match(r"^---\n(.*?)\n---(?:\n(.*)|$)", normalized, re.DOTALL)
    if not match:
        raise ValueError("Profile missing YAML frontmatter")
    fm_lines = match.group(1).splitlines()
    body = match.group(2) or ""

    cleaned_lines: list[str] = []
    skip_indented = False
    insert_idx: int | None = None

    for line in fm_lines:
        if skip_indented:
            if not line.strip() or line[0].isspace():
                continue
            skip_indented = False
        if ":" in line and not line[0].isspace():
            key = line.split(":", 1)[0].strip()
            if key in MANAGED_FRONTMATTER_KEYS:
                if insert_idx is None:
                    insert_idx = len(cleaned_lines)
                skip_indented = True
                continue
            cleaned_lines.append(line)
            if key == "kind" and insert_idx is None:
                insert_idx = len(cleaned_lines)
        else:
            cleaned_lines.append(line)

    if insert_idx is None:
        insert_idx = len(cleaned_lines)

    tier = str(routing.get("capability_tier", "balanced_workhorse")).strip() or "balanced_workhorse"
    thinking = str(routing.get("thinking_level", "medium")).strip() or "medium"

    if pin_models:
        managed_block = [
            f"model: {routing['model']}",
            f"capability_tier: {tier}",
            f"fallback_model: {routing['fallback_model']}",
            f"thinking_level: {thinking}",
        ]
        alts = routing.get("swarm_alternatives") or {}
        if alts:
            managed_block.append("swarm_alternatives:")
            for provider in ALLOWED_SWARM_PROVIDERS:
                if provider in alts and str(alts[provider]).strip():
                    managed_block.append(f"  {provider}: {str(alts[provider]).strip()}")
    else:
        managed_block = [
            "model: inherit",
            f"capability_tier: {tier}",
            f"thinking_level: {thinking}",
        ]

    final_fm = cleaned_lines[:insert_idx] + managed_block + cleaned_lines[insert_idx:]
    rebuilt = "---\n" + "\n".join(final_fm) + "\n---\n" + body
    if newline == "\r\n":
        return rebuilt.replace("\n", "\r\n")
    return rebuilt


def sync_agents_from_catalog(
    root: Path,
    catalog: dict[str, Any],
    *,
    available_gemini: set[str] | None = None,
    apply_changes: bool = False,
    pin_models: bool = False,
) -> dict[str, Any]:
    role_map = build_role_routing_map(catalog)
    gemini_models = catalog.get("gemini_models") if isinstance(catalog.get("gemini_models"), dict) else {}
    agents_dir = root / ".gemini/agents"
    profiles = sorted(agents_dir.glob("*.md"))
    drifted: list[dict[str, Any]] = []
    explicit_pins: list[dict[str, Any]] = []
    updated: list[str] = []
    errors: list[str] = []

    for prof in profiles:
        role_id = prof.stem
        if role_id not in role_map:
            errors.append(f"{prof.name}: role missing from studio/model_catalog.json task_profiles")
            continue
        spec = dict(role_map[role_id])
        if pin_models and available_gemini is not None:
            selected, _ = select_available_gemini_model(
                spec["model"], spec["fallback_model"], catalog, available_gemini, catalog_only=True
            )
            spec["model"] = selected
            if selected != "inherit":
                spec["thinking_level"] = clamp_thinking_level(spec["thinking_level"], selected, catalog)
            exclude_set = {selected} if selected != "inherit" else set()
            if spec["fallback_model"] not in available_gemini or spec["fallback_model"] in exclude_set:
                fb_selected, _ = select_available_gemini_model(
                    spec["fallback_model"],
                    "",
                    catalog,
                    available_gemini,
                    exclude=exclude_set,
                    catalog_only=True,
                )
                if fb_selected == "inherit" and selected != "inherit":
                    fb_selected = selected
                if fb_selected != "inherit":
                    spec["fallback_model"] = fb_selected

        orig_text = prof.read_text(encoding="utf-8")
        parsed_orig = parse_frontmatter(orig_text)
        if not pin_models and parsed_orig is not None:
            meta_orig = parsed_orig[0]
            prev_model_str = str(meta_orig.get("model", "")).strip()
            prev_tier_str = str(meta_orig.get("capability_tier", "")).strip()
            prev_thinking_str = str(meta_orig.get("thinking_level", "")).strip()
            if (
                prev_model_str
                and prev_model_str != "inherit"
                and GENERIC_MODEL_ID_RE.match(prev_model_str)
                and not _is_deprecated_gemini_model(prev_model_str, gemini_models, catalog)
                and prev_tier_str == spec["capability_tier"]
                and prev_thinking_str == spec["thinking_level"]
            ):
                explicit_pins.append(
                    {
                        "role_id": role_id,
                        "model": prev_model_str,
                        "capability_tier": prev_tier_str,
                        "thinking_level": prev_thinking_str,
                    }
                )
                continue

        new_text = render_updated_profile_text(orig_text, spec, pin_models=pin_models)
        if new_text != orig_text:
            prev_model = parsed_orig[0].get("model") if parsed_orig else None
            prev_tier = parsed_orig[0].get("capability_tier") if parsed_orig else None
            drifted.append(
                {
                    "role_id": role_id,
                    "previous_model": prev_model,
                    "previous_capability_tier": prev_tier,
                    "expected_model": spec["model"] if pin_models else "inherit",
                    "expected_capability_tier": spec["capability_tier"],
                    "expected_fallback": spec["fallback_model"] if pin_models else "",
                    "expected_thinking_level": spec["thinking_level"],
                }
            )
            if apply_changes:
                prof.write_text(new_text, encoding="utf-8")
                updated.append(role_id)

    return {
        "valid": not errors and (apply_changes or not drifted),
        "applied": apply_changes,
        "mode": "pinned" if pin_models else "adaptive_inherit",
        "profiles_checked": len(profiles),
        "drifted_count": len(drifted),
        "drifted": drifted,
        "explicit_pin_count": len(explicit_pins),
        "explicit_pins": explicit_pins,
        "updated": updated,
        "errors": errors,
    }


def audit_model_efficiency(
    root: Path,
    catalog: dict[str, Any],
    *,
    available_gemini: set[str] | None = None,
    max_age_days: int | None = None,
    fail_on_stale: bool = False,
    today: dt.date | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    deprecated_pins: list[str] = []
    unlisted_models: list[str] = []

    policy = catalog.get("default_provider_policy")
    if not isinstance(policy, str) or policy not in VALID_PROVIDER_POLICIES:
        errors.append(
            f"studio/model_catalog.json: default_provider_policy must be one of {sorted(VALID_PROVIDER_POLICIES)}"
        )
    elif policy == "gemini_only":
        warnings.append(
            "studio/model_catalog.json uses legacy 'gemini_only' policy; migrate to 'gemini_first_adaptive'"
        )

    gemini_models = catalog.get("gemini_models")
    if not isinstance(gemini_models, dict):
        gemini_models = {}

    alt_providers = catalog.get("swarm_alternative_providers")
    if not isinstance(alt_providers, dict):
        alt_providers = {}

    known_catalog_models: set[str] = set(gemini_models.keys())
    for prov_name, prov_cfg in alt_providers.items():
        if not isinstance(prov_cfg, dict):
            continue
        prov_models_map = prov_cfg.get("models")
        if isinstance(prov_models_map, dict):
            known_catalog_models.update(prov_models_map.keys())
            for pm_id in prov_models_map.keys():
                pm_str = str(pm_id).strip()
                if _is_deprecated_gemini_model(pm_str, gemini_models, catalog):
                    warnings.append(
                        f"studio/model_catalog.json: swarm_alternative_providers.{prov_name}.models.{pm_str} is deprecated"
                    )
                    deprecated_pins.append(f"catalog:swarm_alternative_providers.{prov_name}={pm_str}")
        for pkey in ("default_model", "fallback_model"):
            pval = str(prov_cfg.get(pkey, "")).strip()
            if pval and _is_deprecated_gemini_model(pval, gemini_models, catalog):
                warnings.append(
                    f"studio/model_catalog.json: swarm_alternative_providers.{prov_name}.{pkey}='{pval}' is deprecated"
                )
                deprecated_pins.append(f"catalog:swarm_alternative_providers.{prov_name}.{pkey}={pval}")

    cap_tiers_cfg = catalog.get("capability_tiers")
    if isinstance(cap_tiers_cfg, dict):
        for tier_name, tier_cfg in cap_tiers_cfg.items():
            if not isinstance(tier_cfg, dict):
                continue
            for ex in tier_cfg.get("preferred_gemini_examples") or []:
                ex_str = str(ex).strip()
                if ex_str and _is_deprecated_gemini_model(ex_str, gemini_models, catalog):
                    warnings.append(
                        f"studio/model_catalog.json: capability_tiers.{tier_name}.preferred_gemini_examples contains deprecated model '{ex_str}'"
                    )
                    deprecated_pins.append(f"catalog:capability_tiers.{tier_name}.preferred_gemini_examples={ex_str}")
            cross_ex = tier_cfg.get("cross_family_examples")
            if isinstance(cross_ex, dict):
                for prov, ex_val in cross_ex.items():
                    ex_str = str(ex_val).strip()
                    if ex_str and _is_deprecated_gemini_model(ex_str, gemini_models, catalog):
                        warnings.append(
                            f"studio/model_catalog.json: capability_tiers.{tier_name}.cross_family_examples.{prov}='{ex_str}' is deprecated"
                        )
                        deprecated_pins.append(
                            f"catalog:capability_tiers.{tier_name}.cross_family_examples.{prov}={ex_str}"
                        )

    for fb_item in catalog.get("gemini_fallback_order") or []:
        fb_str = str(fb_item).strip()
        if fb_str and _is_deprecated_gemini_model(fb_str, gemini_models, catalog):
            warnings.append(
                f"studio/model_catalog.json: gemini_fallback_order contains deprecated model '{fb_str}'"
            )
            deprecated_pins.append(f"catalog:gemini_fallback_order={fb_str}")

    catalog_updated_str = str(catalog.get("catalog_updated", "")).strip()
    age_days: int | None = None
    stale_limit = (
        max_age_days
        if max_age_days is not None
        else int(catalog.get("advisory_refresh_days", catalog.get("max_staleness_days", 90)))
    )
    ref_today = today if today is not None else dt.date.today()
    if catalog_updated_str:
        try:
            updated_date = dt.date.fromisoformat(catalog_updated_str)
            age_days = (ref_today - updated_date).days
            if age_days > stale_limit:
                warnings.append(
                    f"studio/model_catalog.json is {age_days} days old (updated {catalog_updated_str}, "
                    f"advisory_refresh_days={stale_limit}); consider refreshing advisory benchmarks"
                )
        except ValueError:
            errors.append(f"studio/model_catalog.json: invalid ISO catalog_updated date '{catalog_updated_str}'")

    task_profiles = catalog.get("task_profiles")
    if not isinstance(task_profiles, dict) or not task_profiles:
        errors.append("studio/model_catalog.json: missing or empty task_profiles mapping")
    else:
        seen_catalog_roles: set[str] = set()
        for tname, tcfg in task_profiles.items():
            if not isinstance(tcfg, dict):
                errors.append(f"studio/model_catalog.json: task_profiles.{tname} must be an object")
                continue
            tier_val = tcfg.get("capability_tier")
            if tier_val is not None and str(tier_val).strip() not in VALID_CAPABILITY_TIERS:
                errors.append(
                    f"studio/model_catalog.json: task_profiles.{tname}.capability_tier '{tier_val}' is invalid"
                )
            for mkey in ("default_gemini_model", "fallback_gemini_model"):
                mval = str(tcfg.get(mkey, "")).strip()
                if not mval:
                    continue
                if _is_deprecated_gemini_model(mval, gemini_models, catalog):
                    warnings.append(f"studio/model_catalog.json: task_profiles.{tname}.{mkey}='{mval}' is deprecated")
                    deprecated_pins.append(f"catalog:{tname}.{mkey}={mval}")
                elif mval not in gemini_models:
                    unlisted_models.append(f"catalog:{tname}.{mkey}={mval}")
            t_alts = tcfg.get("swarm_alternatives")
            if isinstance(t_alts, dict):
                for prov, alt_val in t_alts.items():
                    alt_str = str(alt_val).strip()
                    if alt_str and _is_deprecated_gemini_model(alt_str, gemini_models, catalog):
                        warnings.append(
                            f"studio/model_catalog.json: task_profiles.{tname}.swarm_alternatives.{prov}='{alt_str}' is deprecated"
                        )
                        deprecated_pins.append(f"catalog:{tname}.swarm_alternatives.{prov}={alt_str}")
            for role in tcfg.get("roles") or []:
                if isinstance(role, str) and role.strip():
                    r_clean = role.strip()
                    if r_clean in seen_catalog_roles:
                        errors.append(
                            f"studio/model_catalog.json: duplicate task_profile assignment for role '{r_clean}'"
                        )
                    seen_catalog_roles.add(r_clean)

    role_map = build_role_routing_map(catalog)
    profiles = sorted((root / ".gemini/agents").glob("*.md"))
    profile_ids = {p.stem for p in profiles}
    catalog_ids = set(role_map.keys())

    for missing in sorted(profile_ids - catalog_ids):
        errors.append(f"studio/model_catalog.json: missing task_profile assignment for role '{missing}'")
    for extra in sorted(catalog_ids - profile_ids):
        errors.append(f"studio/model_catalog.json: unknown role '{extra}' has no .gemini/agents/{extra}.md")

    model_counts: dict[str, int] = {}
    tier_counts: dict[str, int] = {}
    for prof in profiles:
        parsed = parse_frontmatter(prof.read_text(encoding="utf-8"))
        if parsed is None:
            errors.append(f"{prof.name}: invalid or missing frontmatter")
            continue
        meta, _ = parsed
        model = str(meta.get("model", "")).strip()
        cap_tier = str(meta.get("capability_tier", "")).strip()
        fallback = str(meta.get("fallback_model", "")).strip()
        thinking = str(meta.get("thinking_level", "")).strip()
        alts = meta.get("swarm_alternatives")

        if not model:
            errors.append(f"{prof.name}: missing model")
        elif model != "inherit":
            if not GENERIC_MODEL_ID_RE.match(model):
                errors.append(f"{prof.name}: invalid model ID '{model}'")
            elif _is_deprecated_gemini_model(model, gemini_models, catalog):
                info = gemini_models.get(model) if isinstance(gemini_models.get(model), dict) else {}
                repl = info.get("replacement", "inherit or current Gemini model")
                warnings.append(f"{prof.name}: model '{model}' is deprecated (replace with '{repl}')")
                deprecated_pins.append(f"{prof.name}:{model}")
            elif model not in known_catalog_models:
                unlisted_models.append(f"{prof.name}:{model}")
            elif available_gemini is not None and PINNED_MODEL_RE.match(model) and model not in available_gemini:
                warnings.append(
                    f"{prof.name}: pinned model '{model}' is not listed in configured Google/Gemini account models"
                )

        if cap_tier:
            if cap_tier not in VALID_CAPABILITY_TIERS:
                errors.append(
                    f"{prof.name}: capability_tier '{cap_tier}' must be one of {sorted(VALID_CAPABILITY_TIERS)}"
                )
            else:
                tier_counts[cap_tier] = tier_counts.get(cap_tier, 0) + 1

        if fallback:
            if fallback != "inherit" and not GENERIC_MODEL_ID_RE.match(fallback):
                errors.append(f"{prof.name}: invalid fallback_model '{fallback}'")
            elif _is_deprecated_gemini_model(fallback, gemini_models, catalog):
                warnings.append(f"{prof.name}: fallback_model '{fallback}' is deprecated")
                deprecated_pins.append(f"{prof.name}:fallback={fallback}")
            elif fallback != "inherit" and fallback not in known_catalog_models:
                unlisted_models.append(f"{prof.name}:fallback={fallback}")

        if thinking not in VALID_THINKING_LEVELS:
            errors.append(f"{prof.name}: invalid or missing thinking_level '{thinking}'")

        if alts is not None and alts != "":
            if not isinstance(alts, dict):
                errors.append(f"{prof.name}: swarm_alternatives must be a YAML mapping")
            else:
                for prov, alt_model in alts.items():
                    if prov not in ALLOWED_SWARM_PROVIDERS:
                        errors.append(f"{prof.name}: unsupported swarm_alternatives provider '{prov}'")
                        continue
                    alt_str = str(alt_model).strip()
                    if not alt_str:
                        errors.append(f"{prof.name}: swarm_alternatives.{prov} must be non-empty")
                    elif _is_deprecated_gemini_model(alt_str, gemini_models, catalog):
                        warnings.append(f"{prof.name}: swarm_alternatives.{prov}='{alt_str}' is deprecated")
                        deprecated_pins.append(f"{prof.name}:{prov}={alt_str}")
                    else:
                        prov_models = (alt_providers.get(prov) or {}).get("models") or {}
                        if prov_models and alt_str not in prov_models:
                            unlisted_models.append(f"{prof.name}:{prov}={alt_str}")

        model_counts[model] = model_counts.get(model, 0) + 1

    report: dict[str, Any] = {
        "valid": not errors,
        "policy": policy,
        "autonomous_cross_family_routing": is_adaptive_policy(catalog),
        "override_trigger_phrase": catalog.get("override_trigger_phrase", ""),
        "catalog_updated": catalog_updated_str,
        "catalog_age_days": age_days,
        "advisory_refresh_days": stale_limit,
        "max_staleness_days": stale_limit,
        "profiles_audited": len(profiles),
        "gemini_model_distribution": dict(sorted(model_counts.items())),
        "capability_tier_distribution": dict(sorted(tier_counts.items())),
        "available_models_checked": len(available_gemini) if available_gemini is not None else None,
        "deprecated_pins": sorted(set(deprecated_pins)),
        "unlisted_models": sorted(set(unlisted_models)),
        "errors": errors,
        "warnings": warnings,
    }
    if fail_on_stale:
        report["fail_on_stale_ignored_advisory_policy"] = True
    return report


def build_token_report(
    root: Path,
    *,
    max_agent_tokens: int | None = None,
    max_gemini_md_tokens: int | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    sections: dict[str, dict[str, Any]] = {}

    gemini_md = root / "GEMINI.md"
    gemini_tokens = estimate_tokens(gemini_md.read_text(encoding="utf-8")) if gemini_md.is_file() else 0
    sections["GEMINI.md"] = {"files": 1 if gemini_md.is_file() else 0, "estimated_tokens": gemini_tokens}
    if max_gemini_md_tokens is not None and gemini_tokens > max_gemini_md_tokens:
        errors.append(
            f"GEMINI.md estimated tokens ({gemini_tokens}) exceeds budget ({max_gemini_md_tokens}). "
            "Ask the project owner directly before raising --max-gemini-md-tokens."
        )

    agents_md = root / "AGENTS.md"
    agents_tokens = estimate_tokens(agents_md.read_text(encoding="utf-8")) if agents_md.is_file() else 0
    sections["AGENTS.md"] = {"files": 1 if agents_md.is_file() else 0, "estimated_tokens": agents_tokens}
    if agents_md.is_file() and agents_tokens > 100:
        errors.append(f"AGENTS.md estimated tokens ({agents_tokens}) exceeds thin-pointer ceiling (100)")

    claude_md = root / "CLAUDE.md"
    claude_tokens = estimate_tokens(claude_md.read_text(encoding="utf-8")) if claude_md.is_file() else 0
    sections["CLAUDE.md"] = {"files": 1 if claude_md.is_file() else 0, "estimated_tokens": claude_tokens}
    if claude_md.is_file() and claude_tokens > 40:
        errors.append(f"CLAUDE.md estimated tokens ({claude_tokens}) exceeds thin-pointer ceiling (40)")

    agent_entries: list[dict[str, Any]] = []
    line_freq: dict[str, int] = {}
    for prof in sorted((root / ".gemini/agents").glob("*.md")):
        txt = prof.read_text(encoding="utf-8")
        toks = estimate_tokens(txt)
        agent_entries.append({"file": prof.name, "bytes": len(txt.encode("utf-8")), "estimated_tokens": toks})
        if max_agent_tokens is not None and toks > max_agent_tokens:
            errors.append(f".gemini/agents/{prof.name} estimated tokens ({toks}) exceeds budget ({max_agent_tokens})")
        for raw_ln in txt.splitlines():
            s = raw_ln.strip()
            if len(s) >= 80:
                line_freq[s] = line_freq.get(s, 0) + 1

    duplicated_boilerplate = [
        {"count": cnt, "line_preview": ln[:100]}
        for ln, cnt in sorted(line_freq.items(), key=lambda kv: -kv[1])
        if cnt >= 5
    ]

    agent_total_tokens = sum(e["estimated_tokens"] for e in agent_entries)
    sections["agents"] = {
        "files": len(agent_entries),
        "estimated_tokens": agent_total_tokens,
        "avg_tokens": (agent_total_tokens // len(agent_entries)) if agent_entries else 0,
        "max_agent": max(agent_entries, key=lambda e: e["estimated_tokens"]) if agent_entries else None,
        "duplicated_boilerplate_lines": duplicated_boilerplate,
    }

    for label, pattern_paths in (
        ("studio_docs", sorted((root / "studio").glob("*.md")) if (root / "studio").is_dir() else []),
        ("rules", sorted((root / ".agents/rules").glob("*.md")) if (root / ".agents/rules").is_dir() else []),
        ("skills_entry_md", sorted((root / ".agents/skills").glob("*/SKILL.md")) if (root / ".agents/skills").is_dir() else []),
        ("wiki_docs", sorted((root / "wiki").glob("*.md")) if (root / "wiki").is_dir() else []),
    ):
        total_tok = sum(estimate_tokens(p.read_text(encoding="utf-8")) for p in pattern_paths)
        sections[label] = {"files": len(pattern_paths), "estimated_tokens": total_tok}
        if label == "rules":
            for rp in pattern_paths:
                rbytes = len(rp.read_text(encoding="utf-8").encode("utf-8"))
                if rbytes > 24000:
                    errors.append(f".agents/rules/{rp.name} size ({rbytes} B) exceeds 24000 B Antigravity rule cap")

    settings_path = root / ".gemini/settings.json"
    mcp_browsers_headless = False
    if settings_path.is_file():
        try:
            sdoc = json.loads(settings_path.read_text(encoding="utf-8"))
            servers = sdoc.get("mcpServers") or {}
            browsers = [servers.get(name) for name in BROWSER_MCP_SERVERS if isinstance(servers.get(name), dict)]
            mcp_browsers_headless = bool(browsers) and all("--headless" in (b.get("args") or []) for b in browsers)
        except (OSError, json.JSONDecodeError, AttributeError):
            mcp_browsers_headless = False

    return {
        "valid": not errors,
        "sections": sections,
        "mcp_browsers_headless": mcp_browsers_headless,
        "errors": errors,
    }


def cmd_audit(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    catalog = load_catalog(root, Path(args.catalog) if args.catalog else None)
    available = parse_available_models(
        root,
        available_csv=args.available_models,
        available_file=Path(args.available_models_file) if args.available_models_file else None,
    )
    today = dt.date.fromisoformat(args.today) if args.today else None
    report = audit_model_efficiency(
        root,
        catalog,
        available_gemini=available,
        max_age_days=args.max_age_days,
        fail_on_stale=args.fail_on_stale,
        today=today,
    )
    print(json.dumps(report, indent=2))
    return 0 if report["valid"] else 1


def cmd_resolve(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    catalog = load_catalog(root, Path(args.catalog) if args.catalog else None)
    available = parse_available_models(
        root,
        available_csv=args.available_models,
        available_file=Path(args.available_models_file) if args.available_models_file else None,
    )
    if args.all:
        profiles = sorted((root / ".gemini/agents").glob("*.md"))
        results = []
        for prof in profiles:
            parsed = parse_frontmatter(prof.read_text(encoding="utf-8"))
            meta = parsed[0] if parsed else None
            results.append(
                resolve_role_model(
                    prof.stem,
                    catalog,
                    prompt=args.prompt,
                    preferred_provider=args.provider,
                    available_gemini=available,
                    profile_meta=meta,
                    capability_tier_override=args.tier,
                    model_override=args.model,
                )
            )
        print(json.dumps({"policy": catalog.get("default_provider_policy"), "roles": results}, indent=2))
        return 0

    if not args.role:
        print(json.dumps({"error": "Specify --role <role_id> or --all"}, indent=2), file=sys.stderr)
        return 2

    prof_path = root / ".gemini/agents" / f"{args.role}.md"
    meta = None
    if prof_path.is_file():
        parsed = parse_frontmatter(prof_path.read_text(encoding="utf-8"))
        meta = parsed[0] if parsed else None
    res = resolve_role_model(
        args.role,
        catalog,
        prompt=args.prompt,
        preferred_provider=args.provider,
        available_gemini=available,
        profile_meta=meta,
        capability_tier_override=args.tier,
        model_override=args.model,
    )
    print(json.dumps(res, indent=2))
    return 0


def cmd_sync_gemini(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    catalog = load_catalog(root, Path(args.catalog) if args.catalog else None)
    if args.mock_response:
        payload = json.loads(Path(args.mock_response).read_text(encoding="utf-8"))
    else:
        api_key = os.environ.get("GEMINI_API_KEY", "").strip() or os.environ.get("GOOGLE_API_KEY", "").strip()
        if not api_key:
            print(
                json.dumps(
                    {
                        "valid": False,
                        "error": "GEMINI_API_KEY or GOOGLE_API_KEY environment variable is required for live sync-gemini (or pass --mock-response)",
                    },
                    indent=2,
                ),
                file=sys.stderr,
            )
            return 2
        endpoint = str(
            catalog.get("gemini_api_models_endpoint", "https://generativelanguage.googleapis.com/v1beta/models")
        )
        try:
            payload = fetch_gemini_models_live(endpoint, api_key)
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
            print(json.dumps({"valid": False, "error": str(exc)}, indent=2), file=sys.stderr)
            return 1

    available_list = extract_generate_content_gemini_models(payload)
    out_path = Path(args.output) if args.output else (root / DEFAULT_AVAILABLE_CACHE_REL)
    if not available_list:
        output_summary = {
            "valid": False,
            "error": "No generateContent-capable Gemini models returned; existing cache preserved",
            "cache_path": out_path.as_posix(),
            "cache_written": False,
            "available_gemini_models": [],
            "new_unregistered_models": [],
            "agent_sync": None,
        }
        print(json.dumps(output_summary, indent=2))
        return 1

    cache_doc = {
        "synced_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "mock" if args.mock_response else "google_gemini_api",
        "available_gemini_models": available_list,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(cache_doc, indent=2) + "\n", encoding="utf-8")

    catalog_models = set((catalog.get("gemini_models") or {}).keys())
    new_unregistered = sorted(set(available_list) - catalog_models)

    sync_res = sync_agents_from_catalog(
        root,
        catalog,
        available_gemini=set(available_list),
        apply_changes=bool(args.apply),
        pin_models=bool(args.pin_models),
    )
    output_summary = {
        "valid": bool(available_list) and sync_res["valid"],
        "cache_path": out_path.as_posix(),
        "cache_written": True,
        "available_gemini_models": available_list,
        "new_unregistered_models": new_unregistered,
        "agent_sync": sync_res,
    }
    print(json.dumps(output_summary, indent=2))
    return 0 if output_summary["valid"] else 1


def cmd_sync_agents(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    catalog = load_catalog(root, Path(args.catalog) if args.catalog else None)
    available = parse_available_models(
        root,
        available_csv=args.available_models,
        available_file=Path(args.available_models_file) if args.available_models_file else None,
    )
    res = sync_agents_from_catalog(
        root,
        catalog,
        available_gemini=available,
        apply_changes=bool(args.apply and not args.check),
        pin_models=bool(args.pin_models),
    )
    print(json.dumps(res, indent=2))
    return 0 if res["valid"] else 1


def cmd_token_report(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    report = build_token_report(
        root,
        max_agent_tokens=args.max_agent_tokens,
        max_gemini_md_tokens=args.max_gemini_md_tokens,
    )
    print(json.dumps(report, indent=2))
    return 0 if report["valid"] else 1


def build_parser() -> argparse.ArgumentParser:
    default_root = str(Path(__file__).resolve().parents[1])
    parser = argparse.ArgumentParser(
        prog="model_efficiency.py",
        description="Audit, resolve, and synchronize adaptive Google/Gemini-first capability-tier routing and token budgets.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", default=default_root)
    common.add_argument("--catalog", default=None)

    p_audit = sub.add_parser("audit", parents=[common], help="Validate model_catalog.json policy, advisory freshness, and agent profiles")
    p_audit.add_argument("--available-models", default=None)
    p_audit.add_argument("--available-models-file", default=None)
    p_audit.add_argument("--max-age-days", type=int, default=None)
    p_audit.add_argument("--fail-on-stale", action="store_true")
    p_audit.add_argument("--today", default=None)
    p_audit.add_argument("--json", action="store_true")
    p_audit.set_defaults(func=cmd_audit)

    p_resolve = sub.add_parser("resolve", parents=[common], help="Resolve the effective model for a role under adaptive Gemini-first routing")
    p_resolve.add_argument("--role", default=None)
    p_resolve.add_argument("--all", action="store_true")
    p_resolve.add_argument("--prompt", default="")
    p_resolve.add_argument("--provider", default="gemini")
    p_resolve.add_argument("--tier", default=None)
    p_resolve.add_argument("--model", default=None)
    p_resolve.add_argument("--available-models", default=None)
    p_resolve.add_argument("--available-models-file", default=None)
    p_resolve.set_defaults(func=cmd_resolve)

    p_sync_g = sub.add_parser("sync-gemini", parents=[common], help="Check live Google/Gemini API model availability against the advisory catalog")
    p_sync_g.add_argument("--mock-response", default=None)
    p_sync_g.add_argument("--output", default=None)
    p_sync_g.add_argument("--apply", action="store_true")
    p_sync_g.add_argument("--pin-models", action="store_true")
    p_sync_g.set_defaults(func=cmd_sync_gemini)

    p_sync_a = sub.add_parser("sync-agents", parents=[common], help="Check or apply adaptive capability-tier routing (or --pin-models) onto .gemini/agents profiles")
    p_sync_a.add_argument("--available-models", default=None)
    p_sync_a.add_argument("--available-models-file", default=None)
    p_sync_a.add_argument("--apply", action="store_true")
    p_sync_a.add_argument("--check", action="store_true")
    p_sync_a.add_argument("--pin-models", action="store_true")
    p_sync_a.set_defaults(func=cmd_sync_agents)

    p_tok = sub.add_parser("token-report", parents=[common], help="Report estimated token budgets for GEMINI.md, agent profiles, skills, and wiki")
    p_tok.add_argument("--max-agent-tokens", type=int, default=None)
    p_tok.add_argument("--max-gemini-md-tokens", type=int, default=None)
    p_tok.add_argument("--json", action="store_true")
    p_tok.set_defaults(func=cmd_token_report)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (FileNotFoundError, KeyError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, indent=2), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

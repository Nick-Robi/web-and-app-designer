import json
from pathlib import Path

DEFAULT_AVAILABLE_CACHE_REL = Path(".gemini/available_models.json")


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

from __future__ import annotations

import math
import re


NAMED_COLORS = {"black": "#000000", "white": "#ffffff", "transparent": "#00000000"}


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

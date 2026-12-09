"""Platform presets, layout modes (letterbox / fullframe), fonts, top-text presets."""
from __future__ import annotations

import copy
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Optional

import yaml

from .errors import ConfigError

# ---------------------------------------------------------------- platforms
# Limits change over time. Verify against the platform and override in
# config/platforms.yaml (or per story with output.max_seconds).
DEFAULT_PLATFORMS: dict[str, dict[str, Any]] = {
    "x":      {"canvas": {"width": 1080, "height": 1920, "fps": 24}, "max_seconds": 140,
               "notes": "X regular accounts: up to 2:20. H.264/AAC mp4."},
    "tiktok": {"canvas": {"width": 1080, "height": 1920, "fps": 30}, "max_seconds": 180,
               "notes": "9:16, 1080x1920. Check current max length."},
    "reels":  {"canvas": {"width": 1080, "height": 1920, "fps": 30}, "max_seconds": 90,
               "notes": "Instagram Reels 9:16. Check current max length."},
    "shorts": {"canvas": {"width": 1080, "height": 1920, "fps": 30}, "max_seconds": 180,
               "notes": "YouTube Shorts 9:16. Check current max length."},
}

MODES = ("letterbox", "fullframe")

DEFAULT_OUTPUT: dict[str, Any] = {
    "fps": None,               # None -> platform/canvas fps
    "max_seconds": None,       # None -> platform max
    "crf": 20,                 # master quality
    "compact_variant": True,   # also write a 720-wide, ~2.5 Mbps, H.264 Main copy
    "compact_width": 720,
    "compact_bitrate": "2500k",
    "end_fade": 0.0,           # seconds of fade-to-black at the very end (0 = off)
}

DEFAULT_TRANSITION = {"name": "fade", "duration": 0.6}

# ffmpeg xfade transitions exposed to configs.
XFADE_NAMES = {
    "fade", "fadeblack", "fadewhite", "dissolve", "distance", "wipeleft", "wiperight",
    "wipeup", "wipedown", "slideleft", "slideright", "slideup", "slidedown",
    "circleopen", "circleclose", "smoothleft", "smoothright", "smoothup", "smoothdown",
    "radial", "zoomin", "fadegrays", "pixelize", "hblur",
}

DEFAULT_DUCKING = {"enabled": True, "under": "sfx", "threshold": 0.05, "ratio": 6.0, "attack": 20, "release": 400}

FONT_DIRS = [
    "/usr/share/fonts", "/usr/local/share/fonts", str(Path.home() / ".fonts"),
    str(Path.home() / ".local/share/fonts"), "/Library/Fonts", "/System/Library/Fonts",
    "/System/Library/Fonts/Supplemental", "C:/Windows/Fonts",
]


def deep_merge(base: dict, override: Optional[dict]) -> dict:
    out = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def load_yaml(path) -> Any:
    path = Path(path)
    try:
        with path.open("r", encoding="utf-8") as fh:
            return yaml.safe_load(fh)
    except FileNotFoundError:
        raise ConfigError(f"file not found: {path}")
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid YAML: {exc}", str(path))


def find_repo_root(start) -> Optional[Path]:
    """Walk up from ``start`` to a folder holding config/platforms.yaml."""
    p = Path(start).resolve()
    for cand in [p, *p.parents]:
        if (cand / "config" / "platforms.yaml").is_file():
            return cand
    return None


def load_platforms(story_dir: Path) -> dict[str, dict[str, Any]]:
    platforms = copy.deepcopy(DEFAULT_PLATFORMS)
    root = find_repo_root(story_dir)
    if root:
        data = load_yaml(root / "config" / "platforms.yaml") or {}
        platforms = deep_merge(platforms, data.get("platforms", {}))
    return platforms


def _even(x: float) -> int:
    return int(2 * round(x / 2))


def _aspect(text: str) -> float:
    try:
        a, b = str(text).split(":")
        return float(a) / float(b)
    except (ValueError, ZeroDivisionError):
        raise ConfigError(f"layout.strip.aspect must look like '16:9' (got {text!r})")


def build_layout(platform_cfg: dict, mode: str, overrides: Optional[dict], n_text_lines: int) -> dict:
    """Derive canvas / strip / text from platform + mode, then apply user overrides.

    letterbox: a strip (default 16:9) centred on a black canvas, text above it.
    fullframe: the clip fills the canvas (cover/crop), text on a translucent box near the top.
    Sizes scale with canvas width (reference design: 1080 wide, 46px text).
    """
    overrides = overrides or {}
    canvas = deep_merge(platform_cfg["canvas"], overrides.get("canvas"))
    cw, ch = canvas["width"], canvas["height"]
    scale = cw / 1080.0
    if mode == "letterbox":
        sw = cw
        sh = _even(sw / _aspect(overrides.get("strip", {}).get("aspect", "16:9")))
        strip = {"width": sw, "height": sh, "y": _even((ch - sh) / 2), "fit": "contain"}
        text = {"size": max(8, round(46 * scale)), "box": False}
    else:
        strip = {"width": cw, "height": ch, "y": 0, "fit": "cover"}
        text = {"size": max(8, round(56 * scale)), "box": True}
    strip = deep_merge(strip, {k: v for k, v in overrides.get("strip", {}).items() if k != "aspect"})
    text_defaults = {
        "font": "DejaVuSans-Bold", "color": "white", "line_spacing": 1.3,
        "border_width": 0, "border_color": "black",
        "box_color": "black@0.55", "box_padding": max(4, round(16 * scale)),
        "max_chars_per_line": 34, "y": "auto",
    }
    text = deep_merge(deep_merge(text_defaults, text), overrides.get("text"))
    line_h = int(text["size"] * text["line_spacing"])
    if text["y"] == "auto":
        if mode == "letterbox":
            # last text line sits 116px (at 1080w) above the strip; extra lines stack upward
            gap = text.get("bottom_gap", round(116 * scale))
            text["y"] = max(0, strip["y"] - gap - (max(n_text_lines, 1) - 1) * line_h)
        else:
            text["y"] = round(ch * 0.07)
    text["line_height"] = line_h
    return {"mode": mode, "canvas": canvas, "strip": strip, "text": text}


def validate_layout(layout: dict) -> list[str]:
    problems: list[str] = []
    c, s, t = layout["canvas"], layout["strip"], layout["text"]

    def pos_int(where: str, d: dict, key: str, even: bool = False, zero_ok: bool = False):
        v = d.get(key)
        if not isinstance(v, int) or isinstance(v, bool) or v < (0 if zero_ok else 1):
            problems.append(f"layout.{where}.{key} must be a positive integer (got {v!r})")
            return None
        if even and v % 2:
            problems.append(f"layout.{where}.{key} must be even for H.264 (got {v})")
        return v

    cw, ch = pos_int("canvas", c, "width", True), pos_int("canvas", c, "height", True)
    pos_int("canvas", c, "fps")
    sw, sh = pos_int("strip", s, "width", True), pos_int("strip", s, "height", True)
    sy = pos_int("strip", s, "y", True, zero_ok=True)
    if cw and sw and sw > cw:
        problems.append(f"layout.strip.width ({sw}) is wider than the canvas ({cw})")
    if ch and sh and sy is not None and sy + sh > ch:
        problems.append(f"layout.strip.y + height ({sy + sh}) goes past the canvas height ({ch})")
    if s.get("fit") not in ("contain", "cover"):
        problems.append(f"layout.strip.fit must be 'contain' or 'cover' (got {s.get('fit')!r})")
    if not isinstance(t.get("size"), (int, float)) or t["size"] <= 0:
        problems.append(f"layout.text.size must be > 0 (got {t.get('size')!r})")
    if not isinstance(t.get("y"), (int, float)) or t["y"] < 0:
        problems.append(f"layout.text.y must be >= 0 or 'auto' (got {t.get('y')!r})")
    if not isinstance(t.get("line_spacing"), (int, float)) or t["line_spacing"] <= 0:
        problems.append("layout.text.line_spacing must be > 0")
    return problems


def resolve_font(font: str) -> str:
    """Resolve a font name or path to a .ttf/.otf file path."""
    if not font:
        raise ConfigError("layout.text.font is empty")
    direct = Path(font).expanduser()
    if direct.is_file():
        return str(direct)
    names = [font] if font.lower().endswith((".ttf", ".otf", ".ttc")) else [f"{font}.ttf", f"{font}.otf", f"{font}.ttc"]
    for base in FONT_DIRS:
        if not os.path.isdir(base):
            continue
        for root, _dirs, files in os.walk(base):
            for n in names:
                if n in files:
                    return str(Path(root) / n)
    if shutil.which("fc-match"):
        try:
            out = subprocess.run(["fc-match", "-f", "%{file}", font], capture_output=True, text=True, timeout=10)
            if out.returncode == 0 and out.stdout and Path(out.stdout).is_file():
                norm = lambda x: x.lower().replace(" ", "").replace("-", "")
                if norm(font) in norm(Path(out.stdout).name):
                    return out.stdout
        except (OSError, subprocess.SubprocessError):
            pass
    raise ConfigError(f"font {font!r} not found. Set layout.text.font to a .ttf path (e.g. DejaVuSans-Bold.ttf).")


def load_presets(story_dir: Path) -> dict[str, list[str]]:
    root = find_repo_root(story_dir)
    if not root:
        return {}
    f = root / "config" / "top_text_presets.yaml"
    if not f.is_file():
        return {}
    data = load_yaml(f) or {}
    return {k: [str(x) for x in v] for k, v in (data.get("presets") or {}).items() if isinstance(v, list)}

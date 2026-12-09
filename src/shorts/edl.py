"""EDL helpers: export the resolved cut list of a story as JSON, import a plain EDL into an `edit:` block.

EDL JSON shape (compatible with the hand-made lists used while building the reference short):
{"cuts": [{"clip": "<shot id>", "src_in": 0.4, "src_out": 2.6, "out_start": 0.0, "env": "uw"}], "total": 59.7}
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from .compose import is_cut, segment_durations, timeline
from .errors import ConfigError
from .media import probe
from .story import Story


def export_edl(story: Story) -> dict[str, Any]:
    infos = [probe(s.clip) for s in story.segments]
    durs = segment_durations(story, infos)
    T = 0.0 if is_cut(story) else story.transition["duration"]
    starts, total = timeline(durs, T)
    cuts = []
    for seg, d, st in zip(story.segments, durs, starts):
        c: dict[str, Any] = {"clip": seg.shot, "src_in": round(seg.start, 3), "src_out": round(seg.start + d, 3),
                             "out_start": round(st, 3)}
        if seg.env:
            c["env"] = seg.env
        if seg.gain_db:
            c["gain_db"] = seg.gain_db
        cuts.append(c)
    return {"cuts": cuts, "total": round(total, 3)}


def edl_to_edit(edl: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert EDL JSON into the story `edit:` list (shot ids = EDL clip names)."""
    cuts = edl.get("cuts") if isinstance(edl, dict) else None
    if not isinstance(cuts, list) or not cuts:
        raise ConfigError("EDL must be an object with a non-empty 'cuts' list", "edl")
    problems, edit = [], []
    for i, c in enumerate(cuts):
        if not isinstance(c, dict) or "clip" not in c or "src_in" not in c or "src_out" not in c:
            problems.append(f"cuts[{i}] needs clip, src_in and src_out")
            continue
        if c["src_out"] - c["src_in"] < 0.2:
            problems.append(f"cuts[{i}] is shorter than 0.2 s")
            continue
        e: dict[str, Any] = {"shot": str(c["clip"]), "in": c["src_in"], "out": c["src_out"]}
        if c.get("env"):
            e["env"] = c["env"]
        if c.get("gain_db"):
            e["gain_db"] = c["gain_db"]
        edit.append(e)
    if problems:
        raise ConfigError(problems, "edl")
    return edit


def edit_yaml(edit: list[dict[str, Any]]) -> str:
    return yaml.safe_dump({"edit": edit}, sort_keys=False, default_flow_style=None)


def load_edl(path) -> dict[str, Any]:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"cannot read EDL: {exc}", str(path))

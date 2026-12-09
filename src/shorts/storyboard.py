"""`plan` output: shot list + ready-to-paste prompts + continuity instructions (text or JSON)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from .prompts import describe_character, image_prompt, negative_terms, sound_notes, video_prompt
from .story import Story


def _rel(p: Optional[Path], base: Path) -> str:
    if p is None:
        return "-"
    try:
        return str(p.relative_to(base))
    except ValueError:
        return str(p)


def plan_data(story: Story, *, frames_dir: str = "frames") -> dict:
    shots = []
    prev = None
    for i, shot in enumerate(story.shots, 1):
        entry = {
            "index": i, "id": shot.id, "clip": _rel(shot.clip, story.dir), "trim_seconds": shot.seconds,
            "characters": shot.characters, "location": shot.location, "continuity": shot.continuity,
            "image_prompt": image_prompt(story, shot), "video_prompt": video_prompt(story, shot),
            "negative": negative_terms(story, shot), "sound": sound_notes(shot),
        }
        if shot.continuity == "last_frame_of_prev" and prev is not None:
            start = f"{frames_dir}/{shot.id}_start.png"
            entry["start_frame"] = start
            entry["start_frame_command"] = f"make_video lastframe {_rel(prev.clip, story.dir)} -o {start}"
        else:
            entry["start_frame"] = _rel(shot.keyframe, story.dir) if shot.keyframe else None
        shots.append(entry)
        prev = shot
    edit = [{"shot": g.shot, "in": g.start, "out": g.end, "env": g.env} for g in story.segments] if story.edit_mode else []
    return {
        "edit": edit, "transition": story.transition["name"],
        "title": story.title, "style": story.style, "platform": story.platform, "mode": story.layout["mode"],
        "canvas": story.layout["canvas"], "top_text": story.top_text,
        "max_seconds": story.output["max_seconds"],
        "characters": {c.id: describe_character(c) for c in story.characters.values()}, "shots": shots,
    }


def render_plan_json(story: Story, **kw) -> str:
    return json.dumps(plan_data(story, **kw), ensure_ascii=False, indent=2)


def render_plan(story: Story, *, frames_dir: str = "frames") -> str:
    d = plan_data(story, frames_dir=frames_dir)
    out: list[str] = []
    ap = out.append
    ap(f"# {d['title']}")
    ap("")
    ap(f"Style: {d['style']}")
    ap(f"Format: {d['platform']} / {d['mode']} / {d['canvas']['width']}x{d['canvas']['height']}  |  max {d['max_seconds']}s")
    ap(f"Top text: {' / '.join(d['top_text']) if d['top_text'] else '(none)'}")
    ap(f"Shots: {len(d['shots'])}  |  transition: {story.transition['name']} {story.transition['duration']}s")
    if d["edit"]:
        ap(f"Edit: {len(d['edit'])} cuts ({d['transition']}), average {sum((e['out'] or 0) - e['in'] for e in d['edit']) / len(d['edit']):.1f}s per cut")
    ap("")
    ap("## Characters (paste into every prompt / use as reference sheet prompt)")
    for cid, desc in d["characters"].items():
        ap(f"- **{cid}**: {desc}")
    ap("")
    for s in d["shots"]:
        ap(f"## Shot {s['index']}: {s['id']}")
        ap(f"- clip: `{s['clip']}`" + (f"  (trim to {s['trim_seconds']}s)" if s["trim_seconds"] else ""))
        ap(f"- characters: {', '.join(s['characters']) or '-'}" + (f"  |  location: {s['location']}" if s["location"] else ""))
        ap(f"- continuity: **{s['continuity']}**")
        if s.get("start_frame_command"):
            ap(f"  - start frame = last frame of the previous clip: `{s['start_frame_command']}`")
            ap(f"  - use `{s['start_frame']}` as the start image for this shot")
        else:
            ap(f"  - start frame: `{s['start_frame'] or 'generate from the image prompt'}`")
        for line in s["sound"]:
            ap(f"- sound: {line}")
        ap("")
        ap("**Image prompt**")
        ap("```")
        ap(s["image_prompt"])
        ap("```")
        ap("**Video prompt**")
        ap("```")
        ap(s["video_prompt"])
        ap("```")
        ap("")
    ap("## Next")
    ap("1. Generate keyframes, then clips, with whatever video model you have; save to the `clip:` paths.")
    ap("2. `make_video render <story.yaml>` then `make_video qc <output.mp4>`.")
    return "\n".join(out) + "\n"

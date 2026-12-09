"""Build copy-paste prompts from character files + shot fields. Model-agnostic plain text.

Idea credits (see THIRD_PARTY_NOTICES.md): staged story -> character reference -> keyframe -> clip
flow from ViMax (MIT); repeating fixed "identity anchors" for each character in every prompt
from LocalMiniDrama (MIT). Only the concepts are used; the code here is original.
"""
from __future__ import annotations

from .story import Character, Shot, Story

COMMON_NEGATIVE = ["on-screen text", "subtitles", "watermark", "logo", "extra limbs", "deformed faces", "double faces", "morphing"]


NON_VISUAL_FIELDS = {"personality", "voice", "role", "notes", "backstory"}


def describe_character(ch: Character, *, visual_only: bool = True) -> str:
    """Stable description block. The same text goes into every prompt for that character."""
    parts = [f"{ch.name} ({ch.species})" if ch.name.lower() != ch.species.lower() else ch.species]
    for key, value in ch.fields.items():
        if visual_only and key in NON_VISUAL_FIELDS:
            continue
        if value.strip().lower() not in ("none", "n/a"):
            parts.append(f"{key.replace('_', ' ')}: {value}")
    if ch.anchors:
        parts.append("always: " + "; ".join(ch.anchors))
    return ". ".join(parts) + "."


def _cast(story: Story, shot: Shot) -> list[Character]:
    return [story.characters[c] for c in shot.characters if c in story.characters]


def negative_terms(story: Story, shot: Shot) -> list[str]:
    seen: list[str] = []
    for term in [t for ch in _cast(story, shot) for t in ch.negative] + story.negative + COMMON_NEGATIVE:
        if term not in seen:
            seen.append(term)
    return seen


def image_prompt(story: Story, shot: Shot) -> str:
    """Keyframe / still prompt for the shot's first frame (and character reference images)."""
    lines = [f"{story.style}. Still frame, high detail, cinematic composition."]
    lines += [describe_character(c) for c in _cast(story, shot)]
    if shot.location:
        lines.append(f"Location: {shot.location}.")
    lines.append(f"Scene: {shot.visual}")
    if shot.camera:
        lines.append(f"Camera: {shot.camera}.")
    if shot.lighting:
        lines.append(f"Lighting: {shot.lighting}.")
    lines.append("Avoid: " + ", ".join(negative_terms(story, shot)) + ".")
    return "\n".join(lines)


def video_prompt(story: Story, shot: Shot) -> str:
    """Image-to-video / reference-to-video prompt: action, motion, camera, sound intent."""
    lines = [f"{story.style}. Smooth, readable motion, high detail."]
    names = ", ".join(c.name for c in _cast(story, shot))
    if names:
        lines.append(f"Keep {names} identical to the reference image (same colors, proportions, outfit/accessories). "
                     "Each character appears once, with exactly one face.")
    if shot.location:
        lines.append(f"Location: {shot.location}.")
    lines.append(f"Action: {shot.visual}")
    if shot.motion:
        lines.append(f"Motion: {shot.motion}.")
    if story.motion_style:
        lines.append(f"Motion style: {story.motion_style}.")
    if shot.camera:
        lines.append(f"Camera: {shot.camera}.")
    if shot.lighting:
        lines.append(f"Lighting: {shot.lighting}.")
    lines.append("No on-screen text.")
    lines.append("Avoid: " + ", ".join(negative_terms(story, shot)) + ".")
    return "\n".join(lines)


def sound_notes(shot: Shot) -> list[str]:
    return [f"{e['kind']}: {e['file'].name} @ {e['at']:.2f}s (vol {e['volume']}) - {e['license']}" for e in shot.sfx]

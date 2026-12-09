"""The shipped examples are text-only; they must stay valid, without any media present."""
import json
from pathlib import Path

import pytest

from shorts.story import load_story

ROOT = Path(__file__).resolve().parents[1]


def test_manul_chick_parses():
    s = load_story(ROOT / "examples/manul-chick/story.yaml", check_files=False)
    assert len(s.shots) == 3 and not s.edit_mode


def test_shark_puffer_worked_example():
    story_path = ROOT / "examples/shark-puffer/story.yaml"
    s = load_story(story_path, check_files=False)
    assert {c for c in s.characters} == {"bimo", "oyen", "capit"}
    assert len(s.shots) == 15 and s.edit_mode and s.transition["name"] == "cut"
    assert 2.0 <= sum(g.end - g.start for g in s.segments) / len(s.segments) <= 2.6     # about 2 s per cut
    total = sum(g.end - g.start for g in s.segments)
    assert 55 <= total <= 62
    assert s.loudnorm and s.highpass_hz == 70 and s.clip_target_lufs == -20
    assert set(s.ambience) == {"uw", "beach"} and s.music is not None
    sfx = [e for g in s.segments for e in g.sfx]
    assert len(sfx) >= 40
    assert all(e["license"] and e["source"] for e in sfx + list(s.ambience.values()))
    assert s.music.license and s.music.source
    # every cut starts on a different shot than the previous one OR on a different part of it
    for a, b in zip(s.segments, s.segments[1:]):
        assert (a.shot, a.start) != (b.shot, b.start)
    # no clip piece runs past a 6 s generation
    assert max(g.end for g in s.segments) <= 6.0


def test_shipped_edl_json_matches_story():
    s = load_story(ROOT / "examples/shark-puffer/story.yaml", check_files=False)
    shipped = json.loads((ROOT / "examples/shark-puffer/edl.json").read_text())
    assert len(shipped["cuts"]) == len(s.segments)
    t = 0.0
    for c, g in zip(shipped["cuts"], s.segments):
        assert (c["clip"], c["src_in"], c["src_out"], c.get("env")) == (g.shot, g.start, g.end, g.env)
        assert c["out_start"] == pytest.approx(t, abs=0.02)
        t += g.end - g.start
    assert shipped["total"] == pytest.approx(t, abs=0.02)
    # and it imports back into the same edit list
    from shorts.edl import edl_to_edit
    back = edl_to_edit(shipped)
    assert [(e["shot"], e["in"], e["out"]) for e in back] == [(g.shot, g.start, g.end) for g in s.segments]


def test_example_prompts_carry_the_one_face_rule():
    from shorts.prompts import video_prompt
    s = load_story(ROOT / "examples/shark-puffer/story.yaml", check_files=False)
    p = video_prompt(s, s.shots[0])
    assert "exactly one face" in p and "locked static camera" in p

import copy

import pytest

from shorts.config import build_layout, DEFAULT_PLATFORMS, validate_layout
from shorts.errors import ConfigError
from shorts.story import parse_story, load_story
from conftest import write_story


def parse(d, story, check_files=True):
    return parse_story(story, d / "story.yaml", check_files=check_files)


def problems(d, story, check_files=True):
    with pytest.raises(ConfigError) as ei:
        parse(d, story, check_files)
    return " | ".join(ei.value.problems)


def test_valid_story_parses(project):
    d, story = project
    s = parse(d, story)
    assert [x.id for x in s.shots] == ["s01", "s02", "s03"]
    assert s.layout["strip"]["width"] == 180
    assert s.output["max_seconds"] == 140            # X default
    assert s.shots[0].sfx[0]["license"] == "CC0"


def test_x_letterbox_matches_reference_geometry():
    lay = build_layout(DEFAULT_PLATFORMS["x"], "letterbox", None, 1)
    assert (lay["canvas"]["width"], lay["canvas"]["height"]) == (1080, 1920)
    assert (lay["strip"]["width"], lay["strip"]["height"], lay["strip"]["y"]) == (1080, 608, 656)
    assert lay["text"]["y"] == 540 and lay["text"]["size"] == 46
    assert validate_layout(lay) == []


def test_two_lines_stack_upwards():
    lay = build_layout(DEFAULT_PLATFORMS["x"], "letterbox", None, 2)
    assert lay["text"]["y"] == 540 - lay["text"]["line_height"]


def test_fullframe_covers_canvas():
    lay = build_layout(DEFAULT_PLATFORMS["tiktok"], "fullframe", None, 1)
    assert lay["strip"]["fit"] == "cover" and lay["strip"]["height"] == 1920 and lay["text"]["box"] is True


def test_platform_limits():
    assert DEFAULT_PLATFORMS["x"]["max_seconds"] == 140


def test_layout_overrides_validate():
    lay = build_layout(DEFAULT_PLATFORMS["x"], "letterbox", {"strip": {"y": 1800}}, 1)
    assert any("past the canvas" in p for p in validate_layout(lay))
    lay = build_layout(DEFAULT_PLATFORMS["x"], "letterbox", {"canvas": {"width": 1081}}, 1)
    assert any("even" in p for p in validate_layout(lay))


@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s.pop("style"), "'style' is required"),
    (lambda s: s["format"].update(platform="nope"), "unknown"),
    (lambda s: s["format"].update(mode="diagonal"), "format.mode"),
    (lambda s: s.update(top_text=["a", "b", "c"]), "at most 2 lines"),
    (lambda s: (s.pop("top_text"), s.update(top_text_preset="zzz")), "not found"),
    (lambda s: s["transition"].update(name="spin"), "unsupported"),
    (lambda s: s["transition"].update(duration=9), "transition.duration"),
    (lambda s: s.update(characters=["ghost"]), "not found"),
    (lambda s: s["shots"][0].update(characters=["ghost"]), "unknown character"),
    (lambda s: s["shots"][1].update(id="s01"), "duplicate shot id"),
    (lambda s: s["shots"][0].update(continuity="last_frame_of_prev"), "first shot"),
    (lambda s: s["shots"][0].update(continuity="wat"), "continuity must be"),
    (lambda s: s["shots"][0].pop("visual"), "'visual' description is required"),
    (lambda s: s["shots"][0].update(clip="clips/missing.mp4"), "clip file not found"),
    (lambda s: s["shots"][0]["sfx"][0].pop("license"), "'license' is required"),
    (lambda s: s["shots"][0]["sfx"][0].pop("source"), "'source' is required"),
    (lambda s: s["shots"][0]["sfx"][0].update(at=-1), "must be >= 0"),
    (lambda s: s.update(audio={"music": {"file": "audio/bed.wav"}}), "audio.music: 'license' is required"),
    (lambda s: s.update(audio={"music": {"file": "audio/none.wav", "license": "CC0", "source": "x"}}), "audio file not found"),
    (lambda s: s.update(audio={"loudnorm": "yes"}), "loudnorm"),
])
def test_invalid_configs_report_clear_errors(project, mutate, needle):
    d, story = project
    story = copy.deepcopy(story)
    mutate(story)
    assert needle in problems(d, story)


def test_all_problems_reported_at_once(project):
    d, story = project
    story = copy.deepcopy(story)
    story.pop("style")
    story["transition"]["name"] = "spin"
    story["shots"][0]["clip"] = "clips/missing.mp4"
    with pytest.raises(ConfigError) as ei:
        parse(d, story)
    assert len(ei.value.problems) >= 3


def test_templates_are_structurally_valid(tmp_path):
    from shorts.cli import main
    assert main(["init", "demo", "--dir", str(tmp_path)]) == 0
    s = load_story(tmp_path / "demo" / "story.yaml", check_files=False)
    assert s.shots and s.characters["hero"].species


def test_music_defaults_and_ducking(project):
    d, story = project
    story = copy.deepcopy(story)
    story["audio"] = {"music": {"file": "audio/bed.wav", "license": "CC0", "source": "own"}}
    s = parse(d, story)
    assert s.music.volume == 0.5 and s.music.fade_in == 1.0 and s.music.ducking["enabled"]


def test_example_story_parses_without_clips():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    s = load_story(root / "examples" / "manul-chick" / "story.yaml", check_files=False)
    assert s.top_text == ["temen kecil, hangatnya gede"] and len(s.shots) == 3

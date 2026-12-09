import json

from shorts.cli import main
from shorts.prompts import describe_character, image_prompt, video_prompt
from shorts.story import parse_story
from conftest import write_story


def _story(project):
    d, story = project
    story["motion_style"] = "snappy slapstick"
    story["negative"] = ["blur"]
    story["shots"][0].update(location="a moon base", camera="dutch angle", lighting="neon", motion="bonk")
    return parse_story(story, d / "story.yaml", check_files=False)


def test_prompt_contains_style_character_anchors(project):
    s = _story(project)
    ip, vp = image_prompt(s, s.shots[0]), video_prompt(s, s.shots[0])
    for text in (ip, vp):
        assert "flat test style" in text and "a moon base" in text and "dutch angle" in text
        assert "extra arms" in text and "blur" in text
    assert "round head" in ip and "blue and white" in ip
    assert "snappy slapstick" in vp
    assert "shy" not in ip                       # personality is not a visual field
    assert "Pixar" not in ip + vp                # nothing style-specific is hard-coded


def test_character_description_is_stable(project):
    s = _story(project)
    assert describe_character(s.characters["hero"]) == describe_character(s.characters["hero"])


def test_plan_json_has_continuity_helper(project, capsys):
    d, story = project
    p = write_story(d, story)
    assert main(["plan", str(p), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    s2 = data["shots"][1]
    assert s2["continuity"] == "last_frame_of_prev"
    assert "lastframe clips/a.mp4" in s2["start_frame_command"]
    assert data["platform"] == "x" and data["max_seconds"] == 140


def test_plan_markdown_without_clips(project, capsys):
    d, story = project
    story["shots"][0]["clip"] = "clips/not_generated_yet.mp4"
    p = write_story(d, story)
    assert main(["plan", str(p)]) == 0              # plan must work before clips exist
    assert "Image prompt" in capsys.readouterr().out

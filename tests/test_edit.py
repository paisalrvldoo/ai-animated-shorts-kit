import copy
import json
import shutil
import subprocess

import pytest
import yaml

from shorts.cli import main
from shorts.compose import prepare_render, render, timeline
from shorts.edl import edl_to_edit, export_edl
from shorts.errors import ConfigError
from shorts.media import probe
from shorts.qc import check, clip_sheet, find_silences
from shorts.story import parse_story
from conftest import write_story

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg missing")
FONT_OK = __import__("pathlib").Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf").is_file()


def edit_story(project):
    d, story = project
    story = copy.deepcopy(story)
    story["shots"] = [
        {"id": "n01", "clip": "clips/a.mp4", "visual": "wide gag"},
        {"id": "n02", "clip": "clips/b_noaudio.mp4", "visual": "reaction", "continuity": "last_frame_of_prev"},
        {"id": "n03", "clip": "clips/c.mp4", "visual": "payoff"},
    ]
    story["top_text"] = []
    story.pop("transition", None)
    story["audio"] = {
        "ambience": {"uw": {"file": "audio/bed.wav", "volume_db": -20, "license": "CC0", "source": "own"}},
        "clip_target_lufs": -20, "highpass_hz": 70, "loudnorm": True,
    }
    story["edit"] = [
        {"shot": "n01", "in": 0.2, "out": 1.4, "env": "uw", "sfx": [
            {"file": "audio/boing.wav", "at": 0.5, "volume_db": -6, "license": "CC0", "source": "own"}]},
        {"shot": "n02", "in": 1.0, "out": 2.0, "env": "uw"},
        {"shot": "n01", "in": 1.6, "out": 2.8},
        {"shot": "n03", "in": 0.0, "out": 1.5, "gain_db": 3},
    ]
    return d, story


def test_hard_cut_defaults_and_timeline(project):
    d, story = edit_story(project)
    s = parse_story(story, d / "story.yaml")
    assert s.transition["name"] == "cut" and s.edit_mode and len(s.segments) == 4
    assert s.ambience["uw"]["volume"] == pytest.approx(0.1, abs=1e-3)       # -20 dB
    starts, total = timeline([1.2, 1.0, 1.2, 1.5], 0.0)
    assert starts == pytest.approx([0.0, 1.2, 2.2, 3.4]) and total == pytest.approx(4.9)


@pytest.mark.skipif(not FONT_OK, reason="font missing")
def test_hard_cut_render_with_ambience_gain_highpass_and_two_pass_loudnorm(project):
    d, story = edit_story(project)
    s = parse_story(story, d / "story.yaml")
    res = render(s, d / "out" / "cut.mp4")
    g = res["plan"].filter_graph
    assert "concat=n=4:v=1:a=0" in g and "concat=n=4:v=0:a=1" in g and "xfade" not in g and "acrossfade" not in g
    assert "highpass=f=70" in g and "measured_I=" in g and "linear=true" in g       # second pass uses the measurement
    assert g.count("anullsrc") == 1                                                  # n02 has no audio
    assert "afade=t=in:d=0.01" in g                                                  # de-click fades on cuts
    assert res["loudnorm"] is not None
    info = probe(res["master"])
    assert info.duration == pytest.approx(4.9, abs=0.25)
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "csv=p=0", str(res["master"])],
                         capture_output=True, text=True, check=True).stdout.split()
    durs = {line.split(",")[0]: float(line.split(",")[1]) for line in out}
    assert abs(durs["video"] - durs["audio"]) < 0.06                              # whole-frame cuts: A/V stay in sync
    rep = check(res["master"], loudness=True)
    assert rep.loudness_lufs == pytest.approx(-16, abs=2.0)
    # ambience: segments 0 and 1 share an env -> a single looped item covering both
    amb = [i for i in res["plan"].audio_items if i.kind == "ambience"]
    assert len(amb) == 1 and amb[0].loop_length == pytest.approx(2.2, abs=0.05) and amb[0].at == 0


def test_edit_validation(project):
    d, story = edit_story(project)
    for mutate, needle in [
        (lambda s: s["edit"][0].update(shot="ghost"), "id of a declared shot"),
        (lambda s: s["edit"][0].update(out=0.3), "at least 0.2 s"),
        (lambda s: s["edit"][1].update(env="nope"), "not defined in audio.ambience"),
        (lambda s: s["shots"][0].update(sfx=[{"file": "audio/boing.wav", "license": "CC0", "source": "x"}]), "put sfx on the edit cuts"),
        (lambda s: s["edit"][0]["sfx"][0].pop("license"), "'license' is required"),
        (lambda s: s.update(edit=[]), "non-empty list"),
    ]:
        st = copy.deepcopy(story)
        mutate(st)
        with pytest.raises(ConfigError) as ei:
            parse_story(st, d / "story.yaml")
        assert needle in " | ".join(ei.value.problems), needle


def test_segment_past_clip_end_is_rejected(project):
    d, story = edit_story(project)
    story["edit"][0]["out"] = 99
    s = parse_story(story, d / "story.yaml")
    with pytest.raises(ConfigError):
        prepare_render(s, d / "x.mp4")


def test_edl_export_import_roundtrip(project, tmp_path):
    d, story = edit_story(project)
    s = parse_story(story, d / "story.yaml")
    edl = export_edl(s)
    assert [c["out_start"] for c in edl["cuts"]] == pytest.approx([0.0, 1.2, 2.2, 3.4], abs=0.05) and edl["total"] == pytest.approx(4.9, abs=0.05)
    assert edl["cuts"][0]["env"] == "uw" and edl["cuts"][0]["clip"] == "n01"
    back = edl_to_edit(edl)
    assert back[3] == {"shot": "n03", "in": 0.0, "out": 1.5, "gain_db": 3.0}
    with pytest.raises(ConfigError):
        edl_to_edit({"cuts": [{"clip": "x"}]})


def test_cli_edl_commands(project, capsys, tmp_path):
    d, story = edit_story(project)
    p = write_story(d, story)
    out = tmp_path / "edl.json"
    assert main(["edl", str(p), "-o", str(out)]) == 0
    assert json.loads(out.read_text())["total"] == pytest.approx(4.9, abs=0.05)
    assert main(["edl-import", str(out), "-o", str(tmp_path / "edit.yaml")]) == 0
    assert yaml.safe_load((tmp_path / "edit.yaml").read_text())["edit"][0]["shot"] == "n01"


def test_clip_sheet_labels_and_jump_detection(tmp_path, media):
    # two different test patterns joined by a hard cut at 1.0 s
    clip = tmp_path / "jump.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=24:duration=1",
                    "-f", "lavfi", "-i", "smptebars=size=320x180:rate=24:duration=1",
                    "-filter_complex", "[0][1]concat=n=2:v=1:a=0", "-pix_fmt", "yuv420p", str(clip)], check=True)
    out, jumps = clip_sheet(clip, tmp_path / "s.jpg", every=0.5, cols=4, label=FONT_OK)
    assert out.stat().st_size > 1000
    assert any(0.9 < j < 1.1 for j in jumps)
    _, none = clip_sheet(media / "a.mp4", tmp_path / "s2.jpg")
    assert none == []
    assert main(["sheet", str(media / "a.mp4"), "-o", str(tmp_path / "s3.jpg")]) == 0


def test_silence_detection(tmp_path):
    f = tmp_path / "gap.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=1.5", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                    "-filter_complex", "[0][1][2]concat=n=3:v=0:a=1", str(f)], check=True)
    gaps = find_silences(f)
    assert len(gaps) == 1 and gaps[0][0] == pytest.approx(1.0, abs=0.1) and gaps[0][1] - gaps[0][0] > 1.3


def test_loudnorm_targets_are_configurable(project):
    d, story = edit_story(project)
    s = parse_story(story, d / "story.yaml")
    assert s.loudnorm_target_lufs == -16 and s.loudnorm_true_peak_db == -1.5       # defaults unchanged
    story["audio"]["loudnorm_target_lufs"] = -14
    story["audio"]["loudnorm_true_peak_db"] = -1
    s = parse_story(story, d / "story.yaml")
    assert s.loudnorm_target_lufs == -14 and s.loudnorm_true_peak_db == -1
    plan = prepare_render(s, d / "out" / "x.mp4")
    assert "loudnorm=I=-14:TP=-1:" in plan.filter_graph


@pytest.mark.parametrize("bad", [{"loudnorm_target_lufs": 3}, {"loudnorm_target_lufs": -50},
                                 {"loudnorm_true_peak_db": 1}, {"loudnorm_true_peak_db": "loud"}])
def test_loudnorm_target_validation(project, bad):
    d, story = edit_story(project)
    story["audio"].update(bad)
    with pytest.raises(ConfigError):
        parse_story(story, d / "story.yaml")

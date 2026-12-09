import copy
import shutil

import pytest

from shorts.compose import build_filter_graph, prepare_render, render, timeline
from shorts.cli import main
from shorts.media import probe
from shorts.qc import check
from shorts.story import parse_story
from conftest import write_story

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg missing")

FONT_OK = any(__import__("pathlib").Path(p).is_file() for p in (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",))


def load(d, story):
    return parse_story(story, d / "story.yaml")


def test_timeline_math():
    starts, total = timeline([3.0, 3.0, 3.0], 0.5)
    assert starts == [0.0, 2.5, 5.0] and total == 8.0


@pytest.mark.skipif(not FONT_OK, reason="DejaVuSans-Bold not installed")
def test_filtergraph_structure(project):
    d, story = project
    story["audio"] = {"music": {"file": "audio/bed.wav", "license": "CC0", "source": "own"}}
    s = load(d, story)
    plan = prepare_render(s, d / "out.mp4")
    g = plan.filter_graph
    assert g.count("xfade=transition=fade:duration=0.5") == 2
    assert "offset=2.5" in g and "offset=5" in g                       # cumulative xfade offsets
    assert g.count("acrossfade=d=0.5") == 2
    assert "anullsrc" in g                                             # clip b has no audio -> silence
    assert "adelay=1000|1000" in g                                     # sfx at 1.0 s in shot 1
    assert "sidechaincompress" in g                                    # music ducks under sfx
    assert "pad=180:320:0:" in g                                       # letterbox canvas
    assert g.count("drawtext=") == 2                                   # two text lines
    assert "fps=24" in g
    assert plan.total_seconds == pytest.approx(8.0, abs=0.2) and not plan.capped
    assert "-stream_loop" in plan.cmd


@pytest.mark.skipif(not FONT_OK, reason="DejaVuSans-Bold not installed")
def test_render_end_to_end_with_all_audio_layers(project):
    d, story = project
    story["audio"] = {
        "music": {"file": "audio/bed.wav", "license": "CC0", "source": "own", "fade_in": 0.5, "fade_out": 0.5},
        "tracks": [{"file": "audio/boing.wav", "at": 5.0, "license": "CC0", "source": "own", "kind": "ambience"}],
    }
    story["output"]["compact_variant"] = True
    story["output"]["compact_width"] = 90
    s = load(d, story)
    res = render(s, d / "out" / "t.mp4")
    info = probe(res["master"])
    assert (info.width, info.height) == (180, 320)
    assert info.duration == pytest.approx(8.0, abs=0.25)
    assert info.has_audio and info.video_codec == "h264" and info.video_profile == "Main" and info.pix_fmt == "yuv420p"
    compact = probe(res["compact"])
    assert compact.width == 90 and compact.video_profile == "Main"
    credits = res["credits"].read_text()
    assert "boing.wav" in credits and "bed.wav" in credits and "CC0" in credits
    rep = check(res["master"], max_seconds=140, sheet=d / "out" / "sheet.jpg", loudness=True)
    assert rep.ok, rep.errors
    assert (d / "out" / "sheet.jpg").stat().st_size > 1000
    assert not (d / "out" / ".work").exists()            # temp files cleaned


@pytest.mark.skipif(not FONT_OK, reason="DejaVuSans-Bold not installed")
def test_fullframe_mode_and_cap(project):
    d, story = project
    story["format"]["mode"] = "fullframe"
    story["output"]["max_seconds"] = 5
    s = load(d, story)
    plan = prepare_render(s, d / "o.mp4")
    assert plan.capped and plan.out_seconds == 5
    assert "crop=180:320" in plan.filter_graph and "box=1" in plan.filter_graph and "pad=" not in plan.filter_graph.split("drawtext")[0].split("[x2]")[-1]
    res = render(s, d / "o.mp4")
    assert probe(res["master"]).duration == pytest.approx(5.0, abs=0.2)


def test_no_text_no_audio_files_single_clip(project):
    d, story = project
    story["top_text"] = []
    story["shots"] = [story["shots"][2]]
    s = load(d, story)
    res = render(s, d / "single.mp4")
    assert probe(res["master"]).duration == pytest.approx(3.0, abs=0.2)


def test_short_clip_vs_transition_is_rejected(project):
    d, story = project
    story["transition"]["duration"] = 2.0
    story["shots"][1]["seconds"] = 3.0
    s = load(d, story)
    from shorts.errors import ConfigError
    with pytest.raises(ConfigError):
        prepare_render(s, d / "x.mp4")


def test_sfx_after_end_is_skipped(project):
    d, story = project
    story["shots"][0]["sfx"][0]["at"] = 50
    s = load(d, story)
    plan = prepare_render(s, d / "x.mp4")
    assert not plan.audio_items and any("after the video ends" in w for w in plan.warnings)


def test_lastframe_helper(project, tmp_path):
    d, _ = project
    out = tmp_path / "last.png"
    assert main(["lastframe", str(d / "clips" / "a.mp4"), "-o", str(out)]) == 0
    assert out.stat().st_size > 500


def test_cli_render_dry_run_and_qc(project, capsys):
    d, story = project
    p = write_story(d, story)
    assert main(["render", str(p), "-o", str(d / "cli.mp4")]) == 0
    assert (d / "cli.mp4").is_file() and not (d / "cli_720w.mp4").exists()
    assert main(["qc", str(d / "cli.mp4"), "--no-sheet"]) == 0
    assert "QC PASS" in capsys.readouterr().out
    assert main(["licenses", str(p)]) == 0
    assert "boing.wav" in capsys.readouterr().out


def test_qc_fails_when_too_long(project):
    d, story = project
    s = load(d, story)
    res = render(s, d / "long.mp4")
    rep = check(res["master"], max_seconds=4, loudness=False)
    assert not rep.ok and any("exceeds" in e for e in rep.errors)


@pytest.mark.skipif(not FONT_OK, reason="DejaVuSans-Bold not installed")
def test_loudnorm_and_ducking_disabled_render(project):
    d, story = project
    story["audio"] = {"loudnorm": True,
                      "music": {"file": "audio/bed.wav", "license": "CC0", "source": "own", "ducking": {"enabled": False}}}
    s = load(d, story)
    res = render(s, d / "ln.mp4")
    assert "loudnorm" in res["plan"].filter_graph and "sidechaincompress" not in res["plan"].filter_graph
    assert probe(res["master"]).has_audio

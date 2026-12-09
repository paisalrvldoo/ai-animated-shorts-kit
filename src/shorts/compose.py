"""Assemble clips into the final video with ffmpeg: stitch, layout, text, layered audio.

Pipeline (one ffmpeg run, one filter script):
  clips -> trim -> fps -> scale (contain/cover) -> xfade chain -> pad onto canvas (letterbox) -> drawtext
  clip audio (or silence) -> acrossfade chain -> + SFX/voice/ambience (adelay) -> music bed
  (fades, sidechain ducking under SFX) -> amix -> limiter.
The ffmpeg recipe (xfade offsets, acrossfade, pad, drawtext) is original; the
idea of fading music and chaining clips echoes agent-video-toolkit (MIT).
"""
from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .config import resolve_font
from .errors import ConfigError, MediaError
from .media import MediaInfo, audio_duration, probe, require_tool, run
from .story import AudioItem, Story

SAMPLE_RATE = 48000
AFORMAT = f"aresample={SAMPLE_RATE},aformat=sample_fmts=fltp:channel_layouts=stereo"


@dataclass
class RenderPlan:
    cmd: list[str]
    filter_graph: str
    total_seconds: float          # length of the stitched timeline
    out_seconds: float            # after the max_seconds cap
    capped: bool
    durations: list[float]
    starts: list[float]
    audio_items: list[AudioItem]
    warnings: list[str] = field(default_factory=list)
    workdir: Optional[Path] = None


def _f(x: float) -> str:
    return f"{x:.4f}".rstrip("0").rstrip(".") or "0"


def _esc_path(p: str) -> str:
    """Escape a path for use inside a filter option value."""
    return str(p).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")


def clip_durations(story: Story, infos: list[MediaInfo]) -> list[float]:
    T = story.transition["duration"]
    n = len(story.shots)
    durs: list[float] = []
    problems: list[str] = []
    for idx, (shot, info) in enumerate(zip(story.shots, infos)):
        d = info.duration
        if shot.seconds is not None:
            if shot.seconds > d + 0.05:
                problems.append(f"shot {shot.id}: seconds={shot.seconds} is longer than the clip ({d:.2f}s)")
            d = min(d, shot.seconds)
        need = 2 * T + 0.1 if 0 < idx < n - 1 else T + 0.1
        if d < need:
            problems.append(f"shot {shot.id}: {d:.2f}s is too short for a {T}s transition (needs >= {need:.2f}s)")
        durs.append(d)
    if problems:
        raise ConfigError(problems, "render")
    return durs


def timeline(durations: list[float], T: float) -> tuple[list[float], float]:
    """Start time of every clip on the final timeline, and the total length."""
    starts, acc = [], 0.0
    for k, d in enumerate(durations):
        starts.append(0.0 if k == 0 else acc - T)
        acc = d if k == 0 else acc + d - T
    return starts, acc


def resolve_audio(story: Story, starts: list[float], out_seconds: float) -> tuple[list[AudioItem], list[str]]:
    """Turn shot-relative and global audio entries into absolute-time items."""
    items: list[AudioItem] = []
    warns: list[str] = []
    for shot, start in zip(story.shots, starts):
        for e in shot.sfx:
            items.append(AudioItem(file=e["file"], at=start + e["at"], volume=e["volume"], license=e["license"],
                                   source=e["source"], kind=e["kind"], fade_in=e["fade_in"], fade_out=e["fade_out"],
                                   shot=shot.id, rel_at=e["at"]))
    for e in story.tracks:
        items.append(AudioItem(file=e["file"], at=e["at"], volume=e["volume"], license=e["license"],
                               source=e["source"], kind=e["kind"], fade_in=e["fade_in"], fade_out=e["fade_out"],
                               rel_at=e["at"]))
    kept = []
    for it in items:
        if it.at >= out_seconds - 0.05:
            warns.append(f"audio {it.file.name} starts at {it.at:.2f}s, after the video ends ({out_seconds:.2f}s): skipped")
        else:
            kept.append(it)
    return kept, warns


def build_filter_graph(story: Story, infos: list[MediaInfo], durations: list[float], starts: list[float],
                       total: float, out_seconds: float, audio_items: list[AudioItem],
                       audio_lengths: dict[Path, float], textfiles: list[Path], font: Optional[str]) -> tuple[str, list[str]]:
    """Return (filter_complex script, extra input args). Input order: clips, audio items, music."""
    lay = story.layout
    cw, ch = lay["canvas"]["width"], lay["canvas"]["height"]
    strip = lay["strip"]
    sw, sh, sy, fit = strip["width"], strip["height"], strip["y"], strip["fit"]
    fps = story.output["fps"]
    T = story.transition["duration"]
    n = len(story.shots)
    chains: list[str] = []
    ap = chains.append

    # ---------------- video
    for i, (info, d) in enumerate(zip(infos, durations)):
        if fit == "cover":
            fitf = f"scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={sw}:{sh}"
        else:
            fitf = f"scale={sw}:{sh}:force_original_aspect_ratio=decrease,pad={sw}:{sh}:(ow-iw)/2:(oh-ih)/2:black"
        ap(f"[{i}:{info.video_index}]trim=duration={_f(d)},setpts=PTS-STARTPTS,fps={fps},{fitf},"
           f"setsar=1,format=yuv420p,settb=AVTB[v{i}]")
    cur, acc = "v0", durations[0]
    for k in range(1, n):
        off = acc - T
        ap(f"[{cur}][v{k}]xfade=transition={story.transition['name']}:duration={_f(T)}:offset={_f(off)}[x{k}]")
        cur, acc = f"x{k}", acc + durations[k] - T
    tail = []
    if (sw, sh) != (cw, ch):
        tail.append(f"pad={cw}:{ch}:{(cw - sw) // 2}:{sy}:black")
    t = lay["text"]
    for idx, tf in enumerate(textfiles):
        y = int(t["y"] + idx * t["line_height"])
        box = f":box=1:boxcolor={t['box_color']}:boxborderw={t['box_padding']}" if t.get("box") else ""
        border = f":borderw={t['border_width']}:bordercolor={t['border_color']}" if t["border_width"] else ""
        tail.append(f"drawtext=fontfile='{_esc_path(font)}':textfile='{_esc_path(str(tf))}':expansion=none:"
                    f"fontsize={t['size']}:fontcolor={t['color']}:x=(w-text_w)/2:y={y}{border}{box}")
    ef = story.output["end_fade"]
    if ef > 0:
        tail.append(f"fade=t=out:st={_f(max(0.0, out_seconds - ef))}:d={_f(ef)}")
    tail.append("format=yuv420p")
    ap(f"[{cur}]{','.join(tail)}[vout]")

    # ---------------- clip audio
    for i, (info, d) in enumerate(zip(infos, durations)):
        if info.has_audio:
            ap(f"[{i}:a:0]{AFORMAT},apad,atrim=duration={_f(d)},asetpts=PTS-STARTPTS[a{i}]")
        else:
            ap(f"anullsrc=r={SAMPLE_RATE}:cl=stereo,atrim=duration={_f(d)},asetpts=PTS-STARTPTS[a{i}]")
    acur = "a0"
    for k in range(1, n):
        ap(f"[{acur}][a{k}]acrossfade=d={_f(T)}:c1=tri:c2=tri[ax{k}]")
        acur = f"ax{k}"
    ap(f"[{acur}]volume={_f(story.clip_audio_volume)}[clipbus]")

    # ---------------- layered SFX / voice / ambience
    n_items = len(audio_items)
    extra_inputs: list[str] = []
    next_in = n
    labels = []
    for j, it in enumerate(audio_items):
        idx = next_in
        next_in += 1
        extra_inputs += ["-i", str(it.file)]
        length = audio_lengths.get(it.file, 0.0)
        f = [AFORMAT, f"volume={_f(it.volume)}"]
        if it.fade_in > 0:
            f.append(f"afade=t=in:d={_f(it.fade_in)}")
        if it.fade_out > 0 and length > 0:
            f.append(f"afade=t=out:st={_f(max(0.0, length - it.fade_out))}:d={_f(it.fade_out)}")
        ms = int(round(it.at * 1000))
        f.append(f"adelay={ms}|{ms}")
        ap(f"[{idx}:a:0]{','.join(f)}[sx{j}]")
        labels.append(f"[sx{j}]")
    mix_inputs = ["[clipbus]"]
    sidechain = None
    if n_items:
        if n_items == 1:
            ap(f"{labels[0]}anull[sfxraw]")
        else:
            ap(f"{''.join(labels)}amix=inputs={n_items}:normalize=0:duration=longest:dropout_transition=0[sfxraw]")
        ap("[sfxraw]asplit=2[sfxmix][sfxsc]")
        mix_inputs.append("[sfxmix]")
        sidechain = "[sfxsc]"

    # ---------------- music bed (fades + ducking)
    music_in = None
    mu = story.music
    if mu:
        music_in = next_in
        extra_inputs = extra_inputs + ["-stream_loop", "-1", "-i", str(mu.file)]
        mf = [AFORMAT, f"atrim=duration={_f(out_seconds)}", "asetpts=PTS-STARTPTS", f"volume={_f(mu.volume)}"]
        if mu.fade_in > 0:
            mf.append(f"afade=t=in:d={_f(mu.fade_in)}")
        if mu.fade_out > 0:
            mf.append(f"afade=t=out:st={_f(max(0.0, out_seconds - mu.fade_out))}:d={_f(mu.fade_out)}")
        duck = mu.ducking
        want_duck = duck["enabled"] and (n_items > 0 or duck["under"] == "all")
        if want_duck and duck["under"] == "all":
            # detector = SFX + clip audio together
            ap("[clipbus]asplit=2[clipmix][clipsc]")
            mix_inputs[0] = "[clipmix]"
            if sidechain:
                ap(f"{sidechain}[clipsc]amix=inputs=2:normalize=0:duration=longest[scdet]")
                sidechain = "[scdet]"
            else:
                sidechain = "[clipsc]"
        if want_duck and sidechain:
            ap(f"[{music_in}:a:0]{','.join(mf)}[musicraw]")
            ap(f"[musicraw]{sidechain}sidechaincompress=threshold={_f(duck['threshold'])}:ratio={_f(duck['ratio'])}:"
               f"attack={_f(duck['attack'])}:release={_f(duck['release'])}:makeup=1[musicbed]")
        else:
            ap(f"[{music_in}:a:0]{','.join(mf)}[musicbed]")
            if sidechain:
                ap(f"{sidechain}anullsink")
        mix_inputs.append("[musicbed]")
    elif sidechain:
        ap(f"{sidechain}anullsink")

    # ---------------- final mix
    final = "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000," if story.loudnorm else ""
    final += "alimiter=limit=0.95"
    if ef > 0:
        final += f",afade=t=out:st={_f(max(0.0, out_seconds - ef))}:d={_f(ef)}"
    if len(mix_inputs) == 1:
        ap(f"{mix_inputs[0]}{final}[aout]")
    else:
        ap(f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:normalize=0:duration=first,{final}[aout]")
    return ";\n".join(chains), extra_inputs


def master_encode_args(story: Story) -> list[str]:
    fps = story.output["fps"]
    return ["-map", "[vout]", "-map", "[aout]", "-r", str(fps),
            "-c:v", "libx264", "-profile:v", "main", "-pix_fmt", "yuv420p", "-preset", "medium",
            "-crf", str(story.output["crf"]), "-maxrate", "8M", "-bufsize", "16M", "-g", str(fps * 2),
            "-c:a", "aac", "-b:a", "128k", "-ar", str(SAMPLE_RATE), "-ac", "2", "-movflags", "+faststart"]


def prepare_render(story: Story, out_path: Path, *, workdir: Optional[Path] = None) -> RenderPlan:
    require_tool("ffmpeg")
    out_path = Path(out_path)
    infos = [probe(s.clip) for s in story.shots]
    durations = clip_durations(story, infos)
    T = story.transition["duration"]
    starts, total = timeline(durations, T)
    cap = float(story.output["max_seconds"])
    capped = total > cap + 1e-6
    out_seconds = min(total, cap)
    warnings: list[str] = []
    if capped:
        warnings.append(f"timeline is {total:.2f}s; capped to max_seconds={cap:g}s (last shots may be cut off)")
    items, w2 = resolve_audio(story, starts, out_seconds)
    warnings += w2
    lengths = {it.file: audio_duration(it.file) for it in items}

    workdir = Path(workdir) if workdir else out_path.parent / ".work"
    workdir.mkdir(parents=True, exist_ok=True)
    t = story.layout["text"]
    textfiles: list[Path] = []
    font = None
    if story.top_text:
        font = resolve_font(t["font"])
        for i, line in enumerate(story.top_text):
            tf = workdir / f"text{i}.txt"
            tf.write_text(line, encoding="utf-8")
            textfiles.append(tf)
            if len(line) > t["max_chars_per_line"]:
                warnings.append(f"top_text line {i + 1} has {len(line)} chars (> {t['max_chars_per_line']}); it may be clipped")
    graph, extra = build_filter_graph(story, infos, durations, starts, total, out_seconds, items, lengths, textfiles, font)
    script = workdir / "filter.txt"
    script.write_text(graph, encoding="utf-8")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for s in story.shots:
        cmd += ["-i", str(s.clip)]
    cmd += extra
    cmd += ["-filter_complex_script", str(script)] + master_encode_args(story)
    if capped:
        cmd += ["-t", _f(out_seconds)]
    cmd.append(str(out_path))
    return RenderPlan(cmd=cmd, filter_graph=graph, total_seconds=total, out_seconds=out_seconds, capped=capped,
                      durations=durations, starts=starts, audio_items=items, warnings=warnings, workdir=workdir)


def compact_variant_cmd(story: Story, master: Path, out: Path) -> list[str]:
    o = story.output
    return ["ffmpeg", "-v", "error", "-y", "-i", str(master), "-vf", f"scale={o['compact_width']}:-2,format=yuv420p",
            "-c:v", "libx264", "-profile:v", "main", "-preset", "medium", "-b:v", str(o["compact_bitrate"]),
            "-maxrate", "2800k", "-bufsize", "5000k", "-g", str(o["fps"] * 2), "-c:a", "aac", "-b:a", "128k",
            "-ar", str(SAMPLE_RATE), "-ac", "2", "-movflags", "+faststart", str(out)]


def write_credits(story: Story, items: list[AudioItem], path: Path) -> None:
    lines = [f"# Audio credits: {story.title}", "", "| file | kind | license | source |", "|---|---|---|---|"]
    rows = [(i.file, i.kind, i.license, i.source) for i in items]
    if story.music:
        rows.insert(0, (story.music.file, "music", story.music.license, story.music.source))
    seen = set()
    for f, k, lic, src in rows:
        if (f, k) in seen:
            continue
        seen.add((f, k))
        lines.append(f"| {Path(f).name} | {k} | {lic} | {src} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def render(story: Story, out_path, *, keep_work: bool = False, dry_run: bool = False) -> dict:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plan = prepare_render(story, out_path)
    result = {"plan": plan, "master": out_path, "compact": None, "credits": None}
    if dry_run:
        return result
    try:
        run(plan.cmd)
        if story.output["compact_variant"]:
            compact = out_path.with_name(out_path.stem + f"_{story.output['compact_width']}w.mp4")
            run(compact_variant_cmd(story, out_path, compact))
            result["compact"] = compact
        if plan.audio_items or story.music:
            credits = out_path.with_name(out_path.stem + ".credits.md")
            write_credits(story, plan.audio_items, credits)
            result["credits"] = credits
    finally:
        if not keep_work and plan.workdir:
            shutil.rmtree(plan.workdir, ignore_errors=True)
    return result

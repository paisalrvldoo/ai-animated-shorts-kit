"""make_video: plan prompts, render clips into a vertical short, QC the result."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import __version__
from .compose import render
from .config import DEFAULT_PLATFORMS, load_platforms, load_presets
from .errors import ConfigError, MediaError
from .media import extract_last_frame
from .edl import edit_yaml, edl_to_edit, export_edl, load_edl
from .qc import check, clip_sheet
from . import sfx as sfxmod
from .story import audio_license_warnings, load_story
from .storyboard import render_plan, render_plan_json

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load(args, *, check_files=True):
    return load_story(args.story, check_files=check_files and not getattr(args, "no_check_files", False))


def cmd_init(args) -> int:
    tpl = REPO_ROOT / "templates"
    if not (tpl / "story.template.yaml").is_file():
        print(f"templates not found at {tpl}", file=sys.stderr)
        return 2
    dest = Path(args.dir) / args.name
    if dest.exists() and any(dest.iterdir()):
        print(f"{dest} already exists and is not empty", file=sys.stderr)
        return 2
    for sub in ("characters", "clips", "audio", "keyframes"):
        (dest / sub).mkdir(parents=True, exist_ok=True)
    shutil.copy(tpl / "story.template.yaml", dest / "story.yaml")
    shutil.copy(tpl / "character.template.yaml", dest / "characters" / "hero.yaml")
    print(f"created {dest}/ (story.yaml, characters/hero.yaml, clips/, audio/, keyframes/)")
    print("next: edit story.yaml + characters/*.yaml, then `make_video plan " + str(dest / "story.yaml") + "`")
    return 0


def cmd_plan(args) -> int:
    story = _load(args, check_files=False)
    text = render_plan_json(story) if args.format == "json" else render_plan(story, frames_dir=args.frames_dir)
    if args.write:
        Path(args.write).parent.mkdir(parents=True, exist_ok=True)
        Path(args.write).write_text(text, encoding="utf-8")
        print(f"wrote {args.write}")
    else:
        sys.stdout.write(text)
    return 0


def cmd_render(args) -> int:
    story = _load(args)
    if args.max_seconds:
        story.output["max_seconds"] = args.max_seconds
    if args.no_compact:
        story.output["compact_variant"] = False
    out = Path(args.output) if args.output else Path("out") / (story.dir.name + ".mp4")
    for w in audio_license_warnings(story):
        print("warning:", w, file=sys.stderr)
    res = render(story, out, keep_work=args.keep_work, dry_run=args.dry_run)
    plan = res["plan"]
    for w in plan.warnings:
        print("warning:", w, file=sys.stderr)
    if args.dry_run:
        print("# filter graph\n" + plan.filter_graph + "\n\n# ffmpeg\n" + " ".join(plan.cmd))
        return 0
    print(f"master : {res['master']} ({Path(res['master']).stat().st_size / 1e6:.1f} MB, {plan.out_seconds:.2f}s)")
    if res["compact"]:
        print(f"compact: {res['compact']} ({Path(res['compact']).stat().st_size / 1e6:.1f} MB)")
    if res["credits"]:
        print(f"credits: {res['credits']}")
    return 0


def cmd_qc(args) -> int:
    path = Path(args.video)
    sheet = None if args.no_sheet else Path(args.sheet) if args.sheet else path.with_suffix(".sheet.jpg")
    rep = check(path, max_seconds=args.max_seconds, sheet=sheet, sheet_count=args.frames, loudness=not args.no_loudness)
    for line in rep.notes:
        print("info   :", line)
    for line in rep.warnings:
        print("warning:", line)
    for line in rep.errors:
        print("ERROR  :", line)
    if rep.sheet:
        print("sheet  :", rep.sheet)
    print("QC", "PASS" if rep.ok else "FAIL")
    return 0 if rep.ok else 1


def cmd_lastframe(args) -> int:
    out = args.output or str(Path(args.clip).with_suffix("")) + "_last.png"
    print(extract_last_frame(args.clip, out))
    return 0


def cmd_synth(args) -> int:
    names = sorted(sfxmod.GENERATORS) if args.all else args.names
    if not names:
        print("give sfx names or --all. available: " + ", ".join(sorted(sfxmod.GENERATORS)), file=sys.stderr)
        return 2
    for name in names:
        try:
            path = sfxmod.synth(name, args.out, seed=args.seed)
        except KeyError as exc:
            print(exc.args[0], file=sys.stderr)
            return 2
        print(f"{path}  license: {sfxmod.SYNTH_LICENSE}")
    return 0


def cmd_sheet(args) -> int:
    out = Path(args.output) if args.output else Path(args.clip).with_suffix(".sheet.jpg")
    path, jumps = clip_sheet(args.clip, out, every=args.every, cols=args.cols, thumb_w=args.width,
                             label=not args.no_labels, jump_threshold=args.jump_threshold)
    print(f"sheet: {path}")
    if jumps:
        print("abrupt picture changes at (s): " + ", ".join(str(j) for j in jumps) + "  <- check for morphing / unwanted cuts")
    else:
        print("no abrupt picture changes detected")
    print("review: double faces, extra limbs, morphing, camera drift, wrong character; reject the clip if any appear")
    return 0


def cmd_edl(args) -> int:
    story = _load(args)
    data = export_edl(story)
    text = json.dumps(data, indent=1)
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.output} ({len(data['cuts'])} cuts, {data['total']}s)")
    else:
        print(text)
    return 0


def cmd_edl_import(args) -> int:
    text = edit_yaml(edl_to_edit(load_edl(args.edl)))
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"wrote {args.output}: paste it into your story.yaml")
    else:
        sys.stdout.write(text)
    return 0


def cmd_licenses(args) -> int:
    story = _load(args)
    rows = [(s.shot, e) for s in story.segments for e in s.sfx] + [("(global)", e) for e in story.tracks]
    rows += [(f"amb:{k}", e) for k, e in story.ambience.items()]
    print(f"{'where':10} {'kind':9} {'file':28} {'license':22} source")
    for where, e in rows:
        print(f"{where:10} {e['kind']:9} {e['file'].name:28} {e['license']:22} {e['source']}")
    if story.music:
        m = story.music
        print(f"{'music':10} {'music':9} {m.file.name:28} {m.license:22} {m.source}")
    if not rows and not story.music:
        print("(no audio files declared)")
    for w in audio_license_warnings(story):
        print("warning:", w)
    return 0


def cmd_info(args) -> int:
    platforms = load_platforms(Path(args.dir))
    print("platforms (format.platform):")
    for name, p in platforms.items():
        c = p["canvas"]
        print(f"  {name:8} {c['width']}x{c['height']} @{c.get('fps', 24)}fps  max {p.get('max_seconds')}s")
    print("modes (format.mode): letterbox | fullframe")
    presets = load_presets(Path(args.dir))
    if presets:
        print("top_text presets:")
        for k, v in presets.items():
            print(f"  {k}: {' / '.join(v)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="make_video", description=__doc__)
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="scaffold a new story folder from templates/")
    s.add_argument("name")
    s.add_argument("--dir", default="stories")
    s.set_defaults(fn=cmd_init)

    s = sub.add_parser("plan", help="print shot list + ready-to-paste prompts (works before any clip exists)")
    s.add_argument("story")
    s.add_argument("--format", choices=["md", "json"], default="md")
    s.add_argument("--write", help="write to a file instead of stdout")
    s.add_argument("--frames-dir", default="frames")
    s.set_defaults(fn=cmd_plan, no_check_files=True)

    s = sub.add_parser("render", help="stitch clips into the final video")
    s.add_argument("story")
    s.add_argument("-o", "--output")
    s.add_argument("--max-seconds", type=float)
    s.add_argument("--no-compact", action="store_true", help="skip the 720-wide compact variant")
    s.add_argument("--keep-work", action="store_true")
    s.add_argument("--dry-run", action="store_true", help="print the filter graph and ffmpeg command only")
    s.set_defaults(fn=cmd_render)

    s = sub.add_parser("qc", help="check a rendered video + contact sheet")
    s.add_argument("video")
    s.add_argument("--max-seconds", type=float, default=140)
    s.add_argument("--sheet", help="contact sheet path (default: <video>.sheet.jpg)")
    s.add_argument("--no-sheet", action="store_true")
    s.add_argument("--frames", type=int, default=8)
    s.add_argument("--no-loudness", action="store_true")
    s.set_defaults(fn=cmd_qc)

    s = sub.add_parser("lastframe", help="extract the last frame of a clip to PNG (seed the next shot)")
    s.add_argument("clip")
    s.add_argument("-o", "--output")
    s.set_defaults(fn=cmd_lastframe)

    s = sub.add_parser("synth", help="synthesise original cartoon SFX (slide whistle, whoosh, boing, ...) into a folder")
    s.add_argument("names", nargs="*")
    s.add_argument("--all", action="store_true")
    s.add_argument("--out", default="audio")
    s.add_argument("--seed", type=int)
    s.set_defaults(fn=cmd_synth)

    s = sub.add_parser("sheet", help="QC contact sheet of ONE generated clip: a frame every 0.5 s with timestamps")
    s.add_argument("clip")
    s.add_argument("-o", "--output")
    s.add_argument("--every", type=float, default=0.5)
    s.add_argument("--cols", type=int, default=8)
    s.add_argument("--width", type=int, default=200)
    s.add_argument("--jump-threshold", type=float, default=0.35)
    s.add_argument("--no-labels", action="store_true")
    s.set_defaults(fn=cmd_sheet)

    s = sub.add_parser("edl", help="export the resolved cut list (with output start times) as JSON")
    s.add_argument("story")
    s.add_argument("-o", "--output")
    s.set_defaults(fn=cmd_edl)

    s = sub.add_parser("edl-import", help="turn an EDL json into an `edit:` block for story.yaml")
    s.add_argument("edl")
    s.add_argument("-o", "--output")
    s.set_defaults(fn=cmd_edl_import)

    s = sub.add_parser("licenses", help="list every audio file with its license and source")
    s.add_argument("story")
    s.set_defaults(fn=cmd_licenses)

    s = sub.add_parser("info", help="show platform presets, modes and top-text presets")
    s.add_argument("--dir", default=".")
    s.set_defaults(fn=cmd_info)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except ConfigError as exc:
        head = f"{exc.source}: " if exc.source else ""
        print(f"config error in {head.rstrip(': ') or 'config'}:", file=sys.stderr)
        for pr in exc.problems:
            print(f"  - {pr}", file=sys.stderr)
        return 2
    except MediaError as exc:
        print(f"media error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())

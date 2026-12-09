"""Load and validate story.yaml + character files. Collects every problem in one pass."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from .config import (
    DEFAULT_DUCKING, DEFAULT_OUTPUT, DEFAULT_TRANSITION, MODES, XFADE_NAMES, build_layout,
    deep_merge, find_repo_root, load_platforms, load_presets, load_yaml, validate_layout,
)
from .errors import ConfigError

CONTINUITY_MODES = ("keyframe", "last_frame_of_prev")
AUDIO_KINDS = ("sfx", "voice", "ambience", "music", "other")
CUT = "cut"
MAX_TEXT_LINES = 2
NC_HINTS = ("-nc", " nc", "non-commercial", "noncommercial", "non commercial")


@dataclass
class Character:
    id: str
    name: str
    species: str                 # free text: any being/object ("robot", "dragon", "teapot" ...)
    fields: dict[str, str] = field(default_factory=dict)   # any extra descriptive fields (fur, size, outfit ...)
    anchors: list[str] = field(default_factory=list)
    negative: list[str] = field(default_factory=list)
    source: Optional[Path] = None


@dataclass
class Segment:
    """One piece of the final timeline: a slice [start, end) of a shot's clip."""
    shot: str
    clip: Path
    start: float = 0.0
    end: Optional[float] = None       # None = until the end of the clip
    env: str = ""                     # ambience name (audio.ambience.<env>)
    gain_db: float = 0.0
    sfx: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class AudioItem:
    file: Path
    at: float                    # seconds on the final timeline (already offset for shot-relative items)
    volume: float
    license: str
    source: str
    kind: str
    fade_in: float = 0.0
    fade_out: float = 0.0
    shot: Optional[str] = None
    rel_at: float = 0.0          # as written in the config (relative to shot for shot items)
    loop_length: Optional[float] = None   # loop the file and cut to this many seconds (ambience runs)


@dataclass
class Shot:
    id: str
    clip: Path
    visual: str
    characters: list[str]
    location: str = ""
    camera: str = ""
    lighting: str = ""
    motion: str = ""
    seconds: Optional[float] = None
    continuity: str = "keyframe"
    keyframe: Optional[Path] = None
    sfx: list[dict[str, Any]] = field(default_factory=list)   # validated raw dicts; resolved in compose


@dataclass
class Music:
    file: Path
    license: str
    source: str
    volume: float = 0.5
    fade_in: float = 1.0
    fade_out: float = 1.5
    ducking: dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_DUCKING))


@dataclass
class Story:
    path: Path
    title: str
    style: str
    motion_style: str
    negative: list[str]
    characters: dict[str, Character]
    top_text: list[str]
    shots: list[Shot]
    transition: dict[str, Any]
    output: dict[str, Any]
    layout: dict[str, Any]
    platform: str
    music: Optional[Music] = None
    tracks: list[dict[str, Any]] = field(default_factory=list)   # global-timeline audio items (raw)
    clip_audio_volume: float = 1.0
    loudnorm: bool = False
    highpass_hz: float = 70.0
    clip_target_lufs: Optional[float] = None
    loudnorm_target_lufs: float = -16.0
    loudnorm_true_peak_db: float = -1.5
    ambience: dict[str, dict[str, Any]] = field(default_factory=dict)
    segments: list[Segment] = field(default_factory=list)
    edit_mode: bool = False

    @property
    def dir(self) -> Path:
        return self.path.parent


def load_character(path: Path) -> Character:
    data = load_yaml(path)
    if not isinstance(data, dict):
        raise ConfigError("character file must be a mapping", str(path))
    problems: list[str] = []
    for key in ("id", "species"):
        if not str(data.get(key, "") or "").strip():
            problems.append(f"missing required field '{key}'")
    for key in ("anchors", "negative"):
        if key in data and data[key] is not None and not isinstance(data[key], list):
            problems.append(f"'{key}' must be a list")
    if problems:
        raise ConfigError(problems, str(path))
    reserved = {"id", "name", "species", "anchors", "negative"}
    extra = {k: str(v) for k, v in data.items() if k not in reserved and v not in (None, "", [])}
    return Character(
        id=str(data["id"]), name=str(data.get("name") or data["id"]), species=str(data["species"]),
        fields=extra, anchors=[str(x) for x in (data.get("anchors") or []) if str(x).strip()],
        negative=[str(x) for x in (data.get("negative") or []) if str(x).strip()], source=path,
    )


def _find_character_file(ref: str, story_dir: Path) -> Optional[Path]:
    direct = Path(ref)
    cands = []
    if direct.suffix in (".yaml", ".yml"):
        cands.append(story_dir / direct)
    else:
        cands += [story_dir / "characters" / f"{ref}.yaml", story_dir / f"{ref}.yaml"]
    root = find_repo_root(story_dir)
    if root:
        cands.append(root / "characters" / (direct.name if direct.suffix else f"{ref}.yaml"))
    return next((c for c in cands if c.is_file()), None)


def _num(problems: list[str], where: str, value: Any, lo: float, hi: Optional[float] = None) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        problems.append(f"{where} must be a number (got {value!r})")
        return None
    if value < lo or (hi is not None and value > hi):
        rng = f">= {lo}" if hi is None else f"between {lo} and {hi}"
        problems.append(f"{where} must be {rng} (got {value})")
        return None
    return float(value)


def _audio_entry(problems: list[str], where: str, e: Any, sdir: Path, check_files: bool, default_kind: str) -> Optional[dict]:
    """Validate one audio entry (sfx / track / music); returns a normalised dict or None."""
    if not isinstance(e, dict) or not e.get("file"):
        problems.append(f"{where}: needs a mapping with 'file'")
        return None
    f = sdir / str(e["file"])
    if check_files and not f.is_file():
        problems.append(f"{where}: audio file not found: {f}")
    lic = str(e.get("license", "") or "").strip()
    src = str(e.get("source", "") or "").strip()
    if not lic:
        problems.append(f"{where}: 'license' is required (e.g. CC0, 'own work', 'CC-BY 4.0 + attribution')")
    if not src:
        problems.append(f"{where}: 'source' is required (URL, tool name, or 'own recording')")
    kind = e.get("kind", default_kind)
    if kind not in AUDIO_KINDS:
        problems.append(f"{where}: kind must be one of {AUDIO_KINDS}")
    if "volume_db" in e and "volume" not in e:
        db = _num(problems, f"{where}: volume_db", e["volume_db"], -60, 18)
        e = {**e, "volume": 10 ** ((db if db is not None else 0.0) / 20)}
    vol = _num(problems, f"{where}: volume", e.get("volume", 1.0), 0, 8)
    at = _num(problems, f"{where}: at", e.get("at", 0.0), 0)
    fi = _num(problems, f"{where}: fade_in", e.get("fade_in", 0.0), 0, 60)
    fo = _num(problems, f"{where}: fade_out", e.get("fade_out", 0.0), 0, 60)
    return {"file": f, "license": lic, "source": src, "kind": kind if kind in AUDIO_KINDS else default_kind,
            "volume": vol if vol is not None else 1.0, "at": at if at is not None else 0.0,
            "fade_in": fi or 0.0, "fade_out": fo or 0.0}


def parse_story(data: Any, path: Path, *, check_files: bool = True) -> Story:
    """Validate a parsed story mapping. ``path`` only resolves relative paths."""
    path = Path(path)
    sdir = path.parent
    problems: list[str] = []
    if not isinstance(data, dict):
        raise ConfigError("story file must be a YAML mapping", str(path))

    style = str(data.get("style", "") or "").strip()
    if not style:
        problems.append("'style' is required: one line describing the visual style (any style you like)")

    # ---- top text (needed before layout: line count moves the text block)
    top_text: list[str] = []
    raw_text, preset = data.get("top_text"), data.get("top_text_preset")
    if raw_text is not None and preset is not None:
        problems.append("use either top_text or top_text_preset, not both")
    elif preset is not None:
        presets = load_presets(sdir)
        if preset not in presets:
            problems.append(f"top_text_preset {preset!r} not found (available: {', '.join(sorted(presets)) or 'none'})")
        else:
            top_text = list(presets[preset])
    elif raw_text is not None:
        top_text = [raw_text] if isinstance(raw_text, str) else raw_text
        if not isinstance(top_text, list) or not all(isinstance(x, str) for x in top_text):
            problems.append("top_text must be a string or a list of strings")
            top_text = []
    if len(top_text) > MAX_TEXT_LINES:
        problems.append(f"top_text supports at most {MAX_TEXT_LINES} lines (got {len(top_text)})")
    if any(not t.strip() for t in top_text):
        problems.append("top_text lines must not be empty")
    top_text = [t.strip() for t in top_text]

    # ---- format / layout / output
    fmt = data.get("format") or {}
    platform = str(fmt.get("platform", "x"))
    mode = str(fmt.get("mode", "letterbox"))
    platforms = load_platforms(sdir)
    layout: dict[str, Any] = {}
    max_seconds_default = 140
    if platform not in platforms:
        problems.append(f"format.platform {platform!r} unknown (available: {', '.join(sorted(platforms))})")
    if mode not in MODES:
        problems.append(f"format.mode must be one of {MODES} (got {mode!r})")
    if platform in platforms and mode in MODES:
        try:
            layout = build_layout(platforms[platform], mode, data.get("layout"), len(top_text))
            problems += validate_layout(layout)
            max_seconds_default = platforms[platform].get("max_seconds", 140)
        except ConfigError as exc:
            problems += exc.problems
    output = deep_merge(DEFAULT_OUTPUT, data.get("output"))
    if output["fps"] is None and layout:
        output["fps"] = layout["canvas"].get("fps", 24)
    if output["max_seconds"] is None:
        output["max_seconds"] = max_seconds_default
    _num(problems, "output.fps", output["fps"], 1, 120)
    _num(problems, "output.max_seconds", output["max_seconds"], 1, 3600)
    _num(problems, "output.crf", output["crf"], 0, 51)
    _num(problems, "output.end_fade", output["end_fade"], 0, 10)
    if not isinstance(output["compact_variant"], bool):
        problems.append("output.compact_variant must be true or false")
    edit_raw = data.get("edit")
    base_tr = {"name": CUT, "duration": 0.0} if edit_raw is not None else DEFAULT_TRANSITION
    transition = deep_merge(base_tr, data.get("transition"))
    if transition["name"] == CUT:
        transition["duration"] = 0.0
    elif transition["name"] not in XFADE_NAMES:
        problems.append(f"transition.name {transition['name']!r} unsupported; choose one of: cut, {', '.join(sorted(XFADE_NAMES))}")
    else:
        _num(problems, "transition.duration", transition["duration"], 0.1, 3.0)

    # ---- characters
    chars: dict[str, Character] = {}
    refs = data.get("characters", [])
    if not isinstance(refs, list) or not refs:
        problems.append("characters must be a non-empty list (ids or paths to character yaml files)")
        refs = []
    for ref in refs:
        found = _find_character_file(str(ref), sdir)
        if not found:
            problems.append(f"character {ref!r} not found (looked in <story>/characters and <repo>/characters)")
            continue
        try:
            ch = load_character(found)
        except ConfigError as exc:
            problems += [f"character {ref!r}: {p}" for p in exc.problems]
            continue
        if ch.id in chars:
            problems.append(f"character id {ch.id!r} listed twice")
        chars[ch.id] = ch

    # ---- shots
    shots: list[Shot] = []
    raw_shots = data.get("shots")
    if not isinstance(raw_shots, list) or not raw_shots:
        problems.append("shots must be a non-empty list")
        raw_shots = []
    seen: set[str] = set()
    for i, s in enumerate(raw_shots):
        if not isinstance(s, dict):
            problems.append(f"shots[{i}] must be a mapping")
            continue
        sid = str(s.get("id", f"s{i + 1:02d}"))
        where = f"shot {sid!r}"
        if sid in seen:
            problems.append(f"{where}: duplicate shot id")
        seen.add(sid)
        clip = s.get("clip")
        if not isinstance(clip, str) or not clip:
            problems.append(f"{where}: 'clip' is required")
            clip_path = Path(".")
        else:
            clip_path = sdir / clip
            if check_files and not clip_path.is_file():
                problems.append(f"{where}: clip file not found: {clip_path}")
        if not str(s.get("visual", "")).strip():
            problems.append(f"{where}: 'visual' description is required")
        scs = s.get("characters", list(chars))
        if not isinstance(scs, list):
            problems.append(f"{where}: 'characters' must be a list")
            scs = []
        for cid in scs:
            if cid not in chars:
                problems.append(f"{where}: unknown character {cid!r} (declare it in story 'characters')")
        cont = s.get("continuity", "keyframe")
        if cont not in CONTINUITY_MODES:
            problems.append(f"{where}: continuity must be one of {CONTINUITY_MODES} (got {cont!r})")
        elif cont == "last_frame_of_prev" and i == 0:
            problems.append(f"{where}: the first shot cannot use continuity 'last_frame_of_prev'")
        secs = s.get("seconds")
        if secs is not None:
            secs = _num(problems, f"{where}: seconds", secs, 0.5)
        sfx_raw = s.get("sfx") or []
        if not isinstance(sfx_raw, list):
            problems.append(f"{where}: sfx must be a list")
            sfx_raw = []
        sfx: list[dict] = []
        for j, e in enumerate(sfx_raw):
            norm = _audio_entry(problems, f"{where} sfx[{j}]", e, sdir, check_files, "sfx")
            if norm:
                sfx.append(norm)
        kf = s.get("keyframe")
        shots.append(Shot(
            id=sid, clip=clip_path, visual=str(s.get("visual", "")).strip(), characters=[str(c) for c in scs],
            location=str(s.get("location", "") or ""), camera=str(s.get("camera", "") or ""),
            lighting=str(s.get("lighting", "") or ""), motion=str(s.get("motion", "") or ""),
            seconds=secs, continuity=str(cont), keyframe=(sdir / kf) if kf else None, sfx=sfx,
        ))

    # ---- edit list (hard-cut EDL): pieces of the generated clips, in order
    segments: list[Segment] = []
    shot_by_id = {sh.id: sh for sh in shots}
    if edit_raw is not None:
        if not isinstance(edit_raw, list) or not edit_raw:
            problems.append("edit must be a non-empty list of cuts")
            edit_raw = []
        for sh in shots:
            if sh.sfx:
                problems.append(f"shot {sh.id!r}: with an 'edit' list, put sfx on the edit cuts, not on shots")
        for i, c in enumerate(edit_raw):
            where = f"edit[{i}]"
            if not isinstance(c, dict) or c.get("shot") not in shot_by_id:
                problems.append(f"{where}: 'shot' must be the id of a declared shot (got {c.get('shot') if isinstance(c, dict) else c!r})")
                continue
            a = _num(problems, f"{where}: in", c.get("in", 0.0), 0)
            b = c.get("out")
            if b is not None:
                b = _num(problems, f"{where}: out", b, 0.1)
            if a is not None and b is not None and b - a < 0.2:
                problems.append(f"{where}: out must be at least 0.2 s after in")
            gain = _num(problems, f"{where}: gain_db", c.get("gain_db", 0.0), -40, 40)
            sfx_c: list[dict] = []
            for j, e in enumerate(c.get("sfx") or []):
                norm = _audio_entry(problems, f"{where} sfx[{j}]", e, sdir, check_files, "sfx")
                if norm:
                    sfx_c.append(norm)
            segments.append(Segment(shot=c["shot"], clip=shot_by_id[c["shot"]].clip, start=a or 0.0, end=b,
                                    env=str(c.get("env", "") or ""), gain_db=gain or 0.0, sfx=sfx_c))
    else:
        for sh in shots:
            segments.append(Segment(shot=sh.id, clip=sh.clip, start=0.0, end=sh.seconds, sfx=sh.sfx))

    # ---- audio
    audio = data.get("audio") or {}
    if not isinstance(audio, dict):
        problems.append("audio must be a mapping (music / tracks / clip_audio_volume)")
        audio = {}
    music: Optional[Music] = None
    m = audio.get("music")
    if m is not None:
        norm = _audio_entry(problems, "audio.music", m, sdir, check_files, "music")
        if norm:
            duck = deep_merge(DEFAULT_DUCKING, m.get("ducking") if isinstance(m, dict) else None)
            if duck["under"] not in ("sfx", "all"):
                problems.append("audio.music.ducking.under must be 'sfx' or 'all'")
            _num(problems, "audio.music.ducking.threshold", duck["threshold"], 0.0001, 1)
            _num(problems, "audio.music.ducking.ratio", duck["ratio"], 1, 20)
            _num(problems, "audio.music.ducking.attack", duck["attack"], 0.01, 2000)
            _num(problems, "audio.music.ducking.release", duck["release"], 0.01, 9000)
            music = Music(file=norm["file"], license=norm["license"], source=norm["source"],
                          volume=norm["volume"] if "volume" in m else 0.5,
                          fade_in=norm["fade_in"] if "fade_in" in m else 1.0,
                          fade_out=norm["fade_out"] if "fade_out" in m else 1.5, ducking=duck)
    tracks: list[dict] = []
    for j, e in enumerate(audio.get("tracks") or []):
        norm = _audio_entry(problems, f"audio.tracks[{j}]", e, sdir, check_files, "ambience")
        if norm:
            tracks.append(norm)
    cav = _num(problems, "audio.clip_audio_volume", audio.get("clip_audio_volume", 1.0), 0, 4)
    loudnorm = audio.get("loudnorm", False)
    if not isinstance(loudnorm, bool):
        problems.append("audio.loudnorm must be true or false")
    hp = _num(problems, "audio.highpass_hz", audio.get("highpass_hz", 70), 0, 400)
    lnt = _num(problems, "audio.loudnorm_target_lufs", audio.get("loudnorm_target_lufs", -16.0), -36, -5)
    ltp = _num(problems, "audio.loudnorm_true_peak_db", audio.get("loudnorm_true_peak_db", -1.5), -9, 0)
    ctl = audio.get("clip_target_lufs")
    if ctl is not None:
        ctl = _num(problems, "audio.clip_target_lufs", ctl, -60, 0)
    ambience: dict[str, dict] = {}
    amb_raw = audio.get("ambience") or {}
    if not isinstance(amb_raw, dict):
        problems.append("audio.ambience must be a mapping of name -> audio entry")
        amb_raw = {}
    for name, e in amb_raw.items():
        norm = _audio_entry(problems, f"audio.ambience.{name}", e, sdir, check_files, "ambience")
        if norm:
            ambience[str(name)] = norm
    for seg in segments:
        if seg.env and seg.env not in ambience:
            problems.append(f"edit/shot {seg.shot!r}: env {seg.env!r} is not defined in audio.ambience")

    neg = data.get("negative") or []
    if not isinstance(neg, list):
        problems.append("negative must be a list of strings")
        neg = []

    if problems:
        raise ConfigError(problems, str(path))
    return Story(
        path=path, title=str(data.get("title", path.parent.name)), style=style,
        motion_style=str(data.get("motion_style", "") or ""), negative=[str(x) for x in neg],
        characters=chars, top_text=top_text, shots=shots, transition=transition, output=output,
        layout=layout, platform=platform, music=music, tracks=tracks,
        clip_audio_volume=cav if cav is not None else 1.0, loudnorm=bool(loudnorm),
        highpass_hz=hp if hp is not None else 70.0, clip_target_lufs=ctl,
        loudnorm_target_lufs=lnt if lnt is not None else -16.0, loudnorm_true_peak_db=ltp if ltp is not None else -1.5,
        ambience=ambience,
        segments=segments, edit_mode=edit_raw is not None,
    )


def load_story(path, *, check_files: bool = True) -> Story:
    path = Path(path)
    return parse_story(load_yaml(path), path, check_files=check_files)


def audio_license_warnings(story: Story) -> list[str]:
    warns = []
    items = [(f"shot {s.shot}", e) for s in story.segments for e in s.sfx] + [("track", e) for e in story.tracks]
    items += [(f"ambience {k}", e) for k, e in story.ambience.items()]
    if story.music:
        items.append(("music", {"file": story.music.file, "license": story.music.license}))
    for where, e in items:
        lic = str(e["license"]).lower()
        if any(h in lic for h in NC_HINTS):
            warns.append(f"{where}: {Path(e['file']).name} has a non-commercial license ({e['license']}); avoid for public posts")
    return warns

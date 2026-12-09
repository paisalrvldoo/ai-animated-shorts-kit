"""Thin ffprobe / ffmpeg helpers (no third-party dependencies)."""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .errors import MediaError


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise MediaError(f"'{name}' not found on PATH. Install ffmpeg (includes ffprobe).")
    return path


def run(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        tail = "\n".join(proc.stderr.strip().splitlines()[-15:])
        raise MediaError(f"command failed ({proc.returncode}): {' '.join(cmd[:4])} ...\n{tail}")
    return proc


@dataclass
class MediaInfo:
    path: Path
    duration: float
    video_index: int
    width: int
    height: int
    fps: float
    has_audio: bool
    video_codec: str = ""
    video_profile: str = ""
    pix_fmt: str = ""
    audio_codec: str = ""
    size_bytes: int = 0
    bit_rate: int = 0


def _fraction(text: str) -> float:
    try:
        num, _, den = text.partition("/")
        return float(num) / float(den) if den else float(num)
    except (ValueError, ZeroDivisionError):
        return 0.0


def probe(path) -> MediaInfo:
    path = Path(path)
    if not path.is_file():
        raise MediaError(f"file not found: {path}")
    require_tool("ffprobe")
    proc = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    data = json.loads(proc.stdout or "{}")
    streams = data.get("streams", [])
    video = None
    for s in streams:  # skip cover-art "video" streams (attached_pic)
        if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic"):
            video = s
            break
    if video is None:
        raise MediaError(f"no video stream in {path}")
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    duration = float(fmt.get("duration") or video.get("duration") or 0)
    fps = _fraction(video.get("avg_frame_rate", "0")) or _fraction(video.get("r_frame_rate", "0"))
    return MediaInfo(
        path=path,
        duration=duration,
        video_index=int(video["index"]),
        width=int(video.get("width", 0)),
        height=int(video.get("height", 0)),
        fps=fps,
        has_audio=audio is not None,
        video_codec=video.get("codec_name", ""),
        video_profile=video.get("profile", ""),
        pix_fmt=video.get("pix_fmt", ""),
        audio_codec=(audio or {}).get("codec_name", ""),
        size_bytes=int(fmt.get("size") or path.stat().st_size),
        bit_rate=int(fmt.get("bit_rate") or 0),
    )


def extract_last_frame(clip, out_png, *, window: float = 1.0) -> Path:
    """Write the last frame of ``clip`` to ``out_png``.

    Idea credit: agent-video-toolkit's chain_video (last frame of one clip
    seeds the next one). Reimplemented here with plain ffmpeg.
    """
    clip, out_png = Path(clip), Path(out_png)
    if not clip.is_file():
        raise MediaError(f"clip not found: {clip}")
    require_tool("ffmpeg")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Seek to the last `window` seconds and keep overwriting one image: the final frame wins.
    run(["ffmpeg", "-v", "error", "-y", "-sseof", f"-{window}", "-i", str(clip),
         "-map", "0:v:0", "-update", "1", "-frames:v", "99999", "-q:v", "1", str(out_png)])
    if not out_png.is_file() or out_png.stat().st_size == 0:
        raise MediaError(f"could not extract last frame from {clip}")
    return out_png


def audio_duration(path) -> float:
    """Duration in seconds of an audio (or any media) file."""
    path = Path(path)
    if not path.is_file():
        raise MediaError(f"file not found: {path}")
    require_tool("ffprobe")
    proc = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)])
    try:
        return float(proc.stdout.strip())
    except ValueError:
        raise MediaError(f"cannot read duration of {path}")


def clip_loudness(path, start: float = 0.0, end: float | None = None) -> float | None:
    """Integrated loudness (LUFS) of a slice of a file's audio; None if silent or no audio."""
    import re
    path = Path(path)
    cmd = ["ffmpeg", "-nostats", "-hide_banner"]
    if start:
        cmd += ["-ss", f"{start:.3f}"]
    if end is not None:
        cmd += ["-to", f"{end:.3f}"] if not start else ["-t", f"{end - start:.3f}"]
    cmd += ["-i", str(path), "-vn", "-af", "ebur128", "-f", "null", "-"]
    proc = run(cmd, check=False)
    text = proc.stderr
    tail = text[text.rfind("Summary:"):] if "Summary:" in text else ""
    m = re.search(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", tail)
    return float(m.group(1)) if m else None

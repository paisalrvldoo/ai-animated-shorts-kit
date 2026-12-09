"""Post-render checks: codec/profile, resolution, length, audio, loudness, faststart, contact sheet."""
from __future__ import annotations

import re
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .media import MediaInfo, probe, run, require_tool

MAX_BYTES_X = 512 * 1024 * 1024


@dataclass
class QcReport:
    path: Path
    info: MediaInfo
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    loudness_lufs: Optional[float] = None
    true_peak_db: Optional[float] = None
    sheet: Optional[Path] = None

    @property
    def ok(self) -> bool:
        return not self.errors


def moov_before_mdat(path: Path) -> Optional[bool]:
    """True if the MP4 'moov' atom precedes 'mdat' (i.e. +faststart). None if undetermined."""
    try:
        with path.open("rb") as fh:
            pos, size_total = 0, path.stat().st_size
            while pos < size_total:
                fh.seek(pos)
                hdr = fh.read(8)
                if len(hdr) < 8:
                    return None
                size, kind = struct.unpack(">I4s", hdr)
                if kind == b"moov":
                    return True
                if kind == b"mdat":
                    return False
                if size == 1:
                    size = struct.unpack(">Q", fh.read(8))[0]
                if size < 8:
                    return None
                pos += size
    except OSError:
        return None
    return None


def measure_loudness(path: Path) -> tuple[Optional[float], Optional[float]]:
    proc = run(["ffmpeg", "-nostats", "-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], check=False)
    text = proc.stderr
    tail = text[text.rfind("Summary:"):] if "Summary:" in text else ""
    i = re.search(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", tail)
    p = re.search(r"Peak:\s+(-?\d+(?:\.\d+)?)\s+dBFS", tail)
    return (float(i.group(1)) if i else None, float(p.group(1)) if p else None)


def contact_sheet(path: Path, out: Path, *, count: int = 8, cols: int = 4, thumb_w: int = 270) -> Path:
    """Tile `count` evenly spaced frames into one JPEG."""
    info = probe(path)
    rows = (count + cols - 1) // cols
    rate = count / max(info.duration, 0.1)
    vf = f"fps={rate:.6f},scale={thumb_w}:-2,tile={cols}x{rows}:padding=4:color=black"
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vf", vf, "-frames:v", "1", "-q:v", "3", str(out)])
    return out


def check(path, *, max_seconds: float = 140, sheet: Optional[Path] = None, sheet_count: int = 8,
          loudness: bool = True) -> QcReport:
    require_tool("ffprobe")
    path = Path(path)
    info = probe(path)
    rep = QcReport(path=path, info=info)
    e, w, n = rep.errors, rep.warnings, rep.notes
    n.append(f"{info.width}x{info.height} {info.fps:.2f}fps {info.duration:.2f}s {info.size_bytes / 1e6:.1f} MB "
             f"{info.video_codec}/{info.video_profile} {info.pix_fmt} audio={info.audio_codec or 'none'}")
    if info.video_codec != "h264":
        e.append(f"video codec is {info.video_codec}, expected h264")
    if info.pix_fmt != "yuv420p":
        e.append(f"pixel format is {info.pix_fmt}, expected yuv420p")
    if info.video_profile and info.video_profile not in ("Main", "High", "Constrained Baseline", "Baseline"):
        w.append(f"H.264 profile {info.video_profile}; Main is the most compatible")
    if info.video_profile == "High":
        w.append("H.264 profile High: fine for X, but Main opens on more chat apps/devices")
    if info.duration > max_seconds + 0.05:
        e.append(f"duration {info.duration:.2f}s exceeds max {max_seconds:g}s")
    if info.duration < 1:
        e.append("video shorter than 1 second")
    if not info.has_audio:
        w.append("no audio track")
    elif info.audio_codec != "aac":
        w.append(f"audio codec is {info.audio_codec}, AAC is the safe choice")
    if info.width % 2 or info.height % 2:
        e.append("odd dimensions (H.264 needs even width/height)")
    ratio = info.width / info.height if info.height else 0
    if not (abs(ratio - 9 / 16) < 0.01 or abs(ratio - 16 / 9) < 0.01 or abs(ratio - 1) < 0.01 or abs(ratio - 4 / 5) < 0.01):
        w.append(f"unusual aspect ratio {info.width}:{info.height}")
    if info.fps > 60.5:
        w.append(f"{info.fps:.0f} fps is above 60")
    if info.size_bytes > MAX_BYTES_X:
        e.append(f"file is {info.size_bytes / 1e6:.0f} MB; X limit is 512 MB")
    if info.size_bytes > 100 * 1024 * 1024:
        w.append("file > 100 MB: consider the compact variant")
    fs = moov_before_mdat(path)
    if fs is False:
        w.append("moov atom is after mdat: no +faststart (slow start while streaming)")
    if loudness and info.has_audio:
        rep.loudness_lufs, rep.true_peak_db = measure_loudness(path)
        if rep.loudness_lufs is not None:
            n.append(f"loudness {rep.loudness_lufs:.1f} LUFS, true peak {rep.true_peak_db} dBFS")
            if rep.loudness_lufs < -26:
                w.append("very quiet (< -26 LUFS)")
            if rep.true_peak_db is not None and rep.true_peak_db > -0.5:
                w.append(f"true peak {rep.true_peak_db} dBFS is close to clipping")
    if info.has_audio:
        gaps = find_silences(path)
        if gaps:
            w.append("silent gaps in audio (>= 0.5 s below -45 dB): " + ", ".join(f"{a:.1f}-{b:.1f}s" for a, b in gaps[:6]))
    if sheet:
        rep.sheet = contact_sheet(path, Path(sheet), count=sheet_count)
    return rep


def clip_sheet(path, out, *, every: float = 0.5, cols: int = 8, thumb_w: int = 200, label: bool = True,
               jump_threshold: float = 0.35) -> tuple[Path, list[float]]:
    """Contact sheet of ONE generated clip: a frame every `every` seconds, timestamp on each frame.

    Review it for double faces, extra limbs, morphing, camera drift. Also returns timestamps where the
    picture changes abruptly (scene score > jump_threshold): likely morphs or unwanted cuts.
    """
    path, out = Path(path), Path(out)
    info = probe(path)
    count = max(1, int(info.duration / every))
    rows = (count + cols - 1) // cols
    vf = f"fps=1/{every},scale={thumb_w}:-2"
    if label:
        try:
            from .config import resolve_font
            font = resolve_font("DejaVuSans-Bold")
            fe = font.replace("\\", "/").replace(":", "\\:")
            vf += (f",drawtext=fontfile='{fe}':text='%{{pts\\:hms}}':x=4:y=4:fontsize=16:fontcolor=yellow:"
                   f"box=1:boxcolor=black@0.6")
        except Exception:  # missing font: sheet without labels
            pass
    vf += f",tile={cols}x{rows}:padding=3:color=black"
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vf", vf, "-frames:v", "1", "-q:v", "3", str(out)])
    jumps = detect_jumps(path, jump_threshold)
    return out, jumps


def detect_jumps(path, threshold: float = 0.35) -> list[float]:
    proc = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-an",
                "-vf", f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"], check=False)
    return [round(float(m), 2) for m in re.findall(r"pts_time:(\d+(?:\.\d+)?)", proc.stderr)]


def find_silences(path, *, noise_db: float = -45.0, min_len: float = 0.5) -> list[tuple[float, float]]:
    """(start, end) of silent stretches in the audio track."""
    proc = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
                f"silencedetect=n={noise_db}dB:d={min_len}", "-f", "null", "-"], check=False)
    starts = [float(x) for x in re.findall(r"silence_start: (-?\d+(?:\.\d+)?)", proc.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?\d+(?:\.\d+)?)", proc.stderr)]
    out = []
    for i, st in enumerate(starts):
        out.append((max(st, 0.0), ends[i] if i < len(ends) else probe(path).duration))
    return out

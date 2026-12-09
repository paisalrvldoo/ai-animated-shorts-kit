"""Procedural cartoon SFX: original sounds synthesised from math (no samples, no third-party rights).

Pure Python (wave + math + random), deterministic for a given seed. Typical cues:
slide whistle up/down, whoosh, boing, sparkle, pop, bonk. Output: mono 16-bit WAV at 48 kHz,
peak-normalised to 0.8. Write them into your story's audio/ folder and list them in the config with
license "original (make_video synth, CC0)".
"""
from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path
from typing import Callable

SR = 48000
PEAK = 0.8
SYNTH_LICENSE = "original, synthesised by make_video synth (CC0)"
SYNTH_SOURCE = "make_video synth"


def _t(n: int):
    return [i / SR for i in range(n)]


def slide_whistle(f0: float = 500, f1: float = 1800, dur: float = 0.6, seed: int = 1) -> list[float]:
    rnd = random.Random(seed)
    n = int(SR * dur)
    out, phase = [], 0.0
    ratio = f1 / f0
    for i in range(n):
        t = i / SR
        f = f0 * ratio ** (i / max(n - 1, 1)) * (1 + 0.02 * math.sin(2 * math.pi * 6 * t))
        phase += 2 * math.pi * f / SR
        x = math.sin(phase) + 0.15 * math.sin(2 * phase) + 0.03 * rnd.gauss(0, 1)
        env = min(1.0, t / 0.02) * min(1.0, (dur - t) / 0.05)
        out.append(x * env)
    return out


def slide_up(seed: int = 1) -> list[float]:
    return slide_whistle(500, 1800, 0.6, seed)


def slide_down(seed: int = 1) -> list[float]:
    return slide_whistle(1800, 400, 0.7, seed)


def whoosh(dur: float = 0.45, seed: int = 2) -> list[float]:
    """Noise through a sweeping one-pole low-pass, minus a moving average (band-pass-ish), swelling envelope."""
    rnd = random.Random(seed)
    n = int(SR * dur)
    y, lp = [], 0.0
    for k in range(n):
        t = k / SR
        fc = 300 + 2500 * math.sin(math.pi * t / dur)
        a = math.exp(-2 * math.pi * fc / SR)
        lp = a * lp + (1 - a) * rnd.gauss(0, 1)
        y.append(lp)
    w = 40
    csum, run = [0.0], 0.0
    for v in y:
        run += v
        csum.append(run)
    out = []
    for k in range(n):
        lo, hi = max(0, k - w // 2), min(n, k + w // 2)
        avg = (csum[hi] - csum[lo]) / max(hi - lo, 1)
        env = math.sin(math.pi * (k / SR) / dur) ** 2
        out.append((y[k] - avg) * env)
    return out


def boing(dur: float = 0.6, f: float = 180, seed: int = 3) -> list[float]:
    n = int(SR * dur)
    out, phase = [], 0.0
    for i in range(n):
        t = i / SR
        fr = f * (1 + 0.6 * math.exp(-t * 8) * math.sin(2 * math.pi * 14 * t))
        phase += 2 * math.pi * fr / SR
        out.append((math.sin(phase) + 0.3 * math.sin(2 * phase)) * math.exp(-t * 5) * min(1.0, t / 0.004))
    return out


def sparkle(seed: int = 4) -> list[float]:
    n = int(SR * 0.9)
    out = [0.0] * n
    for idx, f in enumerate((2093, 2637, 3136, 4186)):
        d = idx * 0.07
        for i in range(int(d * SR), n):
            tt = i / SR - d
            out[i] += math.sin(2 * math.pi * f * tt) * math.exp(-tt * 6)
    return out


def pop(seed: int = 5) -> list[float]:
    n = int(SR * 0.18)
    out, phase = [], 0.0
    for i in range(n):
        t = i / SR
        phase += 2 * math.pi * (900 * math.exp(-t * 28) + 150) / SR
        out.append(math.sin(phase) * math.exp(-t * 30) * min(1.0, t / 0.001))
    return out


def bonk(seed: int = 6) -> list[float]:
    rnd = random.Random(seed)
    n = int(SR * 0.35)
    out, phase = [], 0.0
    for i in range(n):
        t = i / SR
        phase += 2 * math.pi * (260 * math.exp(-t * 14) + 90) / SR
        click = rnd.gauss(0, 1) * math.exp(-t * 400) * 0.4
        out.append((math.sin(phase) + 0.25 * math.sin(2.7 * phase)) * math.exp(-t * 11) + click)
    return out


GENERATORS: dict[str, Callable[..., list[float]]] = {
    "slide_up": slide_up, "slide_down": slide_down, "whoosh": whoosh, "boing": boing,
    "sparkle": sparkle, "pop": pop, "bonk": bonk,
}


def write_wav(path, samples: list[float], *, peak: float = PEAK) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    m = max((abs(x) for x in samples), default=0.0) or 1.0
    data = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, x / m * peak)) * 32767)) for x in samples)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data)
    return path


def synth(name: str, out_dir, *, seed: int | None = None) -> Path:
    if name not in GENERATORS:
        raise KeyError(f"unknown sfx {name!r}; choose from: {', '.join(sorted(GENERATORS))}")
    gen = GENERATORS[name]
    samples = gen(seed=seed) if seed is not None else gen()
    return write_wav(Path(out_dir) / f"{name}.wav", samples)

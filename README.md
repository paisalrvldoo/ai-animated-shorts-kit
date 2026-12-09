# ai-animated-shorts-kit

A raw, model-agnostic **template** for making short vertical AI-animated stories (9:16) for X, TikTok, Reels and Shorts.

You describe the story and characters in one YAML file. The kit:

1. **plans**: prints ready-to-paste image and video prompts per shot, with a locked character description in every prompt;
2. **assembles**: stitches the clips *you* generate (with any video model) using ffmpeg: transitions, letterbox or full-frame layout,
   a fixed 1-2 line top text, layered SFX, a music bed with fades and ducking;
3. **checks**: codec, size, length against the platform limit, loudness, contact sheet.

It contains no finished content and calls no video API: bring your own model (Grok Imagine, Muse, Veo, Kling, Sora, Runway, ComfyUI, ...).
Agents (Grok, Muse, Claude Code, Antigravity, Codex, ...) can drive it through [`SKILL.md`](SKILL.md) and [`AGENTS.md`](AGENTS.md).

## Install
Needs Python 3.10+ and ffmpeg/ffprobe (libx264, drawtext).
```bash
git clone <your repo> && cd ai-animated-shorts-kit
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q          # optional
```

## Workflow
```bash
make_video init my-story                          # scaffold stories/my-story from templates/
$EDITOR stories/my-story/story.yaml stories/my-story/characters/hero.yaml
make_video plan stories/my-story/story.yaml       # prompts per shot (--format json for agents)
# generate keyframes + clips with your video model, save to the paths in story.yaml
make_video lastframe stories/my-story/clips/s01.mp4 -o frames/s02_start.png   # optional continuity helper
make_video render stories/my-story/story.yaml -o out/my-story.mp4
make_video qc out/my-story.mp4                    # + out/my-story.sheet.jpg
```
`render` writes the master (H.264 Main, yuv420p, AAC 128k, faststart), a 720-wide ~2.5 Mbps compact copy
(`*_720w.mp4`, best for chat apps and X), and `*.credits.md` when audio is used.

## Layouts
`format.platform`: `x` (max 140 s), `tiktok`, `reels`, `shorts` (see `make_video info`, `config/platforms.yaml`).
`format.mode`:
- `letterbox`: landscape strip centred on a black 9:16 canvas, 1-2 lines of fixed text above it (reference look; 1080x1920, strip 1080x608).
- `fullframe`: the clip fills the canvas (cover/crop); text on a translucent box near the top.

## Audio
Per-shot `sfx[]` with timestamps (`at` = seconds from shot start), global `audio.tracks[]`, one `audio.music` bed with fades and
sidechain ducking under SFX, optional `audio.loudnorm`. Every audio file needs `license` and `source`; `make_video licenses` prints them.

## Quick start (Bahasa Indonesia)
1. `make_video init cerita-gue` lalu edit `story.yaml` dan `characters/hero.yaml`.
2. `make_video plan ...` untuk dapat prompt tiap adegan; generate klip pakai model video apa saja.
3. `make_video render ...` lalu `make_video qc ...`. Kalau video gak bisa dibuka di aplikasi, kirim file `*_720w.mp4`.

## Copyright
Use your own clips and your own or CC0/licensed sounds. Do not include footage, audio or text from other people's videos (reference videos are for study only).
Generated media is gitignored. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for borrowed ideas.

## Repo map
See [`AGENTS.md`](AGENTS.md). Docs: [`docs/pipeline.md`](docs/pipeline.md), [`docs/platform-specs.md`](docs/platform-specs.md), [`docs/playbook.md`](docs/playbook.md) (stub), [`docs/references.md`](docs/references.md).

License: MIT.

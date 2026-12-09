# ai-animated-shorts-kit

A raw, **agent-agnostic** and **model-agnostic** template for making funny vertical AI-animated shorts (9:16) for X, TikTok, Reels and Shorts.

You (or your AI agent) bring the idea and the video model. The kit gives you the method and the tools:

| step | what the kit does |
|---|---|
| **plan** | one YAML story + character files -> ready-to-paste image and video prompts per shot, with locked character descriptions |
| **QC clips** | a contact sheet of every generated clip (a frame every 0.5 s, timestamps) to catch faces, limbs, morphing and drift before you edit |
| **edit** | hard-cut edit list (EDL style: pieces of clips with `in`/`out`), or whole-clip transitions; letterbox or full-frame layout, 1-2 lines of fixed text |
| **sound** | ambience loops, music bed with ducking, SFX on the hit, original procedural SFX, per-clip loudness, high-pass, two-pass loudnorm (default -16 LUFS, settable e.g. -14 for X), license tracking |
| **check** | codec, size, length vs platform, loudness, silent gaps, contact sheet of the result |

It contains **no finished content, no video-model API code and no keys.** Not tested with every model: it does not call any, so it works with whatever you generate the clips with
(Grok Imagine, Muse, Veo, Kling, Sora, Runway, ComfyUI, ...). Nothing here is a claim that a specific product was tested end to end.

## Quick start: let any agent do it

1. Install the requirements (below).
2. Open your agent (Grok, Muse, Claude Code, Codex, Cursor, Antigravity, ...) in this folder and tell it:

   > Read `SKILL.md` and make me a funny animated short about **<your idea>**. Use the kit's playbook. Ask me before posting anything.

   [`SKILL.md`](SKILL.md) is the step-by-step workflow the agent follows (also see [`AGENTS.md`](AGENTS.md)). Agents with their own video tools generate the clips; for others, the agent prints the prompts and you paste them into any tool and save the files.
3. Get `out/<name>.mp4` (master) and `out/<name>_720w.mp4` (small copy that opens everywhere), plus `out/<name>.credits.md`.

Prefer to do it by hand? Section "Idea to finished video" below.

## Requirements
- Python 3.10+ (only dependency: PyYAML)
- `ffmpeg` and `ffprobe` with `libx264` and `drawtext` (fonts: DejaVu Sans Bold or a font path in `layout.text.font`)
- Your own way to generate images and video clips (any model or app)

```bash
git clone https://github.com/paisalrvldoo/ai-animated-shorts-kit && cd ai-animated-shorts-kit
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q            # optional; builds its own tiny dummy clips
.venv/bin/make_video --version && ffmpeg -version | head -1
```

## Idea to finished video
```bash
make_video init my-story                               # stories/my-story/{story.yaml,characters/,clips/,audio/,keyframes/}
$EDITOR stories/my-story/story.yaml stories/my-story/characters/hero.yaml
make_video plan stories/my-story/story.yaml            # prompts for every shot (--format json for agents)
```
1. **Idea.** One tiny want, a recurring cast of 2-3 characters, 10-12 gags in different places (see [`docs/playbook.md`](docs/playbook.md) for the 60 s structure).
2. **Characters.** One file per character; anchors repeat word for word in every prompt. One reference image each (single view, one face).
3. **Keyframes and clips.** Generate a keyframe per shot, then a 6 s clip per shot with any image-to-video tool. Use a locked camera, one gag per shot, and ask for the
   action sequence (anticipation -> action -> impact -> reaction). Also generate 3-4 reaction close-ups. Save to the paths in `story.yaml`.
4. **Glitch QC.** `make_video sheet stories/my-story/clips/s01.mp4` for every clip. Reject double faces, extra limbs, morphing, drift.
5. **Edit.** Add an `edit:` list with the best 2-3 s of each clip (cuts of about 2 s, alternating action and reaction). `make_video edl` exports it.
6. **Sound.** Ambience per place + music bed + one SFX per action. `make_video synth --all --out stories/my-story/audio/synth` gives original SFX; CC0 sources are listed in the playbook. Note `license` and `source` for each file.
7. **Render and check.**
   ```bash
   make_video render stories/my-story/story.yaml -o out/my-story.mp4
   make_video qc out/my-story.mp4                      # also writes out/my-story.sheet.jpg: look at it
   ```
8. **Post it yourself.** The kit never posts. Check the platform's AI-label rules.

A complete worked example (characters, 15 prompts, 27-cut edit, 44 sound cues, sources) is in [`examples/shark-puffer/`](examples/shark-puffer/);
a small 3-shot config is in [`examples/manul-chick/`](examples/manul-chick/). Both are text only.

## Layouts
`format.platform`: `x` (140 s), `tiktok`, `reels`, `shorts` (non-X limits are unverified placeholders; edit `config/platforms.yaml`).
`format.mode`:
- `letterbox`: landscape strip centred on a black 9:16 canvas with fixed text above it.
- `fullframe`: the clip fills the canvas (cover crop); text on a translucent box near the top.

## Commands
`init`, `plan`, `lastframe`, `sheet`, `synth`, `render`, `qc`, `edl`, `edl-import`, `licenses`, `info`. Details: [`docs/pipeline.md`](docs/pipeline.md).

## Copyright and safety
Use your own clips and your own or CC0/licensed sounds. Never use footage, audio or text from other people's videos (reference videos are for study only).
Every audio file needs a license and source; avoid NC/ND, Content-ID-registered and YouTube-library tracks (reasons in the playbook).
Generated media is gitignored and must not be committed. Never put API keys in a story or in this repo.
Borrowed ideas are credited in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Docs
[`docs/playbook.md`](docs/playbook.md) (prompting, structure, rhythm, QC, sound, licensing) |
[`docs/sound.md`](docs/sound.md) (sound design in depth, CC0 sources) |
[`docs/pipeline.md`](docs/pipeline.md) (schema and commands) |
[`docs/platform-specs.md`](docs/platform-specs.md) |
[`docs/references.md`](docs/references.md)

License: MIT.

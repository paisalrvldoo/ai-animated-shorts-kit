---
name: ai-animated-shorts-kit
description: Plan, assemble and quality-check a vertical AI-animated short (9:16) for X, TikTok, Reels or Shorts from a story config. Use when the user wants an animated story video, a funny cartoon short, consistent characters across AI-generated clips, or to cut generated clips into a fast hard-cut edit with top text, SFX, ambience and music. Works with any agent and any video model; this kit plans prompts, QCs clips and assembles with ffmpeg.
---

# ai-animated-shorts-kit

A model-agnostic shell. **You** (the agent) generate images and clips with whatever tools you have
(Grok Imagine, Muse, Veo, Kling, Sora, Runway, ComfyUI, ...). **The kit** turns one config into
ready-to-paste prompts, then stitches the clips into a platform-ready vertical video and checks it.
The kit never calls a video API and needs no API key.

## Requirements
Python >= 3.10, `ffmpeg` + `ffprobe` (with `libx264`, `drawtext`), `pip install -e .` (installs `make_video`).
Check: `make_video --version && ffmpeg -version`.

## Workflow

Read `docs/playbook.md` once before step 2: it has the prompting rules, the 60 s structure, the glitch checklist and the sound recipe.

1. **Scaffold.** `make_video init <name>` creates `stories/<name>/` with `story.yaml`, `characters/hero.yaml`, `clips/`, `audio/`, `keyframes/`.
   A full worked example is `examples/shark-puffer/` (copy its shape). Never invent clip files; they come from step 4.
2. **Write the config** (`templates/story.template.yaml`, `templates/character.template.yaml`):
   - `style`: one line, any visual style (required). Put squash-and-stretch wording in `motion_style`.
   - one `characters/<id>.yaml` per character: visual fields + `anchors` + `negative`. State "exactly one face".
   - `format.platform` (`x|tiktok|reels|shorts`), `format.mode` (`letterbox` or `fullframe`), `top_text` (0-2 lines).
   - `shots[]`: `id`, `clip` path, `visual`, `location`, `camera` (default: "locked static camera, no camera movement"), `lighting`, `motion`
     (anticipation -> action -> impact -> reaction -> recovery), `continuity`. One gag per shot, a new place or action each time.
     Add 3-4 reaction close-up shots (`r1`...). Plan for ~11 story shots + 4 reactions for a 60 s short.
3. **Plan.** `make_video plan stories/<name>/story.yaml` prints image prompts, video prompts and start-frame instructions per shot
   (`--format json` to read it programmatically).
4. **Generate with your own tools.**
   - One reference image per character (single view), then one keyframe per shot (`image_prompt`), then one clip per shot (`video_prompt`).
     Generate 6 s; you will use the best 2-3 s. Save to the shot's `clip:` path.
   - Continuation: `make_video lastframe <prev clip> -o frames/<id>_start.png`.
5. **Glitch QC every clip.** `make_video sheet <clip>`; look at the sheet (checklist in the playbook): one face per character, limbs, morphing,
   camera drift, prop continuity. Regenerate bad shots; note the good time range for each clip.
6. **Edit.** Add `edit:` to `story.yaml`: pieces `{shot, in, out, env, sfx[]}` of about 2 s, alternating action and reaction.
   Hard cuts, not crossfades. (No `edit:` = whole clips with `transition`.)
7. **Sound.** `audio:` with `ambience` per environment, `music` bed (fade in/out, ducking), one SFX per visible action on the contact frame.
   `make_video synth --all --out audio/synth` makes original SFX; otherwise CC0 files. Every file needs `license` + `source`. No silent gaps.
   Use `audio.loudnorm: true`, `clip_target_lufs: -20`, default high-pass 70 Hz.
8. **Render.** `make_video render stories/<name>/story.yaml -o out/<name>.mp4` (`--dry-run` first if unsure). Writes the master,
   `<name>_720w.mp4` (the one for chat apps) and `<name>.credits.md`.
9. **QC the result.** `make_video qc out/<name>.mp4` must say `QC PASS`; read the warnings (silent gap, quiet audio, clipping). LOOK at `out/<name>.sheet.jpg`.
10. **Deliver.** Share the output paths and the credits. Posting is the user's call: never post or upload for them without explicit approval of the exact file and text.

## Rules
- Do not use footage, audio or text from other people's videos. Reference videos are for study only.
- Every audio file needs `license` + `source`. No NC/ND licenses, no Content-ID-registered tracks, no YouTube Audio Library for X/TikTok. `make_video licenses <story>` lists them.
- Never put API keys or tokens in configs, prompts or logs.
- Generated media (`*.mp4`, `*.wav`, `*.png` ...) is gitignored; do not commit it.
- Do not create a GitHub repo, push or post unless the user explicitly asks.
- Be honest in reports: say which model made the clips, and do not claim a tool was tested if it was not.

## Reference
- Commands: `init`, `plan`, `lastframe`, `sheet`, `synth`, `render`, `qc`, `edl`, `edl-import`, `licenses`, `info` (`make_video <cmd> -h`).
- Config schema and filter details: `docs/pipeline.md`. Platform specs: `docs/platform-specs.md`. Method: `docs/playbook.md`.
- Example: `examples/shark-puffer/` (text only).
- Focused sub-skills: `skills/story-planning`, `skills/clip-generation`, `skills/audio-design`, `skills/render-qc`.

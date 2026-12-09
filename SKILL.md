---
name: ai-animated-shorts-kit
description: Plan, assemble and quality-check a vertical AI-animated short (9:16) for X, TikTok, Reels or Shorts from a story config. Use when the user wants an animated story video, a cartoon short, consistent characters across AI-generated clips, or to stitch generated clips with transitions, top text, SFX and music. Works with any video model; this kit only plans prompts and assembles clips with ffmpeg.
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

1. **Scaffold.** `make_video init <name>` creates `stories/<name>/` with `story.yaml`,
   `characters/hero.yaml`, `clips/`, `audio/`, `keyframes/`. Never invent clip files; they come from step 4.
2. **Write the config** (see `templates/story.template.yaml`, `templates/character.template.yaml`):
   - `style`: one line, any visual style (required).
   - one `characters/<id>.yaml` per character: `species` + visual fields + `anchors` (facts repeated in every shot) + `negative`.
   - `format.platform` (`x|tiktok|reels|shorts`) and `format.mode` (`letterbox` = landscape strip with black bars and 1-2 line top text, `fullframe` = clip fills the frame).
   - `shots[]`: `id`, `clip` path, `visual`, optional `location`, `camera`, `lighting`, `motion`, `continuity` (`keyframe` | `last_frame_of_prev`), optional `sfx[]`.
   - Keep total length under the platform limit (X: 140 s). Aim for short shots (3-6 s) with a new location or action each.
   - Funny/cartoon motion and sound guidance: `docs/playbook.md`.
3. **Plan.** `make_video plan stories/<name>/story.yaml` prints, per shot, an image prompt, a video prompt, and the
   start-frame instruction. Use `--format json` to read it programmatically, `--write plan.md` to save it.
4. **Generate with your own tools.**
   - First make one reference image per character (use the character description from the plan), then one keyframe per shot
     (`image_prompt`). Keep the same reference attached to every call so characters stay consistent.
   - Then one clip per shot (`video_prompt`) with image-to-video or reference-to-video. Save each to the shot's `clip:` path (mp4, any size/fps; 16:9 for letterbox).
   - For `continuity: last_frame_of_prev`: `make_video lastframe <prev clip> -o frames/<id>_start.png` and use that PNG as the start frame.
   - Provide audio (optional): SFX, character noises, ambience, music. Only use sounds you generated, recorded, or that are CC0/licensed; record `license` and `source` for every file in the config.
5. **Render.** `make_video render stories/<name>/story.yaml -o out/<name>.mp4`
   (add `--dry-run` to see the ffmpeg command first). Writes the master, a 720-wide compact copy
   (`<name>_720w.mp4`, the one to try if a chat app or device cannot open the master), and `<name>.credits.md` when audio is used.
6. **QC.** `make_video qc out/<name>.mp4`: codec/profile, resolution, length vs platform limit, audio, loudness,
   faststart, plus a contact sheet `out/<name>.sheet.jpg`. LOOK at the sheet; fix and re-render if text is clipped or a shot is wrong.
   Quiet clips: set `audio.loudnorm: true`.
7. **Deliver.** Share the output path(s). Posting is the user's call: never post or upload on their behalf without explicit approval of the exact file and text.

## Rules
- Do not use footage, audio or text from other people's videos. Reference videos are for study only.
- Every audio file needs `license` + `source`. No non-commercial licenses for public posts. `make_video licenses <story>` lists them.
- Never put API keys or tokens in configs, prompts or logs.
- Generated media (`*.mp4`, `*.wav`, `*.png` ...) is gitignored; do not commit it.
- Do not create a GitHub repo or push unless the user explicitly asks.

## Reference
- Commands: `init`, `plan`, `render`, `qc`, `lastframe`, `licenses`, `info` (`make_video <cmd> -h`).
- Config schema and filter details: `docs/pipeline.md`. Platform specs: `docs/platform-specs.md`.
- Focused sub-skills: `skills/story-planning`, `skills/clip-generation`, `skills/audio-design`, `skills/render-qc`.

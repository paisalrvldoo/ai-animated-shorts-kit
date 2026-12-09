---
name: clip-generation
description: Generate keyframes and video clips for each shot with whichever image/video model the agent has, using prompts from `make_video plan`. Keeps characters consistent and saves files where story.yaml expects them.
---

# Clip generation (model-agnostic)

1. `make_video plan <story.yaml> --format json` and read `characters`, then each shot's `image_prompt` / `video_prompt`.
2. Character reference: generate one clean reference image per character from the character description; keep it attached to every later call.
3. Keyframe per shot from `image_prompt` (landscape 16:9 for letterbox; native 9:16 for fullframe). Check against the reference; regenerate if the look drifts.
4. Clip per shot from `video_prompt` with image-to-video or reference-to-video. Prefer 4-8 s clips. Save to the shot's `clip:` path.
5. Continuation shots: `make_video lastframe <previous clip> -o frames/<id>_start.png`, use it as the start frame.
6. Check each clip before moving on (frame grab or contact sheet). Re-generate bad shots individually; the kit re-renders in seconds.
7. Provider quirks (aspect ratio, max length, audio on/off) are your tool's concern: note them in `docs/playbook.md`, not in code.

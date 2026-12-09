---
name: story-planning
description: Turn a story idea into a story.yaml and character files for ai-animated-shorts-kit, with consistent characters, varied locations and short shots. Use before generating any clips.
---

# Story planning

1. Ask (or decide) only what is missing: style, characters, total length (<= platform max), platform (`make_video info`), `letterbox` or `fullframe`, top text (1-2 lines).
2. Scaffold: `make_video init <name>`.
3. Characters: one file each. Put everything that must not drift into visual fields and `anchors`
   (colors, proportions, unique mark, accessory). Put behaviour/voice notes in `personality` / `voice` (not used in image prompts).
4. Shot list: 3-6 s each, a clear beat per shot (setup, escalation, gag, payoff, button). Change location or action every shot.
   `continuity: last_frame_of_prev` for direct continuation, `keyframe` for a new setup.
5. Validate without clips: `make_video plan stories/<name>/story.yaml`.
6. See `docs/playbook.md` for motion and sound ideas.

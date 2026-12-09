---
name: story-planning
description: Turn a story idea into a story.yaml and character files for ai-animated-shorts-kit, with consistent characters, varied locations and short shots. Use before generating any clips.
---

# Story planning

1. Ask (or decide) only what is missing: style, characters, total length (<= platform max), platform (`make_video info`), `letterbox` or `fullframe`, top text (1-2 lines).
2. Scaffold: `make_video init <name>`.
3. Characters: one file each. Put everything that must not drift into visual fields and `anchors`
   (colors, proportions, unique mark, accessory). Put behaviour/voice notes in `personality` / `voice` (not used in image prompts).
4. Shot list: 6 s generations, one gag per shot (setup, escalation, gag, payoff, loop). Change location or action every shot.
   About 11 story shots + 3-4 reaction close-ups for 60 s. Camera defaults to "locked static camera, no camera movement".
   Write `motion` as anticipation -> action -> impact -> reaction -> recovery. `continuity: last_frame_of_prev` for direct continuation, `keyframe` for a new setup.
5. Validate without clips: `make_video plan stories/<name>/story.yaml`.
6. After the clips exist, add the `edit:` hard-cut list (about 2 s per cut, alternating action and reaction).
7. See `docs/playbook.md` for structure, motion and sound; `examples/shark-puffer/` for a full example.

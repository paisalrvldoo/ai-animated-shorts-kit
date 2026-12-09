---
name: audio-design
description: Add layered sound to a story: per-shot SFX and character noises with timestamps, ambience tracks, and a music bed with fades and ducking, each file with license and source. Use after clips exist.
---

# Audio design

Layers (all optional):
- Clip audio: whatever the video model produced (`audio.clip_audio_volume`, 0 to mute).
- `shots[].sfx[]`: `{file, at, volume, kind, license, source, fade_in, fade_out}`; `at` = seconds from the **start of that shot** on the final timeline.
  `kind`: `sfx | voice | ambience | other`. Use `voice` for wordless character noises.
- `audio.tracks[]`: same fields, `at` measured from the video start (ambience, voice-over).
- `audio.music`: one looping bed with `fade_in`, `fade_out`, `volume`, and `ducking` (`under: sfx|all`) so it dips while SFX play.
- `audio.loudnorm: true` normalises the final mix near -16 LUFS.

Rules: only use files you made, generated, or that are CC0/commercially licensed. Fill `license` and `source` for every file
(`make_video licenses <story>` prints the table; render writes `<out>.credits.md`). Place SFX on the visual hit (the frame of the bonk), not at shot start.

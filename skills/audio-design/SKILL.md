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
- `audio.ambience`: named loops (`uw`, `beach`, `city`...) that a cut or shot selects with `env:`; keep them about -20 dB so there is never silence.
- `edit[].sfx[]`: with a hard-cut `edit:` list, SFX go on the cuts (`at` = seconds from the cut start), with `volume_db` (e.g. -4 hit, -14 sparkle).
- `audio.clip_target_lufs: -20` evens out the clips' own audio; `audio.highpass_hz: 70` (default) removes rumble.
- `audio.loudnorm: true` two-pass normalises the final mix to -16 LUFS, true peak -1.5 dBTP (defaults; change with `audio.loudnorm_target_lufs` and
  `audio.loudnorm_true_peak_db`, e.g. -14 and -1 for X).
- Decide the style first: cartoon (boing, slide whistle, squeaks) or realistic animal (roars, grunts, heavy thuds). Realistic style: 8-10 animal voices per minute,
  impact on every contact, reaction voice right after. Never silent. Details: `docs/sound.md`.
- `make_video synth --all --out audio/synth` writes original slide whistle, whoosh, boing, sparkle, pop, bonk (CC0, seeded).

Rules: only use files you made, generated, or that are CC0/commercially licensed. Fill `license` and `source` for every file
(`make_video licenses <story>` prints the table; render writes `<out>.credits.md`). Place SFX on the visual hit (the frame of the bonk), not at shot start.
Avoid NC/ND licenses, Content-ID-registered tracks and the YouTube Audio Library for X/TikTok. See `docs/playbook.md` section 7-8 and `examples/shark-puffer/sources.md`.

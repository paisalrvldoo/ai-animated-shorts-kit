---
name: render-qc
description: Render a story into the final vertical video and verify it (codec, size, length vs platform limit, audio, loudness, contact sheet). Use when clips exist and the user wants the finished file.
---

# Render and QC

0. Every source clip should have passed `make_video sheet <clip>` first (faces, limbs, morphing, drift).
1. `make_video render <story.yaml> -o out/<name>.mp4` (try `--dry-run` first if unsure).
2. Outputs: master (H.264 Main, yuv420p, AAC 128k, +faststart), `<name>_720w.mp4` compact copy, `<name>.credits.md` if audio is used.
3. `make_video qc out/<name>.mp4`: must print `QC PASS`; read warnings (silent gap, quiet audio, near-clipping peak, no faststart).
   Target about -16 LUFS and no silence.
4. Open `out/<name>.sheet.jpg`: text readable and not clipped, strip centered, transitions look right, no wrong shot.
5. If a chat app cannot open the master, send the `_720w` file.
6. Report path, size, duration, resolution. Do not post anywhere without explicit user approval.

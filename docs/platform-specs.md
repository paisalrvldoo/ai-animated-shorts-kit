# Platform specs

Defaults live in `config/platforms.yaml`. Platforms change limits often; **verify before you rely on them** and edit the file.

| platform | canvas | fps | max length in the kit | status |
|---|---|---|---|---|
| x | 1080x1920 | 24 | 140 s (regular accounts) | length checked on X's help pages when this was written |
| tiktok | 1080x1920 | 30 | 180 s | **unverified** placeholder: check the app |
| reels | 1080x1920 | 30 | 90 s | **unverified** placeholder |
| shorts | 1080x1920 | 30 | 180 s | **unverified** placeholder |

Encoding written by `render`: H.264 Main, yuv420p, AAC 128 kbps 48 kHz stereo, `+faststart`, CRF 20 (configurable).
A second file `<name>_720w.mp4` (720x1280, about 2.5 Mbps, Main profile) is written for chat apps and as the safe fallback:
a 12 MB 1080p master did not open on one chat app while a 720-wide copy did.

Loudness: -16 LUFS integrated with true peak -1.5 dBTP when `audio.loudnorm: true` (a common target for social video; the platforms re-normalise anyway).

Layouts (`format.mode`)
- `letterbox`: landscape strip centred on the 9:16 canvas, 1-2 lines of fixed text above it. X geometry: 1080x608 strip at y=656, text at y=540, size 46.
- `fullframe`: the clip covers the canvas (crop); text on a translucent box near the top.

Add your own platform in `config/platforms.yaml` (see the commented `my_custom` example).

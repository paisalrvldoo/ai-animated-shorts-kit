# Pipeline

```
story.yaml + characters/*.yaml
   │  make_video plan        -> image prompt + video prompt per shot (+ start-frame instructions)
   ▼
[you / your agent]           -> keyframes -> clips (any video model) -> clips/*.mp4, audio/*
   │  make_video render
   ▼
 per clip: trim -> fps -> scale (contain|cover) -> xfade chain -> pad to canvas -> drawtext
 audio:    clip audio (or silence) -> acrossfade chain
           + sfx/voice/ambience (adelay to absolute time)
           + music bed (loop, trim, fades, sidechain duck under sfx) -> amix -> [loudnorm] -> alimiter
   │  make_video qc          -> checks + contact sheet
   ▼
out/<name>.mp4  out/<name>_720w.mp4  out/<name>.credits.md
```

## Timeline
With transition duration `T`, clip `k` starts at `start_k = Σ_{j<k} D_j − k·T`; total = `Σ D − (n−1)·T`.
A middle clip must be longer than `2T`, an end clip longer than `T`. SFX `at` is relative to its shot's `start_k`.

## story.yaml keys
| key | notes |
|---|---|
| `style` | required, one line, any style |
| `motion_style`, `negative` | added to every video prompt / avoid list |
| `format.platform` / `format.mode` | see `make_video info`; `letterbox` or `fullframe` |
| `layout` | overrides: `canvas`, `strip` (`aspect`, `y`, `fit: contain|cover`), `text` (`font`, `size`, `color`, `y: auto|px`, `border_width`, `box`) |
| `top_text` / `top_text_preset` | 1-2 lines; one of the two |
| `output` | `max_seconds` (platform default), `fps`, `crf`, `compact_variant`, `compact_width`, `compact_bitrate`, `end_fade` |
| `transition` | `name` (ffmpeg xfade: fade, fadeblack, dissolve, wipeleft, slideleft, circleopen, ...), `duration` 0.1-3 |
| `characters` | ids resolved from `<story>/characters/` then `<repo>/characters/` |
| `audio` | `clip_audio_volume`, `loudnorm`, `music{file,license,source,volume,fade_in,fade_out,ducking}`, `tracks[]` |
| `shots[]` | `id, clip, visual, characters, location, camera, lighting, motion, seconds (trim), continuity, keyframe, sfx[]` |

Audio entry: `{file, at, volume, kind, license, source, fade_in, fade_out}`; `license` and `source` are mandatory.
Ducking: `{enabled, under: sfx|all, threshold, ratio, attack, release}` (ffmpeg `sidechaincompress`).

## Fonts
`layout.text.font` is a font name searched in system font folders or a path to a `.ttf`. Default `DejaVuSans-Bold`.
DejaVu draws no emoji; use a font that has them or keep the line text-only.

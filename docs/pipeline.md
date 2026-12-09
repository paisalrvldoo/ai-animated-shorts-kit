# Pipeline

```
story.yaml + characters/*.yaml
   │  make_video plan        -> image prompt + video prompt per shot (+ start-frame instructions)
   ▼
[you / your agent]           -> reference images -> keyframes -> clips (any video model) -> clips/*.mp4
   │  make_video sheet       -> contact sheet per clip: glitch QC BEFORE editing
   │  make_video synth       -> original SFX (optional)       audio/* from CC0 sources (optional)
   │  make_video render
   ▼
 video : per cut (trim in/out) -> fps -> scale (contain|cover) -> concat (hard cut)  or  xfade chain -> pad to canvas -> drawtext
 audio : clip audio (or silence) -> per-cut gain / target LUFS -> 10-15 ms de-click fades
         + ambience (looped, one run per environment) + sfx/voice (adelay to absolute time)
         + music bed (loop, trim, fades, sidechain duck under sfx)
         -> amix -> high-pass 70 Hz -> loudnorm (two passes) -> alimiter
   │  make_video qc          -> checks + final contact sheet
   ▼
out/<name>.mp4  out/<name>_720w.mp4  out/<name>.credits.md
```

## Two ways to assemble

**1. Whole clips with transitions** (default without `edit:`): every shot is one clip (optionally trimmed with `seconds`), joined with an
ffmpeg `xfade`/`acrossfade` of length `T`. Clip `k` starts at `start_k = Σ_{j<k} D_j − k·T`; total = `Σ D − (n−1)·T`.
A middle clip must be longer than `2T`, an end clip longer than `T`. Shot `sfx[].at` is relative to its shot's start.

**2. Hard-cut edit list** (when `edit:` is present, `transition` becomes `cut`): you pick pieces of the generated clips, in order. This is how short funny
videos get their rhythm (about 2 s per cut; see `docs/playbook.md`). Rules:
- each entry: `shot` (a declared shot id), `in`, `out` (seconds inside that clip, `out - in >= 0.2`), optional `env`, `gain_db`, `sfx[]`;
- the same shot can appear many times with different ranges;
- shot-level `sfx` is not allowed with `edit:`; put sounds on the cuts (`at` = seconds from the start of that cut);
- the output length is the sum of the pieces; a clip without an audio track is replaced by silence of the right length.

```yaml
edit:
  - { shot: n01, in: 0.4, out: 2.6, env: uw, sfx: [ { file: audio/synth/boing.wav, at: 0.2, volume_db: -12, license: "CC0", source: "make_video synth" } ] }
  - { shot: r4,  in: 0.0, out: 1.8, env: uw }
  - { shot: n01, in: 3.0, out: 5.0, env: uw, gain_db: 2 }
```
`make_video edl story.yaml -o edl.json` writes the resolved list with output start times; `make_video edl-import edl.json -o edit.yaml` turns a JSON cut list
(`{"cuts":[{"clip","src_in","src_out","out_start","env"?,"gain_db"?}],"total"}`) into an `edit:` block you can paste.

## story.yaml keys
| key | notes |
|---|---|
| `style` | required, one line, any style |
| `motion_style`, `negative` | added to every video prompt / avoid list |
| `format.platform` / `format.mode` | see `make_video info`; `letterbox` or `fullframe` |
| `layout` | overrides: `canvas`, `strip` (`aspect`, `y`, `fit: contain|cover`), `text` (`font`, `size`, `color`, `y: auto|px`, `border_width`, `box`) |
| `top_text` / `top_text_preset` | 0-2 lines; one of the two |
| `output` | `max_seconds` (platform default), `fps`, `crf`, `compact_variant`, `compact_width`, `compact_bitrate`, `end_fade` |
| `transition` | `name`: `cut` or any ffmpeg xfade name (fade, fadeblack, dissolve, wipeleft, slideleft, circleopen, ...), `duration` 0.1-3. Defaults to `cut` when `edit:` exists |
| `characters` | ids resolved from `<story>/characters/` then `<repo>/characters/` |
| `audio` | see below |
| `edit[]` | hard-cut list: `shot, in, out, env, gain_db, sfx[]` |
| `shots[]` | `id, clip, visual, characters, location, camera, lighting, motion, seconds (trim), continuity, keyframe, sfx[]` |

## audio keys
| key | default | notes |
|---|---|---|
| `clip_audio_volume` | 1.0 | audio that came with the generated clips; 0 mutes it |
| `clip_target_lufs` | off | measure each cut and gain it to this loudness before mixing (e.g. -20); `gain_db` on a cut is added on top |
| `highpass_hz` | 70 | high-pass on the final mix; 0 turns it off |
| `loudnorm` | false | final two-pass loudnorm, then a limiter |
| `loudnorm_target_lufs` | -16 | integrated target for `loudnorm` (-36 to -5); about -14 for X |
| `loudnorm_true_peak_db` | -1.5 | true-peak ceiling (-9 to 0); keep at or below -1 |
| `music` | none | `{file, license, source, volume or volume_db, fade_in, fade_out, ducking{enabled, under: sfx|all, threshold, ratio, attack, release}}` |
| `ambience` | none | `{name: {file, volume or volume_db, license, source}}`; a cut or shot selects it with `env:`; neighbouring cuts with the same `env` share one continuous loop |
| `tracks[]` | none | free layers on the global timeline: `{file, at, volume, kind, license, source, fade_in, fade_out}` |
| any entry | | `volume` is linear (1.0 = unchanged); `volume_db` is the same in dB (use one) |

Every audio file needs `license` and `source`; `make_video licenses story.yaml` prints them and `render` writes `<out>.credits.md`.

## Commands
| command | what |
|---|---|
| `init <name>` | scaffold `stories/<name>/` from the templates |
| `plan <story> [--format md|json] [--write file]` | prompts, shot list, edit summary; works before any clip exists |
| `lastframe <clip> -o frame.png` | last frame of a clip, to seed the next shot |
| `sheet <clip> [-o sheet.jpg] [--every 0.5] [--cols N] [--width px] [--jump-threshold x] [--no-labels]` | glitch-QC contact sheet of one clip; prints times where the picture jumps |
| `synth [names…\|--all] --out dir [--seed n]` | original SFX: slide_up, slide_down, whoosh, boing, sparkle, pop, bonk (seeded; CC0) |
| `render <story> -o out.mp4 [--dry-run] [--no-compact] [--keep-work] [--max-seconds n]` | assemble |
| `qc <video> [--no-loudness] [--no-sheet] [--frames n]` | codec, size, length vs platform, loudness, silent gaps, faststart, contact sheet |
| `edl <story> [-o edl.json]` / `edl-import <edl.json> [-o edit.yaml]` | export / import the cut list |
| `licenses <story>` | every audio file with license and source |
| `info` | platform presets, modes, top-text presets |

## Layout notes
`letterbox` (reference look): 1080x1920 canvas, the clip as a landscape strip (1080x608 on X) at y=656, one or two lines of fixed text
(size 46) ending just above it. `fullframe`: the clip is cropped to cover the canvas, text on a translucent box near the top.
`top_text: []` renders no text at all.

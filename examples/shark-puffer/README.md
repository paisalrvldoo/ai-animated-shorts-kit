# Worked example: Baby Shark vs Pufferfish (~58 s)

A complete, text-only example of the whole method: characters, a 15-shot generation list with prompts, a 27-cut hard-cut edit list,
and a 44-cue sound plan with licenses. **No media is committed**; you generate the clips, and fetch or synthesise the audio.

| file | what it is |
|---|---|
| `characters/bimo.yaml`, `oyen.yaml`, `capit.yaml` | identity anchors: repeated word for word in every prompt, one face per character |
| `story.yaml` | style, 11 story shots (`n01`-`n11`) + 4 reaction close-ups (`r1`-`r4`), the `edit:` list, the `audio:` section |
| `edl.json` | the same cut list as plain JSON (`make_video edl` writes this format; `edl-import` reads it) |
| `sfx_cues.md` | every sound with its time, what it hits, file and level (generated from `story.yaml`) |
| `sources.md` | where each CC0 audio file comes from; what is generated locally; what was avoided and why |

## The story in 12 beats
Bimo (blue baby shark) pops out of the sand with a pearl; Oyen (grumpy orange pufferfish) wants it. Tug of war on the reef, a kelp slingshot,
Oyen inflates to hide the pearl, the pearl falls into a crab hole, Capit the crab steals it, Bimo flattens against a cave wall,
Oyen trampolines on a neon jellyfish and lands on Bimo, Capit gives the pearl to a giant clam, the clam opens on three pearls, everyone shares,
Oyen almost smiles. The last shot rhymes with the first so the video loops.

## Run it
```bash
make_video plan   examples/shark-puffer/story.yaml                       # 15 prompts (image + video) per shot
# 1. one reference image per character (exactly one face each), then one keyframe per shot
# 2. one 6 s clip per shot with ANY image-to-video model, save as examples/shark-puffer/clips/n01.mp4 ... r4.mp4
make_video sheet  examples/shark-puffer/clips/n01.mp4                    # QC every clip before the edit (a frame per 0.5 s)
make_video synth  --all --out examples/shark-puffer/audio/synth          # original slide whistle / whoosh / boing / sparkle
# 3. download the CC0 files from sources.md into examples/shark-puffer/audio/cc0/
make_video render examples/shark-puffer/story.yaml -o out/shark-puffer.mp4
make_video qc     out/shark-puffer.mp4
```
You do not need to match the cuts exactly. Your clips will differ: open each sheet, pick the best 2-3 s of every clip and edit the `in`/`out` times.

## Why it is built this way
- 11 + 4 clips of 6 s become 27 cuts of about 2.2 s: fast cuts alternating action and reaction keep the pace without extra generations.
- Static, locked camera in every prompt: the humor comes from the character animation, and camera moves are where models drift and morph.
- One gag per shot, with the sequence anticipation -> action -> impact -> reaction -> recovery written in `motion`.
- Sound is three layers (ambience, music, SFX on the hit), nothing is silent, the master is high-passed and loudness-normalised.

## Honesty note
The cut list and cue list were adapted from a short that was assembled by hand with clips from one video model. They are a starting point,
not a promise that any model reproduces this story. Nothing here was run end to end against every model.

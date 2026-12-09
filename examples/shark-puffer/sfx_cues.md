# SFX cue list: Baby Shark vs Pufferfish

44 cues over 58.1 s, about 7.6 per 10 s. Rule: one sound per action, placed on the frame of contact, never before the visual.
Times are on the final timeline (cut start + offset). They are generated from `story.yaml`; edit there.

Layers under these cues: ambience loop per environment (`uw` bubbles, `beach` water, -20 dB), music bed (-11 dB, 0.2 s in, 1.2 s out, ducked under SFX),
clip audio from the video model (normalised to -20 LUFS per cut). Master: high-pass 70 Hz, two-pass loudnorm to -16 LUFS, true peak -1.5 dBTP.

| # | time | cut | what happens | sound | file | dB |
|---|---|---|---|---|---|---|
| 1 |  0.15 s | n01 cut 0 | Bimo pops out of the sand | plop | `audio/cc0/plop_01.ogg` | -4 |
| 2 |  1.20 s | n01 cut 0 | pearl glint | sparkle | `audio/synth/sparkle.wav` | -14 |
| 3 |  2.30 s | r4 cut 1 | eyes widen | boing | `audio/synth/boing.wav` | -12 |
| 4 |  4.60 s | n01 cut 2 | Oyen's sulky squeak | squeak2 | `audio/cc0/squeak2.ogg` | -10 |
| 5 |  6.05 s | r1 cut 3 | giggle bubbles | bub | `audio/cc0/bubbles-single1.wav` | -10 |
| 6 |  8.55 s | n02 cut 4 | Oyen lunges | whoosh | `audio/synth/whoosh.wav` | -8 |
| 7 |  9.50 s | n02 cut 4 | pearl yanked away | spring | `audio/cc0/spring_04.ogg` | -8 |
| 8 | 10.90 s | n02 cut 5 | pearl ping-pong | spring2 | `audio/cc0/spring_07.ogg` | -8 |
| 9 | 11.60 s | n02 cut 5 | pearl clutched, Oyen misses | hit | `audio/cc0/impactSoft_heavy_000.ogg` | -4 |
| 10 | 11.65 s | n02 cut 5 | squash on the hug | boing | `audio/synth/boing.wav` | -10 |
| 11 | 13.35 s | r2 cut 6 | Oyen's anger rises | slide_up | `audio/synth/slide_up.wav` | -14 |
| 12 | 16.30 s | n03 cut 7 | kelp wraps Bimo | wood | `audio/cc0/impactWood_heavy_001.ogg` | -8 |
| 13 | 16.35 s | n03 cut 7 | Bimo's squeak | squeak | `audio/cc0/squeak1.ogg` | -8 |
| 14 | 17.90 s | n03 cut 8 | strain | squeak2 | `audio/cc0/squeak2.ogg` | -8 |
| 15 | 18.50 s | n03 cut 8 | slingshot stretch | boing | `audio/synth/boing.wav` | -12 |
| 16 | 19.35 s | n03 cut 9 | snap loose | slide_down | `audio/synth/slide_down.wav` | -12 |
| 17 | 19.60 s | n03 cut 9 | Oyen flung away | whoosh | `audio/synth/whoosh.wav` | -8 |
| 18 | 21.00 s | n04 cut 10 | Oyen inflates | squeak | `audio/cc0/squeak1.ogg` | -8 |
| 19 | 22.80 s | n04 cut 10 | poke on the ball | hit2 | `audio/cc0/impactPunch_medium_000.ogg` | -6 |
| 20 | 23.90 s | n04 cut 11 | deflate-spin begins | whoosh | `audio/synth/whoosh.wav` | -6 |
| 21 | 24.45 s | n04 cut 11 | pffft spin-down | slide_down | `audio/synth/slide_down.wav` | -14 |
| 22 | 25.70 s | r3 cut 12 | shock beat | bub2 | `audio/cc0/bubbles-single2.wav` | -12 |
| 23 | 28.15 s | n05 cut 13 | tug of war, rope stretch | spring | `audio/cc0/spring_04.ogg` | -6 |
| 24 | 29.10 s | n05 cut 13 | rope snaps tight | spring2 | `audio/cc0/spring_07.ogg` | -6 |
| 25 | 30.70 s | n05 cut 14 | pearl pops loose | boing | `audio/synth/boing.wav` | -8 |
| 26 | 31.10 s | n05 cut 14 | both fall in the sand | hit | `audio/cc0/impactSoft_heavy_000.ogg` | -4 |
| 27 | 32.00 s | n06 cut 15 | crab skitters out | whoosh | `audio/synth/whoosh.wav` | -10 |
| 28 | 33.30 s | n06 cut 15 | pearl in the claw | sparkle | `audio/synth/sparkle.wav` | -14 |
| 29 | 34.30 s | n06 cut 16 | double take | slide_up | `audio/synth/slide_up.wav` | -12 |
| 30 | 36.50 s | n07 cut 17 | Bimo dashes | whoosh | `audio/synth/whoosh.wav` | -8 |
| 31 | 37.70 s | n07 cut 17 | wall impact | punch | `audio/cc0/impactPunch_heavy_001.ogg` | -4 |
| 32 | 38.60 s | n07 cut 18 | peel off, slide down | slide_down | `audio/synth/slide_down.wav` | -14 |
| 33 | 40.60 s | n08 cut 19 | trampoline bounce | boing | `audio/synth/boing.wav` | -8 |
| 34 | 41.40 s | n08 cut 19 | higher bounce | boing | `audio/synth/boing.wav` | -10 |
| 35 | 42.40 s | n08 cut 20 | bounce | boing | `audio/synth/boing.wav` | -8 |
| 36 | 44.40 s | n09 cut 21 | Oyen lands on Bimo | plop2 | `audio/cc0/plop_02.ogg` | -4 |
| 37 | 44.60 s | n09 cut 21 | thud | hit | `audio/cc0/impactSoft_heavy_000.ogg` | -8 |
| 38 | 45.00 s | n09 cut 21 | stars spin | sparkle | `audio/synth/sparkle.wav` | -12 |
| 39 | 46.70 s | n09 cut 22 | both slump | slide_down | `audio/synth/slide_down.wav` | -14 |
| 40 | 49.90 s | n10 cut 23 | clam clack | wood | `audio/cc0/impactWood_heavy_001.ogg` | -4 |
| 41 | 49.95 s | n10 cut 23 | Capit's double take | slide_up | `audio/synth/slide_up.wav` | -12 |
| 42 | 52.00 s | n11 cut 24 | clam opens | sparkle | `audio/synth/sparkle.wav` | -10 |
| 43 | 54.80 s | n11 cut 25 | Oyen's tiny smile | boing | `audio/synth/boing.wav` | -8 |
| 44 | 56.60 s | r1 cut 26 | final glint | sparkle | `audio/synth/sparkle.wav` | -12 |

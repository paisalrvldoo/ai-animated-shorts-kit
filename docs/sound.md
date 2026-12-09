# Sound design

How to make a short *sound* like a finished cartoon. Everything here is a rule of thumb from studying publicly posted animal-cartoon shorts
(study only; no audio or picture from them is in this repo) and from our own builds. Adapt it to your story and test by ear.

Related: [`playbook.md`](playbook.md) section 7 (short version), [`pipeline.md`](pipeline.md) (the `audio:` keys), [`examples/shark-puffer/sources.md`](../examples/shark-puffer/sources.md).

## 1. Pick a sound style first

Two styles work, and mixing them by accident is what makes a video sound cheap or "AI-made".

| | **Cartoon style** | **Realistic-animal style** |
|---|---|---|
| Voices | cute wordless gibberish, squeaks, giggles | real animal textures: roars, growls, grunts, meows, barks |
| Hits | boing, spring, slide whistle, pop, squeaky toy | heavy thud, crash, rumble, splash |
| Comedy comes from | exaggerated, bouncy effects | exaggerated *real* sounds: very loud roars, several animals roaring together, big blasts, sudden loud/quiet contrasts |
| Music | upbeat bed, almost always present | optional, low, in patches |

Rule: **boing vs roar is a style choice, not a quality choice.** Decide before you collect sounds. For a chase, a standoff or animals that are meant to feel real,
use the realistic column. For a slapstick gag with squash and stretch, use the cartoon column.

## 2. The ten rules

1. **No dead air.** Something is always sounding, even if it is only the ambience of the place. Use short dips (about -5 to -8 dB) as a breath before a payoff, never silence.
   `make_video qc` warns about silent gaps of 0.5 s or more.
2. **Animal voices lead the soundtrack** (when animals are the cast). Aim for **8-10 animal vocalizations per minute**, about one every 6 s.
   Use the voice of whoever is on screen: roar for a big cat or bear, grunt or squeal for a boar, small meow for a cub, bark or growl for wolves.
   Face-off and standoff moments are dense with voices; busy chase stretches give way to foley (wheels, water, impacts).
3. **Every physical contact gets an impact.** Put a thud, hit or crash on the contact frame, then the animal's reaction voice right after it (0 to 0.3 s later).
4. **Foley follows the terrain and the vehicle.** Wheel roll or rattle for a bike, water rush or splash for a river or wave, rumble for a log slide, crunch for snow and ice.
5. **Music is optional and low.** If you use it, keep it a light underscore about **10-14 dB under** the animal voices and impacts, in patches rather than one driving beat.
6. **Sound follows the action first, the cut second.** Put each sound on the frame where the action happens. A cut may land at the start of a new sound; that is normal.
7. **New shot, often a new sound, and often louder.** A new shot tends to bring a new roar, hit or splash. In studied shorts about half of the sound-level changes
   landed within about **0.2 s** of a cut, and roughly a third of cuts were followed by a jump of more than 3 dB. Use this on purpose: give the first moment of a new shot a sound.
8. **1 to 3 layers at a time**: voice (foreground), environment or foley, and impact on contact. Music texture underneath only in patches.
9. **Level evenly before mixing.** Normalise every clip's own audio (`audio.clip_target_lufs`) so one shot does not jump out, and high-pass the mix at 70 Hz to remove rumble.
10. **Master loud enough, but never over the top.** For **X**, aim for about **-14 LUFS integrated, true peak at or below -1 dBTP**. For other platforms -16 LUFS / -1.5 dBTP is a safe, slightly quieter choice.
    Do not let the true peak go above -1 dBTP (some viral shorts do, and it distorts after the platform re-encodes).

## 3. Layers and levels (starting points)

| layer | cartoon style | realistic-animal style |
|---|---|---|
| ambience / location bed | -20 dB, always on | -18 to -22 dB, always on |
| music | about -11 dB before ducking, ducks under SFX | optional, 10-14 dB under voices and impacts |
| voices | gibberish, squeaks | animal voices, the loudest element when a face is on screen roaring |
| SFX / impacts | one per action, on the contact frame, 3-6 dB above the music at the gag | heavy thud, crash, splash; add the reaction voice 0-0.3 s after |
| density | about 4 SFX per 10 s | about 8-10 animal voices per minute plus an impact per contact |

All levels are relative starting points on the sound file itself; check the result with `make_video qc`.

## 4. In `story.yaml`

```yaml
audio:
  loudnorm: true                     # two-pass loudness normalisation of the final mix
  loudnorm_target_lufs: -14          # default -16; -14 for X
  loudnorm_true_peak_db: -1          # default -1.5; never set above -1
  clip_target_lufs: -20              # even out each clip's own audio before mixing
  highpass_hz: 70
  ambience:
    forest: { file: audio/ambience.ogg, volume_db: -20, license: "CC0", source: "<page URL>" }
  music:                             # optional
    file: audio/bed.mp3
    license: "CC0"
    source: "<page URL>"
    volume_db: -14
    ducking: { enabled: true, under: sfx }
edit:
  - shot: n01
    in: 0.4
    out: 2.6
    env: forest
    sfx:
      - { file: audio/roar.ogg, at: 0.3, volume_db: -3, kind: voice, license: "CC0", source: "<page URL>" }
      - { file: audio/thud.ogg, at: 1.1, volume_db: -4, kind: sfx,   license: "CC0", source: "<page URL>" }
```

`at` is seconds from the start of that cut. `kind` is one of `sfx | voice | ambience | music | other`.

## 5. Asking the video model for native audio

Some image-to-video models produce sound with the clip. Whether writing a sound line into the prompt helps has **not been tested** here; try the same shot
with and without it and compare. A line to try (append to the visual prompt):

> Audio: realistic deep grunt and snort, heavy paw thuds on dirt, dust whoosh, no music, no speech.

Add the animal you need ("realistic tiger roar", "small squeaky meow"). Treat the model's audio as one layer; fill the gaps with library SFX.

## 6. Where to get sounds (checked 2026-12-09 on the source pages; check again before use)

### Verified CC0 (commercial use allowed, no credit required)
| need | source | license |
|---|---|---|
| bear growls | OpenGameArt, "Bear Growls" (AntumDeluge, from U.S. Fish & Wildlife Service): https://opengameart.org/content/bear-growls | CC0 |
| creature grunts, roars, cute mouth-made sounds | OpenGameArt, "80 CC0 creature SFX" (rubberduck): https://opengameart.org/content/80-cc0-creature-sfx | CC0 |
| impacts, hits, punches, wood | Kenney, "Impact Sounds": https://kenney.nl/assets/impact-sounds | CC0 |
| water, splash, slime | OpenGameArt, "40 CC0 water / splash / slime SFX" (rubberduck): https://opengameart.org/content/40-cc0-water-splash-slime-sfx | CC0 |
| misc hits, plops, springs | OpenGameArt, "100 CC0 SFX" (rubberduck): https://opengameart.org/content/100-cc0-sfx | CC0 |
| bubbles (underwater ambience and pops) | OpenGameArt, "Bubble Sound Effects" (BMacZero): https://opengameart.org/content/bubble-sound-effects | CC0 |
| squeaky toy (cartoon style) | OpenGameArt, "Squeak toy sounds" (bart): https://opengameart.org/content/squeak-toy-sounds | CC0 |
| light music underscore (optional) | Free Music Archive, "Happy Whistle Beatbox Rhythms" (John Bartmann): https://freemusicarchive.org/music/John_Bartmann/beachy-beatbox-ukulele-music/happy-whistle-beatbox-rhythms/ | CC0 |
| cartoon SFX (slide whistle, whoosh, boing, sparkle, pop, bonk) | `make_video synth --all --out audio/synth` (made on your machine, no third-party rights) | original, CC0 |

Self-made additions that are easy to synthesise: low rumble (filtered noise), heavy thud (low sine drop plus noise burst), ice crack (short noise bursts plus high clicks).
Your own native clip audio from the video model is yours too; say "own generation" in `source`.

### Not usable as-is (license caveats)
- **Freesound, tiger roar by videog: CC BY 4.0**, and a **login is required to download**. CC-BY needs a credit; do not treat it as CC0.
- **OpenGameArt, "Cat SFX": CC-BY 3.0**, so a credit is required. Excluded from the CC0 list above.
- **OpenGameArt, "animal-sounds" collection page**: the license differs per item; check every item.
- Pixabay tracks marked Content ID registered, YouTube Audio Library for use outside YouTube, CC BY-ND and NC tracks: see [`playbook.md`](playbook.md) section 8.

### Known gap
There is **no verified CC0 real tiger roar, boar grunt or wolf source yet.** Options: pitch-shift and layer the CC0 bear growls and creature roars down for a tiger or boar,
use native audio from the video model, or find and check another CC0 source.

## 7. Quick checklist
- [ ] style chosen: cartoon or realistic animal
- [ ] ambience under everything, no silent gap
- [ ] 8-10 animal voices per minute (realistic-animal style)
- [ ] impact on every contact, reaction voice right after
- [ ] sounds on the action frame, many near cuts, new shot often louder
- [ ] music low and optional
- [ ] master about -14 LUFS (X) or -16 LUFS, true peak at or below -1 dBTP
- [ ] every sound file has `license` + `source`; no CC-BY without credit, no ND/NC

# Where to get the audio for this example

Nothing in `audio/` is committed (it is gitignored). Put the files at the paths used in `story.yaml`. Every item below was CC0 or original work when checked on 2026-12-09; re-check each page before you use it.

## Music
- John Bartmann, "Happy Whistle Beatbox Rhythms", CC0 1.0 (the track page states CC0): https://freemusicarchive.org/music/John_Bartmann/beachy-beatbox-ukulele-music/happy-whistle-beatbox-rhythms/ -> `audio/cc0/music_happy_whistle.mp3`

## Ambience
- BMacZero, Bubble Sound Effects (CC0): https://opengameart.org/content/bubble-sound-effects -> `bubbles-loop1-amp.wav` (also `bubbles-single1.wav`, `bubbles-single2.wav`)
- rubberduck, 40 CC0 water / splash / slime SFX (CC0): https://opengameart.org/content/40-cc0-water-splash-slime-sfx -> `loop_water_02.ogg`

## SFX
- rubberduck, 100 CC0 SFX: https://opengameart.org/content/100-cc0-sfx -> `plop_01.ogg`, `plop_02.ogg`, `spring_04.ogg`, `spring_07.ogg`
- bart, Squeak toy sounds (CC0): https://opengameart.org/content/squeak-toy-sounds -> `squeak1.ogg`, `squeak2.ogg`
- Kenney, Impact Sounds (CC0): https://kenney.nl/assets/impact-sounds -> `impactSoft_heavy_000`, `impactPunch_medium_000`, `impactPunch_heavy_001`, `impactWood_heavy_001`
- Original, generated on your machine (no third-party rights): `make_video synth --all --out examples/shark-puffer/audio/synth` -> slide_up, slide_down, whoosh, boing, sparkle

Saved files go in `audio/cc0/` (flat, the names above, converted or not). Use `make_video licenses examples/shark-puffer/story.yaml` for the table the render also writes to `*.credits.md`.

## Not used on purpose
- Pixabay tracks marked Content ID registered, YouTube Audio Library (not meant for use outside YouTube), CC BY-ND / NC tracks, anything unclear. See `docs/playbook.md`.

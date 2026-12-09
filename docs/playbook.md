# Playbook: from idea to a funny animated short

Everything here is method, not a guarantee. The numbers come from analysing public reference shorts (study only, nothing reused),
from published prompt guides, and from one hand-built short. Test on your own model and change what does not work.

Contents: 1 Idea and structure, 2 Characters and consistency, 3 Prompting, 4 Generating, 5 Glitch QC, 6 Editing rhythm,
7 Sound design, 8 Licensing, 9 Platform specs, 10 Final checklist.

---

## 1. Idea and structure (60 s)

Funny shorts are a **collection of short gags with a recurring cast**, not a long plot. Keep one tiny want ("Oyen wants the pearl")
and escalate it.

| time | job | note |
|---|---|---|
| 0-3 s | **hook** | the most readable, charming frame first: a character looking at the camera, an object, a funny face. No title card, no slow intro. |
| 3-10 s | setup | who wants what; show the rule of the game once. |
| 10-50 s | 3-4 beats that escalate | each beat a new location and a bigger gag; add a re-hook around the middle (new place, new character, a bigger surprise). |
| 50-58 s | payoff | the biggest visual gag or the twist; hold it a beat. |
| last 2 s | loop | end on a frame that rhymes with the first shot, so replays feel seamless. No outro. |

Rules of thumb
- **One gag per shot.** Setup and punchline are separate shots, joined by the edit.
- **Change place or action every shot.** Repeating a background is what makes AI videos feel stuck.
- **The reaction is funnier than the gag.** Cut to a close-up of the face right after every hit and hold it for a beat.
- Start from a character with a clear, silly emotion (grumpy, clueless, greedy). Two or three characters are plenty; one shot needs at most two.
- Pick a style once (`style:`) and never mix "photorealistic" with "cartoon" in the same prompt.

## 2. Characters and consistency

- One file per character in `characters/<id>.yaml`. Fill the visual fields and the `anchors` list; `make_video plan` repeats them **word for word** in every prompt.
- Anchors that work: exact colors, proportions ("chubby round", "never slim"), one unique feature, the expression, and "exactly one face".
- Make **one reference image per character** (a single view, plain background), not a combined character sheet; sheets can come back as duplicated characters.
  Attach the same reference to every generation call if your tool supports it.
- Make a **keyframe still per shot first** (location + characters), check it, then animate it. It is cheaper to fix a still than a clip.
- Optional "style bible": one canonical key-art image of the world, attached as a style reference to every keyframe. (Idea from wind-comic, MIT; see `docs/references.md`.)
- Continuity: `continuity: last_frame_of_prev` + `make_video lastframe` seeds the next shot from the previous clip. Re-anchor with the reference every few shots,
  otherwise small drifts add up.

## 3. Prompting for motion

### Structure
`subject + action/motion + environment + camera + lighting + style`. `make_video plan` builds this from your `story.yaml`.
Write what **moves**, in what order, and what the **camera** does.

### Make it move: the action sequence
Plain "the shark swims" gives stiff results. Write the classic order in the shot's `motion:` field:

**anticipation** -> **extreme pose / action** -> **impact (squash)** -> **reaction (hold)** -> **recovery / secondary motion**

Example: "Oyen sucks in water (anticipation), puffs to double size, eyes bulge, holds still; Bimo pokes with one fin; Oyen deflates and spins like a top."

### Vocabulary models understand
squash and stretch, anticipation, follow-through, overlapping action, ease in/out, arcs, exaggeration, clear silhouette, secondary action,
smear, overshoot, double take, "hold the pose for a beat", "snap", "snappy cartoon timing".
Without squash and stretch everything looks rigid. Put it in `motion_style:` once so every prompt carries it.

### Camera
- **Locked, static camera** by default ("locked static camera, no camera movement"). Cartoon timing reads best on a still frame and models rarely drift.
- Allowed exceptions: a slow push-in on a reaction close-up; a very light tracking move on a chase. Avoid whip pans and handheld shake in prompts.
- Reaction shots: "locked static close-up".

### Look keywords (3D feature-film style, as an example)
"premium 3D animated feature film look, soft global illumination, subtle subsurface scattering, rich saturated colors, clean readable shapes,
shallow depth of field". For 2D, claymation, pixel art or anime swap this line in `style:`; nothing else changes.

### Avoid list (put in `negative:` and in character files)
"double faces, two faces, morphing, extra limbs, camera shake, camera drift, text, captions, watermark". The kit adds the common ones automatically.
**Exactly one face per character** is stated in the prompt (the kit does this) because models sometimes draw a second face on the back or belly.

### No text inside the video
Ask for no text. Real text is added by the kit (`top_text`), so it is always correct and never garbled.

## 4. Generating

- Generate **6 s** per shot and **use the best 2-3 s**. Models drift late in the clip; the best bit is usually the first half, or just after the action starts.
- Make 2 to 3 takes of a hard gag. A bad take costs less than a bad edit.
- Always generate the reaction close-ups too: 3-4 per short are enough, and you can reuse them with different time ranges.
- 16:9 for `letterbox` (strip in the middle with text above), native 9:16 for `fullframe`.
- Native audio (if your model has it): ask for "cute wordless gibberish, no words, no music". Treat it as one layer, not the final mix.
- Provider quirks (aspect ratios, max length, audio on/off, reference limits) change often. Write them down in your own notes; the kit does not depend on them.

## 5. Glitch QC (do this for EVERY clip before editing)

```bash
make_video sheet clips/n01.mp4        # contact sheet: one frame every 0.5 s, with timestamps; prints suspicious jumps
```
Open the sheet and tick:

- [ ] **Faces**: exactly one face per character, in every frame; no face on the back or belly.
- [ ] **Limbs and parts**: fins, legs, claws and eyes keep their count; nothing grows or fuses.
- [ ] **Identity**: colors and proportions match the reference; the marks (stripes, dots) stay.
- [ ] **Morphing**: shapes should not melt into the background or into each other; compare frames 0.5 s apart.
- [ ] **Camera**: a locked camera stays locked; no slow zoom, tilt or wobble.
- [ ] **Props**: the pearl (or other prop) is the same size and color; it does not duplicate.
- [ ] **Physics and gag read**: anticipation visible, impact lands, reaction readable.
- [ ] **Background**: no flicker, no extra characters, no text or logos.
- [ ] **Jump list** from the command: a listed time with a real visual jump means a glitch frame; cut around it.
- [ ] **Audio** (if the model made some): no stray speech, no music you did not want.

Reject and regenerate if a defect lasts more than a few frames inside the part you plan to use. If only the tail is bad, set the `out` before it.
After rendering, `make_video qc out/x.mp4` checks the final file and writes a contact sheet; look at it too (text clipped? wrong shot?).

## 6. Editing rhythm

- **Hard cuts**, not crossfades: crossfades make every cut feel soft and slow. Use `edit:` in `story.yaml` (transition becomes `cut`).
- Reference shorts cut about every **2 s** (25-30 cuts per minute). Aim for 2-2.5 s on average.
- **Alternate action and reaction**: wide action, close-up reaction, next action, ... 11 story shots + 4 reactions gave 27 cuts for a 58 s short.
- Cut on the impact or just after it; end a cut on the held pose, not on the recovery.
- Vary shot sizes: wide, medium, close-up. Do not put two near-identical frames next to each other (it reads as a mistake).
- Never use the first 0.2 s of a generated clip if it starts with a settling frame.
- Keep every cut at least 1.2 s so the eye can read it; extremely short cuts are for a deliberate rapid sequence.
- Build the list: `make_video edl story.yaml` writes the cut list as JSON; an existing JSON list can be imported with `make_video edl-import`.
- The kit fades each cut's audio by 10-15 ms to avoid clicks. That is inaudible but important.

## 7. Sound design (a short without sound design looks like a slideshow)

**Rule 1: never silent.** A hole of even 1 s in the audio feels broken; `make_video qc` warns when it finds one.
**Rule 2: layers.** Four layers, each its own volume:

| layer | what | level (relative to the dialogue/clip audio) |
|---|---|---|
| 1. ambience | continuous loop per environment (underwater bubbles, beach water, wind) | about -20 dB, always present |
| 2. music bed | one looping track, fade in 0.2 s, fade out 1.0-1.5 s | about -11 dB before ducking; roughly -22 LUFS on its own |
| 3. SFX | one sound per visible action, on the contact frame | SFX should sit 3-6 dB above the music at the gag (`-4` to `-14 dB` on the sound file) |
| 4. character voice | cute wordless gibberish, squeaks, giggles | from the model's native audio or a CC0 library |

SFX recipe (what makes a cartoon hit feel right)
- Each effect = **body** (weight) + **attack** (sync) + **tail or pitch slide** (character). Slide whistle up for a rise, down for a fall or deflation; boing for squash and stretch; plop for pops; thud or punch for impact; whoosh for fast moves.
- Put it on the **contact frame**, never before. Use a small dip in level before the punchline and give the punchline the clearest sound.
- 4 SFX per 10 s is a good density. The shark-puffer example has 44 cues for 58 s.
- Reaction shots get a soft sound (bubble, squeak, sparkle), not a heavy one.

Mix and master (all done by `render`)
- High-pass at **70 Hz** (removes the rumble that makes generated audio sound cheap). `audio.highpass_hz`.
- Bring every clip to the same loudness before mixing: `audio.clip_target_lufs: -20`.
- Ducking: the music dips under SFX (`ducking: {enabled: true, under: sfx}`).
- Final: **two-pass loudnorm to -16 LUFS, true peak -1.5 dBTP**, plus a limiter. `audio.loudnorm: true`.
- QC target: -18 to -14 LUFS integrated, no silence, true peak under -1 dBTP.
- Reference analysis: one popular animal short measured -18 LUFS, no silent gap, almost all energy above 80 Hz. A generated clip measured -28 LUFS with 6 s of silence and was the one that sounded wrong.

For the long version (cartoon style vs realistic-animal style, animal-voice density, sync with cuts, loudness for X, the verified CC0 source list and
license caveats) see **[`sound.md`](sound.md)**.

Original sounds without any license question: `make_video synth --all --out audio/synth` writes slide whistle up/down, whoosh, boing, sparkle, pop and bonk
(procedural synthesis, CC0). Seeded, so the output is repeatable.

## 8. Licensing rules

The kit makes you write `license` and `source` next to every audio file, prints them with `make_video licenses`, and writes `<out>.credits.md`.

| source | rule |
|---|---|
| Your own recording / generated by you / `make_video synth` | fine; say so in `source` |
| **CC0** (Kenney, OpenGameArt CC0 items, Freesound CC0, Free Music Archive CC0 tracks) | best choice: commercial use, no credit needed |
| CC-BY | allowed but you must credit title, author, source, license; keep credits.md and paste it into the post |
| **CC BY-ND / NC / NC-ND** | **do not use** (NC bans commercial use; ND bans changing it, and a video is a change) |
| Pixabay | free to use, but some tracks are **Content ID registered** and can be claimed automatically; avoid those |
| YouTube Audio Library | meant for YouTube; the platform itself says it cannot give legal advice outside YouTube. **Not for X or TikTok.** |
| Anything from someone else's video, a trending sound, a song | never |
| AI-generated music or voices | check the generator's terms (commercial use, and whether you may use it on other platforms) and write them in `license` |

Also: model outputs follow the terms of the tool that made them. Read them for commercial use and for disclosure (many platforms want an AI label).
Do not imitate a living artist's or studio's characters; make your own cast.
Sources checked on 2026-12-09 are listed in `examples/shark-puffer/sources.md`; licenses change, so check the page again before you rely on it.

## 9. Platform specs

See [`platform-specs.md`](platform-specs.md). Short version: 1080x1920, 24-30 fps, H.264 + AAC, `+faststart`; X allows 140 s for regular accounts
(the only limit verified). Always keep the `_720w` copy: it opens on chat apps and devices where the master does not.

## 10. Final checklist
- [ ] every clip passed `make_video sheet` (faces, limbs, morphing, camera)
- [ ] 2-2.5 s average cut, action/reaction alternating, loop at the end
- [ ] sound has ambience + music + SFX, no silent gap, `-16 LUFS`
- [ ] every audio file has license + source, no ND/NC/Content-ID/YouTube-library tracks
- [ ] `make_video qc` says `QC PASS`; contact sheet looks right
- [ ] file under the platform limit; AI label added if the platform asks for it
- [ ] you post it yourself (the kit never posts)

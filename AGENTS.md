# AGENTS.md

Instructions for any coding/creative agent (Grok, Muse, Claude Code, Antigravity, Codex, Cursor, ...) working in this repo.
Start with [`SKILL.md`](SKILL.md): it is the step-by-step workflow.

## What this repo is
A raw, model-agnostic template for making vertical AI-animated shorts. It contains **no finished content and no API
integrations**. The CLI (`make_video`) plans prompts and assembles clips you generate elsewhere.

## Setup
```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q          # tests build their own tiny dummy clips; needs ffmpeg
```

## Layout
```
SKILL.md  AGENTS.md  README.md  LICENSE  THIRD_PARTY_NOTICES.md
templates/   story.template.yaml, character.template.yaml (commented placeholders)
config/      platforms.yaml (x, tiktok, reels, shorts), top_text_presets.yaml
examples/    shark-puffer/ (full worked example: characters, shots, edit list, sound cues), manul-chick/ (small config); text only
stories/     your stories (gitignored except .gitkeep)
skills/      focused sub-skills (story-planning, clip-generation, audio-design, render-qc)
src/shorts/  config.py story.py prompts.py storyboard.py compose.py qc.py media.py sfx.py edl.py cli.py
tests/       pytest; generates dummy media with ffmpeg
docs/        playbook.md (method), sound.md (sound design), pipeline.md (schema, commands), platform-specs.md, references.md
```

## Rules
- Do not add video-model API code or keys. Provider-specific notes go in `docs/` as plain text.
- Do not commit media (mp4/wav/png/jpg ...). Tests must generate their own dummy media.
- Keep dependencies minimal (PyYAML only). Rendering is plain ffmpeg.
- Add a test for every behaviour change; run the suite before finishing.
- Copy code only from MIT/Apache-2.0 sources and record it in `THIRD_PARTY_NOTICES.md`.
- No remote actions (create repo, push, post) unless the user explicitly asks.

## Conventions
- Paths in a story are relative to the story file.
- Validation collects all problems and reports them together (`ConfigError`).
- Audio entries always carry `license` and `source`.

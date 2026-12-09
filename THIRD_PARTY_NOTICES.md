# Third-party notices

This project (MIT) contains **no source code copied from other projects**. The ffmpeg recipes, prompt builders,
validators and CLI are original. The following MIT/Apache-2.0 projects inspired the design; credit is given here:

- **ViMax** (https://github.com/HKUDS/ViMax), MIT, (c) 2025 HKUDS. Idea: staged script -> storyboard -> character references -> keyframes -> per-shot video -> concatenation; shot description fields.
- **agent-video-toolkit** (https://github.com/digitalsamba/agent-video-toolkit), MIT, (c) 2024 Digital Samba. Idea: chaining clips from the previous clip's last frame; adding music with fades and a limiter; contact sheets and pre-render QC.
- **LocalMiniDrama** (https://github.com/xuanyustudio/LocalMiniDrama), MIT, (c) 2026 xuanyustudio. Concept: character "identity anchors" repeated in every prompt.
- **video-shotcraft** (https://github.com/Vincentwei1021/video-shotcraft), Apache-2.0. Idea: license-aware sound-effect sourcing (CC0 by default).
- **wind-comic** (https://github.com/chrischen667788/wind-comic), MIT. Idea only: a canonical "style bible" frame used as the style reference for all shots (mentioned in the playbook).
- **MoviePy** (https://github.com/Zulko/moviepy), MIT. Evaluated; not used.

Runtime dependencies: PyYAML (MIT), pytest for tests (MIT), and the system ffmpeg (LGPL/GPL, not bundled).

If you later copy actual code from one of these projects, add the file, its original copyright line and license text here.

# Platform specs

Defaults live in `config/platforms.yaml`. Platforms change limits; **verify before relying on them** and edit the file.

| platform | canvas | fps | max length (default) | notes |
|---|---|---|---|---|
| x | 1080x1920 | 24 | 140 s (2:20, regular accounts) | H.264 + AAC mp4; keep file < 512 MB. A 720x1280 Main-profile ~2.5 Mbps copy opened on a chat app where a 12 MB 1080p crf18 master did not. |
| tiktok | 1080x1920 | 30 | 180 s | 9:16 |
| reels | 1080x1920 | 30 | 90 s | 9:16 |
| shorts | 1080x1920 | 30 | 180 s | 9:16 |

Render output: H.264 Main, yuv420p, AAC 128k 48 kHz stereo, `+faststart`.

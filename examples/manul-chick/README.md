# Example: manul-chick

Config only. No clips, keyframes or audio are shipped.

```bash
make_video plan   examples/manul-chick/story.yaml          # prompts for every shot
# generate keyframes + clips with your own video model, save as examples/manul-chick/clips/c1.mp4 ...
make_video render examples/manul-chick/story.yaml -o out/manul-chick.mp4
make_video qc     out/manul-chick.mp4
```

`clips/`, `keyframes/` and `audio/` are gitignored.

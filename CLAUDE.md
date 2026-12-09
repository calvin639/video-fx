# video-fx

Skills and recipes for editing fun YouTube videos from GoPro, drone and 360
footage (dogs, rides, trips). Public repo: nothing private goes in it.

## Rules

- **Never commit footage or renders** (see `.gitignore`). Never commit keys,
  tokens, home addresses, or exact GPS tracks of where people live.
- Put every skill in `.claude/skills/<name>/SKILL.md`; ffmpeg snippets in `recipes/`.
- Work from copies. Never overwrite original footage.
- **Look at the output before saying it's done**: a contact sheet of frames
  every second, full size for cut-outs and text. Samples miss glitches.
- Credit "© OpenStreetMap contributors" on any video that uses OSM data.
- Check the licence of any music, font or sticker you add for YouTube use.

## Toolchain

- `ffmpeg` / `ffprobe` for cuts, zoom, speed ramps, stabilisation (`vidstab`),
  360 reframing (`v360`), and overlays.
- Remotion in `remotion/` (add compositions there; render with
  `npx remotion render`). On macOS use `chrome-for-testing` if headless Chrome aborts.
- CapCut desktop via `capcut-cli`; CapCut must be closed, and a human clicks Export.
- `uv run` for Python tools so dependencies install themselves.

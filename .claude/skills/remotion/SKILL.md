---
name: remotion
description: Render animated graphics for videos with Remotion (React to video) - titles, lower thirds, counters, callouts, arrows and stickers that pop in, with transparent overlays for CapCut or ffmpeg. Use when asked for an animated overlay, title, number animation or any Remotion composition.
---

# Motion graphics in Remotion

Remotion draws graphics that move by code. Use it for the graphic layer
(titles, counters, callouts, animated captions); footage, cuts and speed ramps
stay in ffmpeg or CapCut. Remotion's own agent skill adds API detail:
`npx skills add remotion-dev/skills`. Licence: free for companies of up to 3
people; check remotion.dev/license before commercial use at scale.

Project lives in `remotion/` (`npm install` first). Preview: `npm run studio`.

## Make a render

1. Put the data a composition needs in `remotion/props/<name>.json`.
2. Render: `npx remotion render <Composition> renders/<name>.mp4 --props=remotion/props/<name>.json`.
3. **Transparent overlay** (to lay over footage in CapCut or ffmpeg): set
   `"background": "transparent"` in the props and add
   `--codec=prores --prores-profile=4444 --pixel-format=yuva444p10le --image-format=png`.
4. **Check** by pulling frames into a contact sheet and laying the overlay on
   the real footage (`ffmpeg -i footage.mp4 -i overlay.mov -filter_complex overlay out.mp4`).
5. Hand off: an overlay track in CapCut (`capcut` skill) or ffmpeg `overlay`.

## Design rules

- Keep arithmetic in pure functions under `src/lib/` and tests beside them; the
  components only draw.
- Readable text: heavy weight, tabular figures for counters (no jitter), and a
  dark outline so it reads on any footage.
- Animate with `spring()` and `interpolate()` from the frame number. Never use
  CSS transitions or timers: renders must be deterministic.
- Register compositions in `src/Root.tsx` with `calculateMetadata` so the
  duration follows the props.

## Gotchas

- "Target closed" or "Timed out … connect to the browser" on macOS: the default
  chrome-headless-shell can abort. `remotion.config.ts` sets
  `chrome-for-testing`; keep it. If the download looks broken, delete
  `node_modules/.remotion/` and run `npx remotion browser ensure --chrome-mode=chrome-for-testing`.
- Pin `remotion`, `@remotion/cli` and any `@remotion/*` package to one exact version.
- Sandboxed shells can't start Chrome; run renders with the sandbox off.

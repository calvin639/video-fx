---
name: bobble-head
description: Turn people's or dogs' heads in a clip into big bobble heads for about a second, a frozen snapshot of each head enlarged on a neck that tapers into the body. Use when asked for bobble heads, big heads, or to enlarge or zoom in on a head in footage.
---

# Bobble head

`bobble_head.py` (next to this file) cuts each head out of one freeze frame,
enlarges it (1.7× by default) above the chin with the neck tapering back to
normal size at the body, and lays it over the clip for `seconds`. Each head
follows its own track, the real heads underneath are painted out on every
frame, and the heads pop in and out over 0.1 s. Everything runs locally with
rembg and OpenCV: no AI credits. Run it with `uv run` (it pins Python 3.12,
because newer `llvmlite` has no wheel for Intel Macs).

Work one gate at a time and stop for the user's approval at each: **clip →
still → video**. Each config lives next to its footage (never in this repo);
`example.json` is a filled-in two-dog config to copy.

## Steps

1. **Find the moment.** Contact sheets at 0.2 fps over the whole source
   (`sheet SRC --start 0 --end 700 --fps 0.2 --out s.png`), then 2–8 fps
   around candidates. Pick a second where every head faces the camera,
   nothing crosses in front, and the heads barely move. Then `trim` a 5 s
   clip with that second in the middle (2 s either side unless asked
   otherwise). Done when the user approves the clip.
2. **Cut out.** Write `bobble.json` with `clip`, `freeze_at` (seconds into the
   clip), and a `crop` box around all heads, then `cutout bobble.json`.
   Read `grid.png`: the rembg cut-out on magenta, labelled in frame pixels.
3. **Trace each head** in `heads` (back to front). The polygon only needs to
   be exact where rembg is wrong: where the head touches another dog, a
   person behind it, or the wagon/body below. Elsewhere go wide and rembg's
   edge wins. Include the whole head: both ears and the top of the skull.
   Set `chin` (row where the jaw ends), `base` (row where the neck meets
   the body; the neck tapers between them) and `anchor_x` (the head grows
   out from here).
4. **Still.** `still bobble.json`, then read `still_zoom.png` at full size.
   Done when no background object (wagon, person, sky) is enlarged with a
   head, every ear and skull top is whole, no original head shows under the
   new one, and the necks flow into the bodies. Show the user and wait.
5. **Track.** Add `tracks` and a `track` per head (see below).
6. **Video.** `video bobble.json` writes the clip and `check.png` (every
   effect frame, 4 either side). Read the whole sheet, then 3–4 frames at
   full size from late in the second, where heads have moved most. Done
   when no frame shows a second mouth or tongue, a neck seam, a smear, or a
   head drifting off its body.

## Config

All coordinates are pixels of the full frame.

| Field | Meaning |
|---|---|
| `freeze_at`, `seconds`, `scale` | Snapshot time in the clip, effect length, head size |
| `crop` | `[x, y, w, h]` around all heads; the cut-out and still use it |
| `heads[]` | `name`, `polygon`, `chin`, `base`, `anchor_x`, `track`; optional `clear_to`, `grow` |
| `tracks.NAME.window` | `[x0, y0, x1, y1]` patch template-matched through the effect (wagon front, a dog's chest) |
| `tracks.NAME.mask_centroid` | `{region, move_with}`: follows the centre of the dog pixels in `region` |
| `clear[]` | `{polygon, track}`: paint out any dog pixels here every frame |
| `clone[]` | `{box, from: [dx, dy], track}`: rebuild a straight edge (wagon post) from pixels `from` away |

## Fixes, by symptom

- **Big head covers the other dog's face**: move each `anchor_x` toward
  the outer side, so overlapping heads grow away from each other.
- **Neck seam or two harness clips**: the dog moved inside the wagon. Give
  that head its own `window` track on its chest instead of the wagon.
- **Second mouth or tongue under a big head**: the real head moved out of
  the paint-out. If its body is hidden (behind another dog or the wagon),
  track the head itself with `mask_centroid` and add the same region to
  `clear`; template matching fails once the head turns. Hanging tongue
  only: `grow` (e.g. 45) widens the paint-out below that head's chin.
  `clear_to` lowers the row the paint-out reaches (default `chin + 10`).
- **Smear on a wagon post or straight edge**: add a `clone` patch.
- **Smear on walkers or the wagon seat**: a `clear` region reaches too far.
  Keep regions to plain ground beside the dog. Busy, moving backgrounds
  inpaint badly, so the big head should do most of the hiding.

## Notes

- Same frame and crop give the same rembg cut-out, so `cut.png` is cached:
  delete it after changing `crop` or `freeze_at`.
- A `video` run on a 1080p60 clip takes about 1.5 minutes (rembg on each of
  the 60 effect frames).

---
name: map-ride
description: Make a vertical video of a cartoon sprite (e.g. dogs in a bike wagon) riding along real streets on a drawn map, with the trail filling in behind it. Use when asked for a map/route animation, a "where we rode" video, or to put a character on a map. Takes a GPX track from a real ride, or picks a random route through any area.
---

# Map ride

`map_ride.py` (next to this file) draws a map from OpenStreetMap data, moves a
sprite along a route on it, and pipes frames to ffmpeg. No tile servers and no
AI credits: it's all local drawing. Run it with `uv run` so its dependencies
install themselves.

## Steps

1. **Sprite.** Cut one character out of a sheet (white background, grid of
   variants, read left to right then down):
   `uv run map_ride.py sprite --sheet ~/Downloads/sheet.jpeg --cell 0 --out sprite.png`
   Look at the result on a coloured background before using it: the cut-out
   floods white in from the edges, and keeps the tallest band of rows so a
   neighbour's ears don't sneak in.
2. **Area.** `uv run map_ride.py fetch --place "Hyde Park, London" --radius 800 --out area.json`
   (or `--bbox s,w,n,e`). Put the download in its own folder.
3. **Render.**
   `uv run map_ride.py render --area area.json --sprite sprite.png --title "Our ride" --out ride.mp4`
   - `--gpx ride.gpx` follows a real ride (Strava/Komoot/phone export). The
     area must cover the track: fetch with `--bbox` around it.
   - Without `--gpx` it picks a random loop through rideable streets;
     change `--seed` for a different loop.
   - `--seconds` is the ride's length on screen; `--zoom` the follow camera;
     `--sprite-scale` the sprite width as a share of the frame.
   - `--flip` mirrors the sprite when heading right. Off by default because it
     mirrors any lettering on the sprite.
   - `--save-map map.png` keeps the full drawn map for checking.
   - `--via "lat,lon:Label;lat,lon;..."` routes through stops in order, on
     streets and footpaths. Labelled stops get a pin. The first stop snaps to
     a street (a mall's point otherwise lands on a car-park lane). To force the
     route through an underpass, add both tunnel ends as stops: find them with
     an Overpass query for `way["tunnel"]["highway"~"footway|cycleway|path"]`.
4. **With footage** (`--footage clip.mp4`): the map rides full screen to the
   `--footage-at` stop (default: second to last), then shrinks into the
   bottom-right corner while the clip plays full screen. The rest of the route
   plays out in the corner over the clip's length, parking `--hold` seconds
   before the end. The clip's audio is kept. Tune with `--seconds` (full-screen
   ride), `--shrink`, `--inset-size`, `--inset-zoom`.
   Phone clips carry no GPS track, so the stops come from the map. A GoPro
   with GPS on records its track inside the file (GPMF), which could drive the
   route exactly (see the telemetry notes in `recipes/`).

   To line the map up with the clip, add `@secs` to a stop: the wagon is
   there that many seconds into the clip (find the moment in the footage, e.g.
   a turn onto a named path). Speed between timed stops is even, so put the
   last stop at the distance that pace covers by the clip's end, with
   `--hold 0` if you're still riding when the clip ends. `--pins` marks
   landmarks that aren't stops. A rear-facing camera mirrors left and right.
5. **Check** every second of the output (contact sheet of frames) before
   calling it ready: trail on the streets, sprite cut-out clean, labels legible.

## Notes

- Credit "© OpenStreetMap contributors" stays on the video (the licence asks
  for it); the renderer draws it bottom right.
- Nominatim and Overpass are free public services: one fetch per area, cache
  the JSON, don't loop on them.
- Don't publish a map that shows where you live; start and end the route
  somewhere else.

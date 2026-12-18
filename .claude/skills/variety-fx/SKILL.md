---
name: variety-fx
description: Korean-variety-show style edit effects in Remotion (triple crash zoom, freeze frame with sweat drop, inner-voice thought cloud, mission card with countdown, verdict stamp with confetti or rain), each over a footage clip with cartoon sound effects, and a Reel that strings them into a Short. Use when asked for variety-show, K-variety, Running Man style, crash zoom, sweat drop, mission card or verdict/stamp effects, or a playful effects-packed Short.
---

# Variety-show effects

Five Remotion compositions in `remotion/src/variety/`, 1080x1920, 30 fps. Each
lays graphics over one footage clip and plays synthesised sound effects. They
copy the editing grammar of Korean variety shows: every story beat gets a loud,
cartoonish reaction.

| Composition | Beat | Key props |
|---|---|---|
| `MissionCard` | the challenge (open a video with it) | `mission`, `title?` ("MISSION"), `seconds?` (countdown, 3) |
| `InnerVoice` | the unspoken thought | `head {x,y}`, `thought`, `tag?` ("inner voice") |
| `TripleZoom` | the big moment | `focus {x,y}`, `caption`, `sub?`, `captionY?` (0.7) |
| `FreezeSweat` | the "uh oh" | `focus {x,y}` (the head), `caption`, `freezeAt?` (36 frames) |
| `VerdictStamp` | the payoff (close a video with it) | `word`, `mood` (`good`: confetti + fanfare, `bad`: rain + wah-wah), `tag?`, `tagSub?`, `footer?` |

Every one also takes `src` (a path under `remotion/public/`) and `startFrom`
(frames). Points are fractions of the frame (0..1): read them off a contact
sheet of the trimmed clip. `Reel` plays a list of them back to back with a
music bed: `remotion/reels/beach-day-variety.json` is a filled-in example.

## Steps

1. **Pick moments**, one per beat. Contact-sheet candidates at 2 fps. Good fits:
   a dog looking at the camera (`VerdictStamp`, `InnerVoice`), a dog doing
   something absurd (`TripleZoom`), a person reacting (`FreezeSweat`), a start
   of a ride or walk (`MissionCard`). Each effect needs only 4–5 s of footage.
2. **Trim and normalise** each moment into `remotion/public/footage/` (gitignored),
   1080x1920, 30 fps, no audio:
   `ffmpeg -ss S -t 5 -i IN -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30" -c:v libx264 -crf 17 -an remotion/public/footage/NAME.mp4`
   Phone clips with a rotation tag come out upright this way. Put music in
   `remotion/public/audio/`.
3. **Sounds, once:** `npm run sfx` (ffmpeg only, no AI credits, no licences).
4. **Write the reel JSON** in `remotion/reels/` and set the points: the head for
   `InnerVoice` and `FreezeSweat`, the subject for `TripleZoom`. Move a caption
   off the subject (`captionY` for `TripleZoom`; the `FreezeSweat` caption sits
   at the top, so freeze on a frame where the head is below the top fifth).
5. **Render with one tab:**
   `npx remotion render Reel OUT.mp4 --props=reels/NAME.json --concurrency=1`.
   With more than one tab, a reel of several clips writes scrambled tiled frames
   (19 of 585 in one test); one tab wrote none and took about 75 s for 20 s.
6. **Check:** `python3 scripts/glitch_frames.py OUT.mp4` must say `none`. It finds
   frames that jump away and straight back; `--fix Reel --props ...` re-renders
   just those as stills and patches them in. Then contact-sheet at 3 fps and look
   at every effect: caption clear of faces, zoom landing on the subject, cloud
   not covering the head.

## Lessons

- Flips use a 2D `scaleX` squeeze: CSS 3D `rotateY` drew half a card on some frames.
- `TripleZoom` centres the focus as far as each zoom level allows without showing
  the frame edge, so a subject near the bottom still ends up filling the shot.
- Fonts are Google Fonts (OFL): Jua captions, Gaegu inner voice, Black Han Sans stamps.
- The dog-film notes apply ([full-film](../full-film/SKILL.md)): no voices
  from the footage, keep the music.

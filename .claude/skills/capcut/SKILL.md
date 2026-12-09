---
name: capcut
description: Build or change CapCut desktop projects from the command line with capcut-cli - an edit plan as an editable CapCut draft with transitions, keyframes (zoom/pan), speed ramps, text animations, karaoke captions and ducked audio, plus lint and proxy checks. Use when asked to put a video in CapCut, make a CapCut project or draft, or check what CapCut can do.
---

# CapCut drafts from the command line

`capcut-cli` (`npm i -g capcut-cli`) writes CapCut's project files directly.
CapCut has no official API, so treat every feature as "verify in the app".

## Guardrails

- **CapCut must be closed.** Check with `pgrep -x CapCut`; writes are refused
  while it runs. Ask the user to quit it, or `osascript -e 'quit app "CapCut"'`
  when they have said you may.
- **Only write drafts you named** with a prefix such as `vfx-` or `exp-`. The
  user's own projects in `~/Movies/CapCut/User Data/Projects/com.lveditor.draft/`
  are read-only.
- **A human clicks Export.** CapCut has no headless export. For a shareable
  file before then, render the same plan with ffmpeg or Remotion.
- **Rebuilding replaces the draft.** If the user opened it in CapCut (it then
  has a `Timelines/` folder), their in-app changes go too: ask first, or edit
  with `--active-timeline`.

## What to build, and why

| Layer | How | Why |
|---|---|---|
| Clips | Pre-trim with ffmpeg so each starts at source 0 | Keeps the keyframe clock unambiguous |
| Main-track starts | Snap to the frame grid (e.g. 30 fps) | A sub-frame gap gets closed by the magnetic main track and shifts everything after it |
| Speed ramp | Split into clips at e.g. 1.4x / 0.5x / 1x, floor-snap each end, then `capcut speed <draft> <seg> <x>` | `compile` leaves the speed material at 1, and the app reads the material. Rounding up overruns the source range |
| Transitions | At least 0.3 s; use slugs that resolve in CapCut's catalogue | Unknown slugs silently do nothing |
| Zoom and pan | `keyframe` on `uniform_scale`, `position_x`, `position_y` | The punch-in for emphasis; clamp position to ±(zoom−1) half-canvas units so edges never show |
| Text | One text track per title; overlapping items on a track are a lint error | |
| Captions | `caption <draft> --words words.json --karaoke`; clamp each word's end to the next word's start | Overlapping words are a lint error |
| Audio | `audio-fade` and `volume` keyframes to duck music under voiceover; alternate voice lines across two tracks | One track can't overlap |

Filters and effects: capcut-cli's enum ids may not exist in CapCut's catalogue.
Find a real id by adding the effect in the app, then pass it with `--resource-id`.

## Voiceover and captions

- Time the words with whisper (whisper.cpp or faster-whisper) to get
  `words.json`, then use karaoke captions.
- CapCut's own text-to-speech runs only inside the app and cannot be scripted.
  Offer an off-screen "VO script" text track so the user can pick a CapCut voice.
- Don't ship macOS `say` as a voiceover: it sounds like a muffled robot.
  Use a real TTS or the user's own voice.
- Check pronunciation by transcribing the final audio; respell the prompt
  phonetically when a name comes out wrong.
- Check a font's commercial-use flag before using it in a video you monetise.

## Verify

- `capcut lint <draft>` must report 0 errors ("caption too fast" warnings are
  normal for karaoke).
- `capcut render <draft> --out proxy.mp4 --verify` must report `verified` and
  the same duration as your reference render, within a frame. The proxy shows
  only cuts, speed, plain text and audio tracks.
- Tell the user which effects need an in-app check, and record the outcome in
  `recipes/capcut-findings.md` so the next run starts from known results.

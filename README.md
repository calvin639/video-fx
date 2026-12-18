# video-fx

Claude Code skills and recipes for adding effects, layers and animation to
GoPro, drone and 360 footage, for fun YouTube videos.

Toolchain: **Remotion** (animated graphics), **ffmpeg** (cuts, zooms, speed,
360 reframing), **CapCut** (editable drafts a human finishes), plus small Python
tools such as `map-ride`.

## Skills (`.claude/skills/`)

| Skill | What it does |
|---|---|
| `bobble-head` | Frozen, enlarged bobble heads on tapering necks over a clip for a second, real heads painted out |
| `map-ride` | A cartoon sprite rides a real route on a drawn OpenStreetMap, trail filling in; optional GPX and footage inset |
| `variety-fx` | Korean-variety-show effects in Remotion: crash zooms, sweat-drop freeze, inner voice, mission card, verdict stamp, strung into a Short |
| `remotion` | Animated overlays (titles, counters, lower thirds) rendered as transparent video |
| `capcut` | Build editable CapCut desktop drafts from the command line with `capcut-cli` |

Footage and renders are git-ignored: keep them in `footage/` and `renders/`
locally, or on Drive.

See `CLAUDE.md` for the working rules and `recipes/` for ffmpeg snippets.

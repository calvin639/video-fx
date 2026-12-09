# Existing tools and skills worth using

Researched 2026-12-09. Licences matter for a public repo: call GPL tools as
external CLIs, don't copy their code.

## Use as dependencies (install, don't vendor)
- Remotion official agent skills: `npx skills add remotion-dev/skills` (github.com/remotion-dev/skills). Remotion licence: free up to 3 employees.
- capcut-cli (MIT): github.com/renezander030/capcut-cli
- whisper.cpp (MIT) / WhisperX (BSD-2, better word timing): captions and voiceover timing
- auto-editor (Unlicense): silence and motion cuts
- PySceneDetect (BSD-3): scene detection, adaptive mode suits GoPro
- librosa (ISC): beat times for beat-synced cuts
- Kokoro TTS (Apache-2.0): free local voiceover
- gopro-telemetry (MIT, Node) and gpmf-parser (Apache/MIT): GPS/speed from GoPro files

## Read and adapt (MIT)
- kajisho5/ffmpeg-skill: 41 ffmpeg tools incl. stabilise, speed, reframe, contact sheets
- kajisho5/remotion-ffmpeg-skill: `Captioned` and `Jumpcut` (silence removal + punch-ins) compositions
- digitalsamba/claude-code-video-toolkit: structure of a whole Claude Code video workflow

## External apps only (GPL)
- gopro-dashboard-overlay (GPL-3): speed/map/GPS dashboards on GoPro video
- Gyroflow (GPLv3): gyro stabilisation for GoPro, Insta360, DJI

## Other CapCut options
- VectCutAPI (Apache-2.0): MCP server generating drafts
- pyJianYingDraft (Apache-2.0): JianYing-focused; CapCut via pycapcut (unverified)

## Gaps: we build these
- Speed-ramp and beat-sync skill
- Keyframed 360 reframing (yaw/pitch/fov table -> interpolated `v360`)
- Dog-aware emphasis (zoom on the dog)

# Vendored upstream skills

Copies are pinned to a commit SHA and only change after a human reads the diff.
Update with `scripts/vendor-update <name>`.

| Name | Source | Pinned SHA | Licence | Reviewed | Local changes |
|---|---|---|---|---|---|
| (none yet) | | | | | |

Candidates (see `RESOURCES.md`): kajisho5/ffmpeg-skill, kajisho5/remotion-ffmpeg-skill,
renezander030/capcut-cli. Pin-only, never copy: remotion-dev/skills (no licence shown).
External only, never copy: GPL tools (gopro-dashboard-overlay, Gyroflow).

Review each diff for: shell commands, `curl | sh`, network calls, reads of
`~/.ssh`, env vars or keychain, and `postinstall` scripts.

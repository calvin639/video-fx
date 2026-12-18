#!/usr/bin/env python3
"""Find and patch single scrambled frames in a Remotion render.

Remotion now and then writes one frame as a scrambled tile of the footage. Such a frame differs
from both neighbours while the neighbours match each other: an out-and-back jump. Cuts, zooms and
flashes don't come back, so they aren't flagged. (ffmpeg's scene score can't see this: it damps
the jump back out, so we compare tiny grey thumbnails ourselves.)

    python3 scripts/glitch_frames.py out.mp4                       # list suspect frames
    python3 scripts/glitch_frames.py out.mp4 --fix Reel --props reels/x.json   # re-render them as stills and patch

Always look at the suspects before trusting the fix.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path


W, H = 32, 56  # thumbnail size: enough to see a scrambled frame, small enough to diff in pure Python


def thumbs(video: Path) -> list[bytes]:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"scale={W}:{H},format=gray", "-an",
         "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    n = W * H
    return [raw[i:i + n] for i in range(0, len(raw) - n + 1, n)]


def diff(a: bytes, b: bytes) -> float:
    return sum(abs(x - y) for x, y in zip(a, b)) / (len(a) * 255)


def suspects(frames: list[bytes], jump: float = 0.08, back: float = 0.35) -> list[int]:
    out = []
    for n in range(1, len(frames) - 1):
        d_in, d_out = diff(frames[n - 1], frames[n]), diff(frames[n], frames[n + 1])
        if d_in > jump and d_out > jump and diff(frames[n - 1], frames[n + 1]) < back * min(d_in, d_out):
            out.append(n)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--fix", metavar="COMPOSITION", help="re-render suspect frames of this composition and patch them in")
    ap.add_argument("--props", help="props JSON used for the render (with --fix)")
    ap.add_argument("--frames", help="comma-separated frame numbers to patch instead of the detected ones")
    a = ap.parse_args()

    frames = [int(f) for f in a.frames.split(",")] if a.frames else suspects(thumbs(a.video))
    print("suspect frames:", frames or "none")
    if not frames or not a.fix:
        return 0

    tmp = Path(tempfile.mkdtemp(prefix="glitch-"))
    stills = []
    for n in frames:
        png = tmp / f"f{n}.png"
        cmd = ["npx", "remotion", "still", a.fix, str(png), f"--frame={n}", "--log=error"]
        if a.props:
            cmd.append(f"--props={a.props}")
        subprocess.run(cmd, check=True)
        stills.append((n, png))

    # Overlay each clean still on exactly its own frame; copy the audio untouched.
    inputs, chain, last = ["-i", str(a.video)], [], "0:v"
    for i, (n, png) in enumerate(stills, start=1):
        inputs += ["-i", str(png)]
        label = f"v{i}"
        chain.append(f"[{last}][{i}:v]overlay=enable='eq(n,{n})'[{label}]")
        last = label
    patched = a.video.with_name(a.video.stem + ".patched" + a.video.suffix)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chain),
                    "-map", f"[{last}]", "-map", "0:a?", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", str(patched)], check=True)
    patched.replace(a.video)
    print(f"patched {len(stills)} frame(s) in {a.video}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

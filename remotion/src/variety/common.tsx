// Shared pieces for the Korean-variety-show style effects (skill: .claude/skills/variety-fx).
// Each effect lays graphics over a footage clip from public/ and plays synthesised SFX
// from public/sfx (scripts/make_sfx.sh).
import { Audio, OffthreadVideo, Sequence, interpolate, random, staticFile } from "remotion";
import { loadFont as loadJua } from "@remotion/google-fonts/Jua";
import { loadFont as loadGaegu } from "@remotion/google-fonts/Gaegu";
import { loadFont as loadBlackHan } from "@remotion/google-fonts/BlackHanSans";

// Jua: the rounded "jamak" caption face; Gaegu: hand-written inner voice; Black Han Sans: stamps/titles.
export const jua = loadJua("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily;
export const gaegu = loadGaegu("normal", { weights: ["700"], subsets: ["latin"] }).fontFamily;
export const blackHan = loadBlackHan("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily;

export const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** A point on the frame as fractions of width/height (0..1). */
export type Point = { x: number; y: number };

export type FootageProps = { src: string; startFrom?: number };

export const Footage: React.FC<FootageProps & { style?: React.CSSProperties; playbackRate?: number }> = ({
  src, startFrom = 0, style, playbackRate,
}) => (
  <OffthreadVideo
    src={staticFile(src)}
    startFrom={startFrom}
    playbackRate={playbackRate}
    muted
    style={{ width: "100%", height: "100%", objectFit: "cover", ...style }}
  />
);

/** Play a public/sfx/<name>.wav at `at` frames. */
export const Sfx: React.FC<{ name: string; at: number; volume?: number }> = ({ name, at, volume = 1 }) => (
  <Sequence from={at} layout="none">
    <Audio src={staticFile(`sfx/${name}.wav`)} volume={volume} />
  </Sequence>
);

/** Camera shake offset that decays over `len` frames after `at`. */
export const shake = (frame: number, at: number, len = 10, amp = 26) => {
  if (frame < at || frame > at + len) return { x: 0, y: 0 };
  const k = 1 - (frame - at) / len;
  return { x: (random(`sx${frame}`) - 0.5) * 2 * amp * k, y: (random(`sy${frame}`) - 0.5) * 2 * amp * k };
};

/** Variety-show caption: chunky rounded type, thick dark outline, coloured fill, drop shadow. */
export const captionStyle = (color: string, size: number, outline = "#1B1030"): React.CSSProperties => ({
  fontFamily: jua,
  fontSize: size,
  color,
  WebkitTextStroke: `${Math.round(size / 6)}px ${outline}`,
  paintOrder: "stroke fill",
  textShadow: `0 ${Math.round(size / 12)}px 0 ${outline}`,
  lineHeight: 1.05,
  textAlign: "center",
  whiteSpace: "pre-line",
});

/** Pop-in scale: overshoots then settles (0 before `at`). */
export const popScale = (frame: number, at: number) =>
  interpolate(frame, [at, at + 4, at + 8, at + 11], [0, 1.25, 0.92, 1], clamp);

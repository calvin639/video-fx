// 1. Triple Zoom Shock: three snap punch-ins on the subject, each with a white flash and a hit,
// then speed lines and a shouted caption on a jagged burst. The classic "zoom zoom ZOOM" reaction.
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { captionStyle, clamp, Footage, popScale, shake, Sfx, type FootageProps, type Point } from "./common.tsx";

export type TripleZoomProps = FootageProps & { focus: Point; caption: string; sub?: string; zoomAt?: number;
  /** Caption centre height as a fraction of the frame; move it off the subject (default 0.7). */
  captionY?: number };

const LEVELS = [1, 1.35, 1.8, 2.5];

const SpeedLines: React.FC<{ seed: number }> = ({ seed }) => (
  <svg viewBox="-540 -960 1080 1920" style={{ position: "absolute", inset: 0 }}>
    {Array.from({ length: 70 }, (_, i) => {
      const a = (i / 70) * Math.PI * 2 + ((seed * 7 + i * 13) % 10) * 0.01;
      const r0 = 520 + ((i * 37 + seed * 11) % 200);
      const w = 6 + ((i * 17 + seed) % 14);
      const x0 = Math.cos(a) * r0, y0 = Math.sin(a) * r0;
      const x1 = Math.cos(a) * 1400, y1 = Math.sin(a) * 1400;
      const nx = -Math.sin(a) * w, ny = Math.cos(a) * w;
      return <polygon key={i} points={`${x0},${y0} ${x1 + nx},${y1 + ny} ${x1 - nx},${y1 - ny}`} fill="white" opacity={0.85} />;
    })}
  </svg>
);

// A spiky starburst behind the caption.
const Burst: React.FC<{ color: string }> = ({ color }) => {
  const pts = Array.from({ length: 28 }, (_, i) => {
    const r = i % 2 ? 300 : 430 + (i % 4) * 25;
    const a = (i / 28) * Math.PI * 2;
    return `${Math.cos(a) * r * 1.35},${Math.sin(a) * r * 0.75}`;
  }).join(" ");
  return (
    <svg viewBox="-600 -400 1200 800" style={{ position: "absolute", width: 1000, height: 667, left: "50%", top: "50%", transform: "translate(-50%,-50%)" }}>
      <polygon points={pts} fill={color} stroke="#1B1030" strokeWidth={14} strokeLinejoin="round" />
    </svg>
  );
};

export const TripleZoom: React.FC<TripleZoomProps> = ({ src, startFrom, focus, caption, sub, zoomAt = 30, captionY = 0.7 }) => {
  const frame = useCurrentFrame();
  const hits = [zoomAt, zoomAt + 9, zoomAt + 18];
  const step = hits.filter((h) => frame >= h).length;
  // Each punch-in overshoots a touch then settles, like a crash zoom.
  const last = hits[step - 1] ?? 0;
  const settle = step ? interpolate(frame, [last, last + 3, last + 6], [1.08, 0.98, 1], clamp) : 1;
  const scale = LEVELS[step] * settle;
  const s = shake(frame, last, 8, step ? 22 : 0);
  const flash = step && frame - last < 3 ? interpolate(frame - last, [0, 2], [0.85, 0], clamp) : 0;
  const capAt = hits[2] + 6;
  const lines = frame >= hits[2];
  // Centre the focus as far as the zoom allows without showing the frame's edge.
  const room = 0.5 - 0.5 / scale;
  const pull = (f: number) => -Math.max(-room, Math.min(room, f - 0.5)) * 100;
  const tx = pull(focus.x), ty = pull(focus.y);

  return (
    <AbsoluteFill style={{ background: "black", overflow: "hidden" }}>
      <AbsoluteFill
        style={{
          transform: `translate(${s.x}px, ${s.y}px) scale(${scale}) translate(${tx}%, ${ty}%)`,
          transformOrigin: "50% 50%",
          filter: lines ? "saturate(1.4) contrast(1.1)" : undefined,
        }}
      >
        <Footage src={src} startFrom={startFrom} />
      </AbsoluteFill>
      {lines && (
        <AbsoluteFill style={{ opacity: 0.55 + 0.3 * Math.sin(frame) }}>
          <SpeedLines seed={frame % 5} />
        </AbsoluteFill>
      )}
      <AbsoluteFill style={{ background: "white", opacity: flash }} />
      {frame >= capAt && (
        <div style={{ position: "absolute", left: 0, right: 0, top: captionY * 1920 - 90, display: "flex", justifyContent: "center" }}>
          <div style={{ position: "relative", transform: `scale(${popScale(frame, capAt)}) rotate(-4deg)` }}>
            <Burst color="#FFE14D" />
            <div style={{ position: "relative", ...captionStyle("#FF3B5C", 130) }}>{caption}</div>
            {sub && <div style={{ position: "relative", marginTop: 10, ...captionStyle("white", 70) }}>{sub}</div>}
          </div>
        </div>
      )}
      {hits.map((h) => <Sfx key={h} name="hit" at={h} />)}
      <Sfx name="whoosh" at={hits[0] - 8} volume={0.7} />
      <Sfx name="boing" at={capAt} />
    </AbsoluteFill>
  );
};

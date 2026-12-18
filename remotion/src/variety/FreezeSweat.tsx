// 2. Freeze + Sweat Drop: the moment of panic. Footage freezes, goes icy blue, frost creeps in
// from the edges, a giant sweat drop slides down beside the subject and "..." pops in dot by dot.
import { AbsoluteFill, Freeze, interpolate, useCurrentFrame } from "remotion";
import { captionStyle, clamp, Footage, popScale, Sfx, type FootageProps, type Point } from "./common.tsx";

export type FreezeSweatProps = FootageProps & { focus: Point; caption: string; freezeAt?: number };

const Drop: React.FC = () => (
  <svg viewBox="0 0 100 150" width={150} height={225}>
    <path d="M50 4 C 50 4, 92 70, 92 100 A 42 42 0 0 1 8 100 C 8 70, 50 4, 50 4 Z"
      fill="#8FD8FF" stroke="#1B1030" strokeWidth={7} strokeLinejoin="round" />
    <ellipse cx={34} cy={96} rx={9} ry={18} fill="white" opacity={0.9} />
  </svg>
);

export const FreezeSweat: React.FC<FreezeSweatProps> = ({ src, startFrom, focus, caption, freezeAt = 36 }) => {
  const frame = useCurrentFrame();
  const frozen = frame >= freezeAt;
  const t = frame - freezeAt;
  const ice = interpolate(t, [0, 6], [0, 1], clamp);
  const dropAt = freezeAt + 14;
  const dropY = interpolate(frame, [dropAt, dropAt + 40], [0, 140], clamp);
  const dropIn = popScale(frame, dropAt);
  const dots = [0, 1, 2].filter((i) => frame >= freezeAt + 30 + i * 8).length;
  const capAt = freezeAt + 8;
  const vid = <Footage src={src} startFrom={startFrom} />;

  return (
    <AbsoluteFill style={{ background: "black", overflow: "hidden" }}>
      <AbsoluteFill style={{ filter: frozen ? `grayscale(${ice * 0.8}) brightness(${1 - 0.1 * ice})` : undefined }}>
        {frozen ? <Freeze frame={freezeAt}>{vid}</Freeze> : vid}
      </AbsoluteFill>
      {frozen && (
        <>
          {/* icy blue wash + frosted edges */}
          <AbsoluteFill style={{ background: "#3FA9FF", mixBlendMode: "color", opacity: 0.55 * ice }} />
          <AbsoluteFill
            style={{
              opacity: ice,
              background: "radial-gradient(ellipse at center, transparent 45%, rgba(220,245,255,0.85) 100%)",
            }}
          />
          <AbsoluteFill style={{ background: "white", opacity: interpolate(t, [0, 3], [0.9, 0], clamp) }} />
          {/* label top-left, like the show's corner caption */}
          <div style={{ position: "absolute", top: 150, left: 0, right: 0, display: "flex", justifyContent: "center" }}>
            <div style={{ transform: `scale(${popScale(frame, capAt)}) rotate(-3deg)`, ...captionStyle("#BFEFFF", 120, "#0B2A55") }}>
              {caption}
            </div>
          </div>
          <div
            style={{
              position: "absolute",
              left: `${focus.x * 100}%`,
              top: `${focus.y * 100}%`,
              // beside the temple, not above the head, so it clears a caption at the top
              transform: `translate(80px, ${-90 + dropY}px) scale(${dropIn}) rotate(12deg)`,
              transformOrigin: "50% 0",
            }}
          >
            <Drop />
          </div>
          <div
            style={{
              position: "absolute", left: 0, right: 0, top: 1500, textAlign: "center",
              ...captionStyle("white", 200, "#0B2A55"), letterSpacing: 30,
            }}
          >
            {".".repeat(dots)}
          </div>
        </>
      )}
      <Sfx name="freeze" at={freezeAt} />
      <Sfx name="drip" at={dropAt} />
      {[0, 1, 2].map((i) => <Sfx key={i} name="pop" at={freezeAt + 30 + i * 8} volume={0.6} />)}
    </AbsoluteFill>
  );
};

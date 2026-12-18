// 5. Verdict Stamp: the judges' ruling. A tag card drops on, a huge rubber stamp slams down
// (`word`, e.g. "GOOD DOGS" or "RIP-OFF"), the frame shakes, dust puffs out, and then either
// confetti and a fanfare (mood "good", green) or a gloomy rain wash with a wah-wah (mood "bad", red).
import { AbsoluteFill, interpolate, random, useCurrentFrame } from "remotion";
import { blackHan, captionStyle, clamp, Footage, popScale, shake, Sfx, type FootageProps } from "./common.tsx";

export type VerdictStampProps = FootageProps & {
  word: string;
  mood: "good" | "bad";
  /** Big line on the hanging tag card, e.g. "Beach day" or a price. Omit for no card. */
  tag?: string;
  /** Small second line on the card. */
  tagSub?: string;
  /** Caption after the stamp; defaults per mood. */
  footer?: string;
  at?: number;
};

const LOOK = {
  bad: { color: "#E8203A", sfx: "wahwah", footer: "the judges have spoken", footerColor: "#BFD3FF" },
  good: { color: "#16A34A", sfx: "fanfare", footer: "the judges approve!", footerColor: "#FFE14D" },
} as const;

const Confetti: React.FC<{ t: number }> = ({ t }) => (
  <>
    {Array.from({ length: 90 }, (_, i) => {
      const x = random(`cx${i}`) * 1080;
      const v = 14 + random(`cv${i}`) * 16;
      const y = -60 + t * v - random(`cy${i}`) * 500;
      const c = ["#FF4D8D", "#FFE14D", "#3DDC84", "#4DA3FF", "#FF8A3D"][i % 5];
      return <div key={i} style={{ position: "absolute", left: x + Math.sin(t / 5 + i) * 40, top: y, width: 22, height: 34, background: c, transform: `rotate(${t * 9 + i * 40}deg)` }} />;
    })}
  </>
);

const Rain: React.FC<{ t: number }> = ({ t }) => (
  <>
    {Array.from({ length: 70 }, (_, i) => {
      const x = random(`rx${i}`) * 1080;
      const y = ((t * 55 + random(`ry${i}`) * 1920) % 2100) - 100;
      return <div key={i} style={{ position: "absolute", left: x, top: y, width: 5, height: 70, background: "rgba(190,210,255,0.6)", transform: "rotate(12deg)" }} />;
    })}
  </>
);

export const VerdictStamp: React.FC<VerdictStampProps> = ({ src, startFrom, word, mood, tag, tagSub, footer, at = 40 }) => {
  const frame = useCurrentFrame();
  const look = LOOK[mood];
  const tagAt = 12;
  const tagDrop = interpolate(frame, [tagAt, tagAt + 8], [-700, 0], { ...clamp, easing: (t) => t * t });
  const tagSwing = frame > tagAt + 8 ? Math.sin((frame - tagAt) / 4) * 8 * Math.exp(-(frame - tagAt - 8) / 15) : 0;
  // Stamp comes from above the camera: big and transparent, then slams to size.
  const stampScale = interpolate(frame, [at - 6, at], [4, 1], { ...clamp, easing: (t) => t * t });
  const stampOp = interpolate(frame, [at - 6, at - 3], [0, 1], clamp);
  const s = shake(frame, at, 14, 34);
  const after = frame - at;
  const wash = interpolate(after, [4, 16], [0, 1], clamp);

  return (
    <AbsoluteFill style={{ background: "black", overflow: "hidden" }}>
      <AbsoluteFill style={{
        transform: `translate(${s.x}px,${s.y}px)`,
        filter: mood === "bad" ? `grayscale(${wash * 0.6}) brightness(${1 - wash * 0.25})` : `saturate(${1 + wash * 0.4})`,
      }}>
        <Footage src={src} startFrom={startFrom} />
      </AbsoluteFill>
      {mood === "bad" && after > 4 && <AbsoluteFill style={{ opacity: wash }}><Rain t={after} /></AbsoluteFill>}
      {/* hanging tag card */}
      {tag && (
      <div style={{ position: "absolute", left: 0, right: 0, top: 260, display: "flex", justifyContent: "center" }}>
        <div style={{ transform: `translateY(${tagDrop}px) rotate(${tagSwing}deg)`, transformOrigin: "50% -200px" }}>
          <div style={{ background: "#FFF6DA", border: "12px solid #1B1030", borderRadius: 30, padding: "18px 50px", textAlign: "center", boxShadow: "0 18px 0 #1B1030" }}>
            <div style={captionStyle("#1B1030", 120, "#FFF6DA")}>{tag}</div>
            {tagSub && <div style={{ ...captionStyle("#7A6A55", 62, "#FFF6DA"), marginTop: 4 }}>{tagSub}</div>}
          </div>
        </div>
      </div>
      )}
      {frame >= at - 6 && (
        <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", transform: `translate(${s.x}px,${s.y + 180}px)` }}>
          <div style={{
            transform: `scale(${stampScale}) rotate(-14deg)`, opacity: stampOp,
            border: `22px solid ${look.color}`, borderRadius: 40, padding: "10px 50px",
            fontFamily: blackHan, fontSize: 165, color: look.color, letterSpacing: 8,
            background: "rgba(255,255,255,0.12)",
            boxShadow: `inset 0 0 0 8px rgba(255,255,255,0.15)`,
          }}>
            {word}
          </div>
        </AbsoluteFill>
      )}
      {/* dust puffs on impact */}
      {after >= 0 && after < 18 && Array.from({ length: 10 }, (_, i) => {
        const a = (i / 10) * Math.PI * 2;
        const r = interpolate(after, [0, 18], [260, 520], clamp);
        return <div key={i} style={{
          position: "absolute", left: 540 + Math.cos(a) * r * 1.3 - 40, top: 1140 + Math.sin(a) * r * 0.6 - 40,
          width: 80, height: 80, borderRadius: "50%", background: "rgba(255,255,255,0.8)",
          opacity: interpolate(after, [0, 18], [0.9, 0], clamp), transform: `scale(${1 + after / 10})`,
        }} />;
      })}
      {mood === "good" && after > 2 && <Confetti t={after} />}
      {after >= 18 && (
        <div style={{ position: "absolute", left: 0, right: 0, top: 1560, textAlign: "center", transform: `scale(${popScale(frame, at + 18)})`, ...captionStyle(look.footerColor, 96) }}>
          {footer ?? look.footer}
        </div>
      )}
      <Sfx name="drip" at={tagAt + 8} volume={0.5} />
      <Sfx name="whoosh" at={at - 8} />
      <Sfx name="stamp" at={at} />
      <Sfx name={look.sfx} at={at + 6} />
    </AbsoluteFill>
  );
};

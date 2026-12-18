// 4. Mission Card: the game-show challenge. The footage blurs back, a mission card spins in and
// flips over to reveal the challenge, a countdown ring ticks, and "START!" slams on.
// The flip is a 2D scaleX squeeze: a CSS 3D rotateY flickered (half-drawn card) in Chrome renders.
// Frames a whole video as a game: "Get the dogs to the beach".
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { blackHan, captionStyle, clamp, Footage, jua, popScale, shake, Sfx, type FootageProps } from "./common.tsx";

export type MissionCardProps = FootageProps & { mission: string; title?: string; seconds?: number; at?: number };

const CARD_W = 860, CARD_H = 1000;

export const MissionCard: React.FC<MissionCardProps> = ({ src, startFrom, mission, title = "MISSION", seconds = 3, at = 15 }) => {
  const frame = useCurrentFrame();
  const flyIn = interpolate(frame, [at, at + 12], [1, 0], { ...clamp, easing: (t) => 1 - Math.pow(1 - t, 3) });
  const flipAt = at + 24;
  const flip = interpolate(frame, [flipAt, flipAt + 10], [0, 180], clamp);
  const showFront = flip > 90;
  const blur = interpolate(frame, [at, at + 10], [0, 14], clamp);
  const timerAt = flipAt + 26;
  const tickLen = 10; // frames per second of countdown, sped up for the demo
  const elapsed = Math.max(0, frame - timerAt);
  const left = Math.max(0, seconds - Math.floor(elapsed / tickLen));
  const ring = interpolate(elapsed, [0, seconds * tickLen], [1, 0], clamp);
  const startAt = timerAt + seconds * tickLen;
  const s = shake(frame, startAt, 10, 24);
  const sparkle = (i: number) => 0.6 + 0.4 * Math.sin(frame / 3 + i * 2);

  return (
    <AbsoluteFill style={{ background: "black", overflow: "hidden", transform: `translate(${s.x}px,${s.y}px)` }}>
      <AbsoluteFill style={{ filter: `blur(${blur}px) brightness(${1 - blur / 40})`, transform: "scale(1.05)" }}>
        <Footage src={src} startFrom={startFrom} />
      </AbsoluteFill>
      {frame >= at && frame < startAt + 4 && (
        <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
          <div
            style={{
              width: CARD_W, height: CARD_H, position: "relative",
              transform: `translateY(${flyIn * 1400}px) rotate(${flyIn * -40}deg) scale(${interpolate(frame, [startAt - 2, startAt + 4], [1, 0.2], clamp)}) scaleX(${Math.max(0.02, Math.abs(Math.cos((flip * Math.PI) / 180)))})`,
            }}
          >
            {/* back: envelope pattern with a big question mark */}
            {!showFront && (
              <div style={{
                position: "absolute", inset: 0, borderRadius: 56, border: "14px solid #1B1030",
                background: "repeating-linear-gradient(45deg,#FF4D8D 0 50px,#FF6FA3 50px 100px)",
                display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 30px 0 #1B1030",
              }}>
                <div style={captionStyle("#FFE14D", 520)}>?</div>
              </div>
            )}
            {showFront && (
              <div style={{
                position: "absolute", inset: 0, borderRadius: 56, border: "14px solid #1B1030", background: "#FFF6DA",
                display: "flex", flexDirection: "column", alignItems: "center", boxShadow: "0 30px 0 #1B1030",
                overflow: "hidden",
              }}>
                <div style={{ width: "100%", background: "#FF4D8D", borderBottom: "14px solid #1B1030", padding: "34px 0 24px", textAlign: "center" }}>
                  <span style={{ fontFamily: blackHan, fontSize: 150, color: "white", WebkitTextStroke: "14px #1B1030", paintOrder: "stroke fill", letterSpacing: 6 }}>
                    {title}
                  </span>
                </div>
                <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", padding: "0 60px", fontFamily: jua, fontSize: 108, lineHeight: 1.1, color: "#1B1030", textAlign: "center" }}>
                  {mission}
                </div>
                {["12%", "86%"].map((l, i) => (
                  <div key={l} style={{ position: "absolute", top: 300, left: l, fontSize: 70, opacity: sparkle(i), color: "#FFB800" }}>★</div>
                ))}
              </div>
            )}
          </div>
        </AbsoluteFill>
      )}
      {frame >= timerAt && frame < startAt && (
        <div style={{ position: "absolute", left: 0, right: 0, top: 1560, display: "flex", justifyContent: "center" }}>
          <svg width={240} height={240} viewBox="-120 -120 240 240">
            <circle r={100} fill="#1B1030" />
            <circle r={88} fill="none" stroke="#FFE14D" strokeWidth={22} strokeDasharray={`${ring * 553} 553`} transform="rotate(-90)" />
            <text y={38} textAnchor="middle" fontFamily={jua} fontSize={110} fill="white">{left}</text>
          </svg>
        </div>
      )}
      {frame >= startAt && (
        <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
          <div style={{ transform: `scale(${popScale(frame, startAt)}) rotate(-6deg)`, ...captionStyle("#FFE14D", 260) }}>START!</div>
        </AbsoluteFill>
      )}
      <Sfx name="whoosh" at={at} />
      <Sfx name="whoosh" at={flipAt} volume={0.6} />
      <Sfx name="ding" at={flipAt + 8} />
      {Array.from({ length: seconds }, (_, i) => <Sfx key={i} name="tick" at={timerAt + i * tickLen} />)}
      <Sfx name="fanfare" at={startAt} />
    </AbsoluteFill>
  );
};

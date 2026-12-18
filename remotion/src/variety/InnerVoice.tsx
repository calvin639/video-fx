// 3. Inner Voice: the subject's secret thought. Footage drifts into slow motion, three little
// cloud puffs pop up from the subject's head, then a thought cloud types the line out in a
// hand-written face, with "?" marks floating up. Good for the traveller's unspoken worry.
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { captionStyle, clamp, Footage, gaegu, popScale, Sfx, type FootageProps, type Point } from "./common.tsx";

export type InnerVoiceProps = FootageProps & { head: Point; thought: string; tag?: string; at?: number };

const Cloud: React.FC<{ w: number; h: number }> = ({ w, h }) => {
  // A cloud built from overlapping circles round an ellipse.
  const bumps = Array.from({ length: 12 }, (_, i) => {
    const a = (i / 12) * Math.PI * 2;
    return { cx: w / 2 + Math.cos(a) * w * 0.42, cy: h / 2 + Math.sin(a) * h * 0.36, r: h * (0.22 + (i % 3) * 0.04) };
  });
  return (
    <svg width={w + 80} height={h + 80} viewBox={`-40 -40 ${w + 80} ${h + 80}`} style={{ position: "absolute", left: -40, top: -40, overflow: "visible" }}>
      <g stroke="#1B1030" strokeWidth={16}>
        {bumps.map((b, i) => <circle key={i} {...b} fill="white" />)}
        <ellipse cx={w / 2} cy={h / 2} rx={w * 0.44} ry={h * 0.38} fill="white" />
      </g>
      <g>
        {bumps.map((b, i) => <circle key={i} cx={b.cx} cy={b.cy} r={b.r - 8} fill="white" />)}
        <ellipse cx={w / 2} cy={h / 2} rx={w * 0.44} ry={h * 0.38} fill="white" />
      </g>
    </svg>
  );
};

export const InnerVoice: React.FC<InnerVoiceProps> = ({ src, startFrom, head, thought, tag = "inner voice", at = 20 }) => {
  const frame = useCurrentFrame();
  const puffs = [0, 1, 2].map((i) => ({ at: at + i * 5, r: 22 + i * 14 }));
  const cloudAt = at + 16;
  const typeStart = cloudAt + 8;
  const shown = Math.floor(interpolate(frame, [typeStart, typeStart + thought.length * 1.6], [0, thought.length], clamp));
  const W = 900, H = 520;
  const cloudTop = Math.max(90, head.y * 1920 - 360 - H - 40);
  const dim = interpolate(frame, [at, at + 10], [0, 0.35], clamp);

  return (
    <AbsoluteFill style={{ background: "black" }}>
      <Footage src={src} startFrom={startFrom} playbackRate={0.6} />
      <AbsoluteFill style={{ background: "#1B1030", opacity: dim }} />
      {puffs.map((p, i) => (
        <div
          key={i}
          style={{
            position: "absolute",
            left: head.x * 1080 + 20 + i * 30 - p.r,
            top: head.y * 1920 - 90 - i * 110 - p.r,
            width: p.r * 2, height: p.r * 2, borderRadius: "50%",
            background: "white", border: "8px solid #1B1030",
            transform: `scale(${popScale(frame, p.at)})`,
          }}
        />
      ))}
      <div style={{ position: "absolute", left: (1080 - W) / 2, top: cloudTop, width: W, height: H, transform: `scale(${popScale(frame, cloudAt)})` }}>
        <Cloud w={W} h={H} />
        <div
          style={{
            position: "absolute", inset: "70px 90px", display: "flex", alignItems: "center", justifyContent: "center",
            fontFamily: gaegu, fontWeight: 700, fontSize: 112, lineHeight: 1.05, color: "#2A2140", textAlign: "center",
          }}
        >
          {/* render the full line invisibly so the cloud never reflows as it types */}
          <span style={{ position: "relative" }}>
            <span style={{ visibility: "hidden" }}>{thought}</span>
            <span style={{ position: "absolute", left: 0, top: 0, right: 0 }}>{thought.slice(0, shown)}</span>
          </span>
        </div>
      </div>
      {frame >= cloudAt && (
        <div style={{ position: "absolute", left: 60, top: cloudTop - 40, transform: `scale(${popScale(frame, cloudAt + 3)}) rotate(-8deg)` }}>
          <div style={{ background: "#FF7AB6", borderRadius: 40, padding: "6px 30px", border: "8px solid #1B1030", ...captionStyle("white", 56) }}>
            {tag}
          </div>
        </div>
      )}
      {[0, 1, 2].map((i) => {
        const q = typeStart + 10 + i * 9;
        if (frame < q) return null;
        const rise = interpolate(frame, [q, q + 45], [0, -160], clamp);
        const op = interpolate(frame, [q, q + 6, q + 35, q + 45], [0, 1, 1, 0], clamp);
        return (
          <div key={i} style={{
            position: "absolute", left: head.x * 1080 + (i - 1) * 120 - 30, top: head.y * 1920 - 120 + rise,
            opacity: op, transform: `rotate(${(i - 1) * 15}deg)`, ...captionStyle("#FFE14D", 130),
          }}>?</div>
        );
      })}
      {puffs.map((p, i) => <Sfx key={i} name="pop" at={p.at} volume={0.5} />)}
      <Sfx name="boing" at={cloudAt} volume={0.6} />
    </AbsoluteFill>
  );
};

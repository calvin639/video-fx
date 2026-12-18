// A whole Short from variety effects: each segment is one effect over its own clip, played back
// to back, with an optional music bed under the effects' sound. Props come from a reels/*.json file.
import { AbsoluteFill, Audio, Series, staticFile } from "remotion";
import { TripleZoom } from "./TripleZoom.tsx";
import { FreezeSweat } from "./FreezeSweat.tsx";
import { InnerVoice } from "./InnerVoice.tsx";
import { MissionCard } from "./MissionCard.tsx";
import { VerdictStamp } from "./VerdictStamp.tsx";

export const FX = { TripleZoom, FreezeSweat, InnerVoice, MissionCard, VerdictStamp } as const;
// Default lengths (frames at 30 fps): each covers the effect's animation plus a short hold.
export const FX_FRAMES: Record<keyof typeof FX, number> = {
  TripleZoom: 110, FreezeSweat: 120, InnerVoice: 130, MissionCard: 115, VerdictStamp: 110,
};

export type Segment = { fx: keyof typeof FX; frames?: number; props: Record<string, unknown> };
export type ReelProps = { segments: Segment[]; music?: { src: string; volume?: number; startFrom?: number } };

export const reelFrames = (p: ReelProps) => p.segments.reduce((n, s) => n + (s.frames ?? FX_FRAMES[s.fx]), 0);

export const Reel: React.FC<ReelProps> = ({ segments, music }) => (
  <AbsoluteFill style={{ background: "black" }}>
    <Series>
      {segments.map((s, i) => {
        if (!(s.fx in FX)) throw new Error(`Unknown fx "${s.fx}" in segment ${i}; use one of ${Object.keys(FX).join(", ")}`);
        const C = FX[s.fx] as React.FC<any>;
        return (
          <Series.Sequence key={i} durationInFrames={s.frames ?? FX_FRAMES[s.fx]}>
            <C {...s.props} />
          </Series.Sequence>
        );
      })}
    </Series>
    {music && <Audio src={staticFile(music.src)} volume={music.volume ?? 0.35} startFrom={music.startFrom ?? 0} />}
  </AbsoluteFill>
);

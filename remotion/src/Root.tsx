import { Composition } from "remotion";
import { TripleZoom } from "./variety/TripleZoom.tsx";
import { FreezeSweat } from "./variety/FreezeSweat.tsx";
import { InnerVoice } from "./variety/InnerVoice.tsx";
import { MissionCard } from "./variety/MissionCard.tsx";
import { VerdictStamp } from "./variety/VerdictStamp.tsx";
import { FX_FRAMES, Reel, reelFrames, type ReelProps } from "./variety/Reel.tsx";

const W = 1080, H = 1920, FPS = 30;
const clip = "footage/clip.mp4"; // copy any 1080x1920 clip here to preview in the studio

export const Root: React.FC = () => (
  <>
    {/* Korean-variety-show effects: .claude/skills/variety-fx/SKILL.md */}
    <Composition id="TripleZoom" component={TripleZoom} width={W} height={H} fps={FPS} durationInFrames={FX_FRAMES.TripleZoom}
      defaultProps={{ src: clip, focus: { x: 0.5, y: 0.6 }, caption: "DIG DIG DIG!", sub: "she found the beach" }} />
    <Composition id="FreezeSweat" component={FreezeSweat} width={W} height={H} fps={FPS} durationInFrames={FX_FRAMES.FreezeSweat}
      defaultProps={{ src: clip, focus: { x: 0.5, y: 0.4 }, caption: "uh oh..." }} />
    <Composition id="InnerVoice" component={InnerVoice} width={W} height={H} fps={FPS} durationInFrames={FX_FRAMES.InnerVoice}
      defaultProps={{ src: clip, head: { x: 0.5, y: 0.5 }, thought: "are we there yet?" }} />
    <Composition id="MissionCard" component={MissionCard} width={W} height={H} fps={FPS} durationInFrames={FX_FRAMES.MissionCard}
      defaultProps={{ src: clip, mission: "Get to the beach" }} />
    <Composition id="VerdictStamp" component={VerdictStamp} width={W} height={H} fps={FPS} durationInFrames={FX_FRAMES.VerdictStamp}
      defaultProps={{ src: clip, word: "GOOD DOGS", mood: "good" as const, tag: "Beach day", tagSub: "★★★★★" }} />
    <Composition id="Reel" component={Reel} width={W} height={H} fps={FPS} durationInFrames={60}
      defaultProps={{ segments: [{ fx: "MissionCard", props: { src: clip, mission: "Get to the beach" } }] } as ReelProps}
      calculateMetadata={({ props }) => ({ durationInFrames: reelFrames(props) })} />
  </>
);

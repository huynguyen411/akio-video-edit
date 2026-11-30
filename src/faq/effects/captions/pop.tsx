import { interpolate, spring, useVideoConfig } from "remotion";
import { HIGHLIGHT, type CaptionEffect } from "./shared";

/** Each word bumps up in size as it is spoken, and spoken words stay yellow. Energetic. */
export const PopWord: CaptionEffect = ({ text, active, spoken, sinceStart }) => {
  const { fps } = useVideoConfig();
  const bump = active ? spring({ frame: sinceStart, fps, config: { damping: 12, stiffness: 220 }, durationInFrames: 8 }) : 0;
  return (
    <span
      style={{
        display: "inline-block",
        whiteSpace: "pre",
        color: active || spoken ? HIGHLIGHT : "white",
        transform: `scale(${interpolate(bump, [0, 0.6, 1], [1, 1.18, 1.1])})`,
      }}
    >
      {text}
    </span>
  );
};

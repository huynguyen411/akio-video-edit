import React from "react";
import {
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { fontFamily } from "./font";

const RED = "#E3141B";

/** Red "?" badge + question text on white pills, like the reference, with an animated entrance. */
export const QuestionHeader: React.FC<{ title: string[] }> = ({ title }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const badgeIn = spring({ frame, fps, config: { damping: 9, stiffness: 160 } });
  // Gentle heartbeat after the entrance so the badge keeps drawing the eye.
  const beat = frame > fps ? 1 + 0.08 * Math.max(0, Math.sin(((frame - fps) / fps) * Math.PI * 1.6)) ** 6 : 1;

  return (
    <div
      style={{
        position: "absolute",
        top: 150,
        left: 60,
        right: 60,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: 18,
        fontFamily,
      }}
    >
      <div
        style={{
          width: 120,
          height: 120,
          borderRadius: 26,
          background: RED,
          color: "white",
          fontSize: 96,
          fontWeight: 900,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          transform: `scale(${badgeIn * beat}) rotate(${interpolate(badgeIn, [0, 1], [-25, 0])}deg)`,
          boxShadow: "0 10px 30px rgba(0,0,0,0.25)",
          marginBottom: 8,
        }}
      >
        ?
      </div>
      {title.map((line, i) => {
        const p = spring({
          frame: frame - 6 - i * 5,
          fps,
          config: { damping: 14, stiffness: 140 },
        });
        return (
          <div
            key={i}
            style={{
              background: "white",
              color: RED,
              fontWeight: 800,
              fontSize: 52,
              lineHeight: 1.25,
              padding: "12px 28px",
              borderRadius: 16,
              textAlign: "center",
              boxShadow: "0 8px 24px rgba(0,0,0,0.18)",
              opacity: p,
              transform: `translateY(${interpolate(p, [0, 1], [40, 0])}px) scale(${interpolate(p, [0, 1], [0.9, 1])})`,
            }}
          >
            {line}
          </div>
        );
      })}
    </div>
  );
};

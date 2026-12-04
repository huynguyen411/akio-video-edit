import React from "react";
import {
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { fontFamily } from "./font";
import { useLayout } from "./layout";

const RED = "#E3141B";

/** Red "?" badge + question text on white pills, like the reference, with an animated entrance. */
export const QuestionHeader: React.FC<{ title: string[] }> = ({ title }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { header: L } = useLayout();

  const badgeIn = spring({ frame, fps, config: { damping: 9, stiffness: 160 } });
  // Gentle heartbeat after the entrance so the badge keeps drawing the eye.
  const beat = frame > fps ? 1 + 0.08 * Math.max(0, Math.sin(((frame - fps) / fps) * Math.PI * 1.6)) ** 6 : 1;

  return (
    <div
      style={{
        position: "absolute",
        top: L.top,
        left: L.left,
        right: L.right,
        display: "flex",
        flexDirection: L.row ? "row" : "column",
        alignItems: L.row ? "flex-start" : "center",
        gap: L.gap,
        fontFamily,
      }}
    >
      <div
        style={{
          width: L.badge,
          height: L.badge,
          flexShrink: 0,
          borderRadius: L.badge * 0.22,
          background: RED,
          color: "white",
          fontSize: L.badge * 0.8,
          fontWeight: 900,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          transform: `scale(${badgeIn * beat}) rotate(${interpolate(badgeIn, [0, 1], [-25, 0])}deg)`,
          boxShadow: "0 10px 30px rgba(0,0,0,0.25)",
          marginBottom: L.row ? 0 : 8,
        }}
      >
        ?
      </div>
      <div style={{ display: "flex", flexDirection: "column", alignItems: L.row ? "flex-start" : "center", gap: L.gap }}>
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
              fontSize: L.font,
              lineHeight: 1.25,
              padding: `${L.font * 0.23}px ${L.font * 0.54}px`,
              borderRadius: L.font * 0.3,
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
    </div>
  );
};

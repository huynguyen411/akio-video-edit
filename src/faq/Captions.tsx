import { createTikTokStyleCaptions, type Caption } from "@remotion/captions";
import React, { useMemo } from "react";
import {
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { fontFamily } from "./font";

const HIGHLIGHT = "#FFE14D";

/** Word-by-word karaoke captions in the lower third. */
export const Captions: React.FC<{ captions: Caption[] }> = ({ captions }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ms = (frame / fps) * 1000;

  const { pages } = useMemo(
    () =>
      createTikTokStyleCaptions({
        captions,
        combineTokensWithinMilliseconds: 1200,
      }),
    [captions],
  );

  const page = pages.find(
    (p) => ms >= p.startMs && ms < p.startMs + p.durationMs,
  );
  if (!page) return null;

  const enter = spring({
    frame: frame - Math.round((page.startMs / 1000) * fps),
    fps,
    config: { damping: 200 },
    durationInFrames: 6,
  });

  return (
    <div
      style={{
        position: "absolute",
        left: 80,
        right: 80,
        bottom: 330,
        display: "flex",
        justifyContent: "center",
        fontFamily,
      }}
    >
      <div
        style={{
          textAlign: "center",
          fontSize: 70,
          fontWeight: 900,
          lineHeight: 1.2,
          color: "white",
          WebkitTextStroke: "10px black",
          paintOrder: "stroke fill",
          textShadow: "0 6px 18px rgba(0,0,0,0.45)",
          transform: `scale(${interpolate(enter, [0, 1], [0.85, 1])})`,
          opacity: enter,
        }}
      >
        {page.tokens.map((t, i) => {
          const active = ms >= t.fromMs && ms < t.toMs;
          return (
            <span
              key={i}
              style={{
                color: active ? HIGHLIGHT : "white",
                whiteSpace: "pre-wrap",
              }}
            >
              {t.text}
            </span>
          );
        })}
      </div>
    </div>
  );
};

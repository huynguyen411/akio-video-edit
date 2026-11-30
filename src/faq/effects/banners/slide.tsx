import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BannerStack, blockStyle, type BannerProps } from "./shared";

/** Blocks rise into place from behind a mask, the text following a beat later. Calm and clean. */
export const SlideBanner: React.FC<BannerProps> = ({ lines, at }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <BannerStack at={at}>
      {lines.map((line, i) => {
        const box = spring({ frame: frame - 2 - i * 4, fps, config: { damping: 200 }, durationInFrames: 12 });
        const text = spring({ frame: frame - 6 - i * 4, fps, config: { damping: 200 }, durationInFrames: 12 });
        return (
          <div key={i} style={{ overflow: "hidden", padding: "0 0 14px" }}>
            <div
              style={{
                ...blockStyle(i === 0),
                transform: `translateY(${interpolate(box, [0, 1], [110, 0])}%)`,
              }}
            >
              <div style={{ opacity: text, transform: `translateY(${interpolate(text, [0, 1], [24, 0])}px)` }}>{line}</div>
            </div>
          </div>
        );
      })}
    </BannerStack>
  );
};

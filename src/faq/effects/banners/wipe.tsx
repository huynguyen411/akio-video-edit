import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BannerStack, blockStyle, type BannerProps } from "./shared";

/** Blocks wipe in from the left, one after the other (the reference look). */
export const WipeBanner: React.FC<BannerProps> = ({ lines, at }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <BannerStack at={at}>
      {lines.map((line, i) => {
        const p = spring({ frame: frame - 3 - i * 4, fps, config: { damping: 200 }, durationInFrames: 10 });
        return (
          <div
            key={i}
            style={{
              ...blockStyle(i === 0),
              clipPath: `inset(0 ${(1 - p) * 100}% 0 0)`,
              transform: `translateX(${interpolate(p, [0, 1], [-30, 0])}px)`,
            }}
          >
            {line}
          </div>
        );
      })}
    </BannerStack>
  );
};

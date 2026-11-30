import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BannerStack, blockStyle, type BannerProps } from "./shared";

/** Blocks pop in with a small bounce and tilt, like a sticker being slapped on. */
export const PopBanner: React.FC<BannerProps> = ({ lines, at }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <BannerStack at={at}>
      {lines.map((line, i) => {
        const p = spring({ frame: frame - 3 - i * 5, fps, config: { damping: 10, stiffness: 180 } });
        return (
          <div
            key={i}
            style={{
              ...blockStyle(i === 0),
              opacity: Math.min(1, p * 2),
              transform: `scale(${interpolate(p, [0, 1], [0.4, 1])}) rotate(${interpolate(p, [0, 1], [i ? 6 : -6, i ? 1 : -1])}deg)`,
            }}
          >
            {line}
          </div>
        );
      })}
    </BannerStack>
  );
};

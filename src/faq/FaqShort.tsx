import { Video } from "@remotion/media";
import React from "react";
import {
  AbsoluteFill,
  interpolate,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Captions } from "./Captions";
import { fontFamily } from "./font";
import { QuestionHeader } from "./QuestionHeader";
import type { FaqClipProps } from "./types";

/**
 * Zoom level for the talking head. Every jump-cut alternates between a wide and a
 * punched-in framing so removed pauses don't read as glitches; a slow push-in
 * runs underneath to keep the frame alive.
 */
const useZoom = (cuts: number[]) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  let shot = 0;
  for (const c of cuts) if (frame >= c) shot++;
  const punch = shot % 2 === 1 ? 1.12 : 1;
  const drift = interpolate(frame, [0, durationInFrames], [1, 1.06]);
  return punch * drift;
};

const ProgressBar: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        bottom: 0,
        height: 12,
        width: `${(frame / (durationInFrames - 1)) * 100}%`,
        background: "#E3141B",
      }}
    />
  );
};

const DoctorTag: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = interpolate(
    frame,
    [fps * 0.8, fps * 1.3, fps * 5, fps * 5.5],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );
  return (
    <div
      style={{
        position: "absolute",
        left: 80,
        bottom: 480,
        fontFamily,
        opacity,
        transform: `translateX(${interpolate(opacity, [0, 1], [-40, 0])}px)`,
      }}
    >
      <div
        style={{
          background: "#1F8A4C",
          color: "white",
          fontWeight: 800,
          fontSize: 44,
          padding: "10px 24px",
          borderRadius: "14px 14px 14px 0",
        }}
      >
        BS. Lê Quang Hào
      </div>
      <div
        style={{
          background: "white",
          color: "#1F8A4C",
          fontWeight: 700,
          fontSize: 30,
          padding: "6px 24px",
          borderRadius: "0 0 14px 14px",
          display: "inline-block",
        }}
      >
        Tư vấn dinh dưỡng
      </div>
    </div>
  );
};

export const FaqShort: React.FC<FaqClipProps> = ({ title, src, cuts, captions }) => {
  const zoom = useZoom(cuts);
  return (
    <AbsoluteFill style={{ backgroundColor: "#ddd" }}>
      <Sequence name="Footage">
        <AbsoluteFill style={{ transform: `scale(${zoom})`, transformOrigin: "50% 30%" }}>
          <Video
            name="Talking head"
            src={staticFile(src)}
            objectFit="cover"
            style={{ width: "100%", height: "100%" }}
          />
        </AbsoluteFill>
      </Sequence>
      {/* Soft gradients keep the header and captions legible over any background. */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(to bottom, rgba(0,0,0,0.28) 0%, rgba(0,0,0,0) 28%, rgba(0,0,0,0) 62%, rgba(0,0,0,0.35) 100%)",
        }}
      />
      <Sequence name="Doctor tag">
        <DoctorTag />
      </Sequence>
      <Sequence name="Captions">
        <Captions captions={captions} />
      </Sequence>
      <Sequence name="Question">
        <QuestionHeader title={title} />
      </Sequence>
      <ProgressBar />
    </AbsoluteFill>
  );
};

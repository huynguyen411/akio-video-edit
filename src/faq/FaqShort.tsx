import { Audio, Video } from "@remotion/media";
import React from "react";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Captions } from "./Captions";
import { fontFamily } from "./font";
import { useLayout } from "./layout";
import { SETTINGS } from "./settings";
import { CutawayView } from "./Cutaway";
import { QuestionHeader } from "./QuestionHeader";
import { musicFor } from "./music";
import { sfxFor } from "./sfx";
import type { Cutaway, FaqClipProps, Presenter } from "./types";

const PUNCH = 1.04; // zoom of the "tight" shots
const EASE_FRAMES = 14; // how long the zoom takes to settle after a cut

/**
 * Zoom level for the talking head. After each jump-cut the framing eases gently
 * between wide and slightly tighter, instead of snapping, so removed pauses feel
 * like a camera move; a very slow push-in runs underneath.
 */
const useZoom = (cuts: number[]) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  let shot = 0;
  let lastCut = 0;
  for (const c of cuts) {
    if (frame >= c) {
      shot++;
      lastCut = c;
    }
  }
  const level = (s: number) => (s % 2 === 1 ? PUNCH : 1);
  let punch = 1;
  if (shot > 0) {
    const t = interpolate(frame, [lastCut, lastCut + EASE_FRAMES], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.cubic),
    });
    punch = interpolate(t, [0, 1], [level(shot - 1), level(shot)]);
  }
  const drift = interpolate(frame, [0, durationInFrames], [1, 1.03]);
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

/** Name tag when a clip doesn't set its own: the faq-shorts skill's config.json -> presenter. */
const DEFAULT_PRESENTER: Presenter | null = SETTINGS.presenter;

const PresenterTag: React.FC<{ presenter: Presenter }> = ({ presenter }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { presenter: L } = useLayout();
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
        left: L.left,
        bottom: L.bottom,
        fontFamily,
        opacity,
        transform: `translateX(${interpolate(opacity, [0, 1], [-40, 0])}px) scale(${L.scale})`,
        transformOrigin: "0% 100%",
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
        {presenter.name}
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
        {presenter.role}
      </div>
    </div>
  );
};

const FADE = 6; // frames the question header takes to fade around a cutaway

/** The question header steps aside while a full-screen cutaway is up, like the reference. */
const useHeaderOpacity = (cutaways: Cutaway[]) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  let covered = 0;
  for (const c of cutaways) {
    const a = Math.round(c.from * fps);
    const b = Math.round(c.to * fps);
    covered = Math.max(
      covered,
      interpolate(frame, [a - FADE, a, b, b + FADE], [0, 1, 1, 0], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      }),
    );
  }
  return 1 - covered;
};

export const FaqShort: React.FC<FaqClipProps> = ({ title, src, cuts, captions, pageStarts, cutaways, style, track, sfx, presenter = DEFAULT_PRESENTER }) => {
  const music = musicFor(style.music, track);
  const SFX = sfxFor(sfx);
  const zoom = useZoom(cuts);
  const headerOpacity = useHeaderOpacity(cutaways);
  const { fps, durationInFrames } = useVideoConfig();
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
      {presenter ? (
        <Sequence name="Presenter tag">
          <PresenterTag presenter={presenter} />
        </Sequence>
      ) : null}
      {cutaways.map((c, i) => {
        const from = Math.round(c.from * fps);
        const to = Math.min(durationInFrames, Math.round(c.to * fps));
        const name = c.kind === "broll" ? c.banner.join(" ") : c.title;
        return to > from ? (
          <Sequence key={i} name={name} from={from} durationInFrames={to - from} premountFor={fps}>
            <CutawayView cutaway={c} banner={style.banner} sfx={SFX} />
          </Sequence>
        ) : null;
      })}
      <Sequence name="Captions">
        <Captions captions={captions} pageStarts={pageStarts} effect={style.caption} />
      </Sequence>
      <Sequence name="Question">
        <AbsoluteFill style={{ opacity: headerOpacity }}>
          <QuestionHeader title={title} />
        </AbsoluteFill>
        <Audio src={SFX.whoosh} volume={0.4} />
      </Sequence>
      {music.file ? (
      <Audio
        name="Music"
        src={staticFile(music.file)}
        loop
        volume={(f) =>
          music.volume *
          interpolate(f, [0, fps, durationInFrames - fps * 1.5, durationInFrames], [0, 1, 1, 0], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          })
        }
      />
      ) : null}
      <ProgressBar />
    </AbsoluteFill>
  );
};

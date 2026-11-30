import { Audio, Video } from "@remotion/media";
import React from "react";
import {
  AbsoluteFill,
  Img,
  interpolate,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { BANNER_EFFECTS, type BannerEffectName } from "./effects";
import { fontFamily } from "./font";
import { SFX } from "./sfx";
import type { BrollCutaway, Cutaway, SlideCutaway } from "./types";

const RED = "#D7262E";
const DARK_RED = "#8E1218";
const GREEN = "#1F8A4C";
const INK = "#1D2433";

/** Full-screen stock footage with a slow push-in and a headline. */
const BrollShot: React.FC<{ cutaway: BrollCutaway; banner: BannerEffectName }> = ({ cutaway, banner }) => {
  const Banner = BANNER_EFFECTS[banner].component;
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const zoom = interpolate(frame, [0, durationInFrames], [1.04, 1.14]);
  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      <AbsoluteFill style={{ transform: `scale(${zoom})` }}>
        <Video src={staticFile(cutaway.src)} muted objectFit="cover" style={{ width: "100%", height: "100%" }} />
      </AbsoluteFill>
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(to bottom, rgba(0,0,0,0.25) 0%, rgba(0,0,0,0) 40%, rgba(0,0,0,0) 65%, rgba(0,0,0,0.45) 100%)",
        }}
      />
      <Banner lines={cutaway.banner} at={cutaway.bannerAt ?? "top"} />
    </AbsoluteFill>
  );
};

/** Crumpled-paper background drawn with an SVG lighting filter (no image needed). */
const Paper: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#EDEAE5" }}>
    <svg width="100%" height="100%" style={{ position: "absolute", inset: 0 }}>
      <filter id="crumple">
        <feTurbulence type="fractalNoise" baseFrequency="0.004 0.007" numOctaves="6" seed="7" />
        <feDiffuseLighting lightingColor="#ffffff" surfaceScale="6" result="lit">
          <feDistantLight azimuth="235" elevation="58" />
        </feDiffuseLighting>
      </filter>
      <rect width="100%" height="100%" filter="url(#crumple)" opacity="0.85" style={{ mixBlendMode: "multiply" }} />
    </svg>
  </AbsoluteFill>
);

/** Red ribbon title with a folded tail, like "CÁC CHỈ SỐ TRƯỚC TƯ VẤN" in the reference. */
const Ribbon: React.FC<{ title: string }> = ({ title }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - 2, fps, config: { damping: 200 }, durationInFrames: 12 });
  return (
    <div style={{ position: "absolute", top: 170, left: 0, right: 0, display: "flex", justifyContent: "center" }}>
      <div style={{ position: "relative", clipPath: `inset(0 ${(1 - p) * 100}% 0 0)` }}>
        <div
          style={{
            position: "absolute",
            right: -26,
            top: 14,
            width: 60,
            height: "100%",
            background: DARK_RED,
            clipPath: "polygon(0 0, 100% 0, 70% 50%, 100% 100%, 0 100%)",
          }}
        />
        <div
          style={{
            position: "relative",
            background: RED,
            color: "white",
            fontFamily,
            fontWeight: 900,
            fontSize: 54,
            padding: "14px 40px",
            boxShadow: "0 10px 24px rgba(0,0,0,0.25)",
          }}
        >
          {title}
        </div>
      </div>
    </div>
  );
};

const MineralTile: React.FC<{ progress: number }> = ({ progress }) => (
  <div
    style={{
      width: 250,
      height: 250,
      borderRadius: 30,
      background: `linear-gradient(160deg, #2FB36A, ${GREEN})`,
      color: "white",
      padding: "16px 24px",
      boxShadow: "0 16px 36px rgba(0,0,0,0.25)",
      display: "flex",
      flexDirection: "column",
      fontFamily,
      transform: `scale(${progress}) rotate(${interpolate(progress, [0, 1], [-12, 0])}deg)`,
    }}
  >
    <div style={{ fontSize: 34, fontWeight: 700, opacity: 0.9 }}>12</div>
    <div style={{ fontSize: 120, fontWeight: 900, lineHeight: 1 }}>Mg</div>
    <div style={{ fontSize: 36, fontWeight: 800, marginTop: "auto" }}>Magie</div>
  </div>
);

/** Paper slide: ribbon title, optional Mg tile, and photo tiles popping in a 2-column grid. */
const PaperSlide: React.FC<{ cutaway: SlideCutaway }> = ({ cutaway }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const tileIn = spring({ frame: frame - 4, fps, config: { damping: 11, stiffness: 160 } });
  const itemFrame = (at: number) => Math.round((at - cutaway.from) * fps);
  const tile = 440;

  return (
    <AbsoluteFill>
      <Paper />
      <Ribbon title={cutaway.title} />
      <div
        style={{
          position: "absolute",
          top: 300,
          bottom: 330,
          left: 0,
          right: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 36,
        }}
      >
        {cutaway.mineral ? <MineralTile progress={tileIn} /> : null}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: 28,
            width: tile * 2 + 28,
          }}
        >
          {cutaway.items.map((it, i) => {
            const p = spring({ frame: frame - itemFrame(it.at), fps, config: { damping: 12, stiffness: 170 } });
            return (
              <div
                key={i}
                style={{
                  width: tile,
                  background: "white",
                  padding: 10,
                  paddingBottom: 4,
                  boxShadow: "0 14px 30px rgba(0,0,0,0.22)",
                  opacity: Math.min(1, p * 1.5),
                  transform: `scale(${interpolate(p, [0, 1], [0.6, 1])}) rotate(${interpolate(p, [0, 1], [i % 2 ? 7 : -7, i % 2 ? 1.5 : -1.5])}deg)`,
                }}
              >
                <Img
                  src={staticFile(it.image)}
                  style={{ width: "100%", height: (tile - 20) * 0.68, objectFit: "cover", display: "block" }}
                />
                <div
                  style={{
                    fontFamily,
                    fontSize: 38,
                    fontWeight: 800,
                    color: INK,
                    textAlign: "center",
                    padding: "10px 4px 8px",
                  }}
                >
                  {it.label}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/** One cutaway with its sound effects. Rendered inside a Sequence spanning from..to. */
export const CutawayView: React.FC<{ cutaway: Cutaway; banner: BannerEffectName }> = ({ cutaway, banner }) => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill>
      {cutaway.kind === "broll" ? <BrollShot cutaway={cutaway} banner={banner} /> : <PaperSlide cutaway={cutaway} />}
      <Audio src={cutaway.kind === "broll" ? SFX.whoosh : SFX.pageTurn} volume={0.3} />
      {cutaway.kind === "slide" && cutaway.mineral ? (
        <Sequence from={6} layout="none" name="Ding">
          <Audio src={SFX.ding} volume={0.22} />
        </Sequence>
      ) : null}
      {cutaway.kind === "slide"
        ? cutaway.items.map((it, i) => {
            const f = Math.round((it.at - cutaway.from) * fps);
            return f > 3 ? (
              <Sequence key={i} from={f} layout="none" name={`Pop ${it.label}`}>
                <Audio src={SFX.pop} volume={0.45} />
              </Sequence>
            ) : null;
          })
        : null}
    </AbsoluteFill>
  );
};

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
import { useLayout } from "./layout";
import type { SfxSet } from "./sfx";
import type { BrollCutaway, Cutaway, SlideCutaway } from "./types";

const RED = "#D7262E";
const DARK_RED = "#8E1218";
const GREEN = "#1F8A4C";
const INK = "#1D2433";

const isPhoto = (src: string) => /\.(jpe?g|png|webp)$/i.test(src);

/** Full-screen footage or photo with a slow push-in and a headline. */
const BrollShot: React.FC<{ cutaway: BrollCutaway; banner: BannerEffectName }> = ({ cutaway, banner }) => {
  const Banner = BANNER_EFFECTS[banner].component;
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();
  const photo = isPhoto(cutaway.src);
  // Photos have no motion of their own, so they get a stronger push-in.
  const zoom = interpolate(frame, [0, durationInFrames], photo ? [1.02, 1.18] : [1.04, 1.14]);
  const fill = { width: "100%", height: "100%" } as const;
  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      <AbsoluteFill style={{ transform: `scale(${zoom})` }}>
        {photo ? (
          <Img src={staticFile(cutaway.src)} style={{ ...fill, objectFit: "cover" }} />
        ) : (
          <Video
            src={staticFile(cutaway.src)}
            muted
            objectFit="cover"
            style={fill}
            trimBefore={cutaway.start ? Math.round(cutaway.start * fps) : undefined}
            playbackRate={cutaway.rate ?? 1}
          />
        )}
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
  const { slide: L } = useLayout();
  const p = spring({ frame: frame - 2, fps, config: { damping: 200 }, durationInFrames: 12 });
  return (
    <div style={{ position: "absolute", top: L.ribbonTop, left: 0, right: 0, display: "flex", justifyContent: "center" }}>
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
            fontSize: L.ribbonFont,
            padding: `${L.ribbonFont * 0.26}px ${L.ribbonFont * 0.74}px`,
            boxShadow: "0 10px 24px rgba(0,0,0,0.25)",
          }}
        >
          {title}
        </div>
      </div>
    </div>
  );
};

const MineralTile: React.FC<{ progress: number; size: number }> = ({ progress, size }) => (
  <div
    style={{
      width: 250,
      height: 250,
      zoom: size / 250,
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
  const { fps, width, height } = useVideoConfig();
  const { slide: L, tall, wide } = useLayout();
  const tileIn = spring({ frame: frame - 4, fps, config: { damping: 11, stiffness: 160 } });
  const itemFrame = (at: number) => Math.round((at - cutaway.from) * fps);
  // Tiles: 2 columns (up to 4 in one row on 16:9), as large as fits between the ribbon and the captions.
  const n = cutaway.items.length;
  const GAP = 28;
  const cols = n <= 1 ? 1 : tall ? 2 : wide ? Math.min(n, 4) : 2;
  const rows = Math.ceil(n / cols);
  const mineral = cutaway.mineral ? Math.min(250, (height - L.top - L.bottom) * 0.3) : 0;
  const availH = height - L.top - L.bottom - (mineral ? mineral + 36 : 0);
  const tileH = (t: number) => 14 + (t - 20) * 0.68 + 64 * (t / 440); // photo + label
  let tile = Math.min(440, (width - 80 - GAP * (cols - 1)) / cols);
  while (tile > 120 && rows * tileH(tile) + GAP * (rows - 1) > availH) tile -= 4;

  return (
    <AbsoluteFill>
      <Paper />
      <Ribbon title={cutaway.title} />
      <div
        style={{
          position: "absolute",
          top: L.top,
          bottom: L.bottom,
          left: 0,
          right: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 36,
        }}
      >
        {cutaway.mineral ? <MineralTile progress={tileIn} size={mineral} /> : null}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: GAP,
            width: tile * cols + GAP * (cols - 1),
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
                    fontSize: 38 * (tile / 440),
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
export const CutawayView: React.FC<{ cutaway: Cutaway; banner: BannerEffectName; sfx: SfxSet }> = ({ cutaway, banner, sfx: SFX }) => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill>
      {cutaway.kind === "broll" ? <BrollShot cutaway={cutaway} banner={banner} /> : <PaperSlide cutaway={cutaway} />}
      <Audio src={cutaway.kind === "broll" ? SFX.whoosh : SFX["page-turn"]} volume={0.3} />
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

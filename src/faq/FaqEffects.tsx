import type { Caption } from "@remotion/captions";
import React from "react";
import { AbsoluteFill, Sequence } from "remotion";
import { Captions } from "./Captions";
import { BANNER_EFFECTS, CAPTION_EFFECTS, type BannerEffectName, type CaptionEffectName } from "./effects";
import { fontFamily } from "./font";
import { SETTINGS } from "./settings";

/**
 * Studio-only gallery: every banner effect and caption effect side by side on the same sample
 * text, so the user can pick names for a clip's edit.json (faq-shorts skill). Scrub or loop it in Studio.
 */
const WORDS = SETTINGS.gallerySample.caption.split(" ");
const SAMPLE: Caption[] = WORDS.map((w, i) => ({
  text: " " + w,
  startMs: 1000 + i * 380,
  endMs: 1000 + i * 380 + 340,
  timestampMs: null,
  confidence: null,
}));

const Cell: React.FC<{ name: string; label: string; children: React.ReactNode }> = ({ name, label, children }) => (
  <div style={{ position: "relative", flex: 1, borderBottom: "4px solid #222", overflow: "hidden" }}>
    <AbsoluteFill style={{ background: "linear-gradient(160deg, #6a7b8c, #2b3440)" }} />
    {children}
    <div style={{ position: "absolute", left: 24, bottom: 18, fontFamily, color: "white", fontSize: 30, fontWeight: 800 }}>
      {name} <span style={{ fontWeight: 500, opacity: 0.75, fontSize: 24 }}>{label.split(" — ")[1]}</span>
    </div>
  </div>
);

const ScaledBanner: React.FC<{ name: BannerEffectName }> = ({ name }) => {
  const Banner = BANNER_EFFECTS[name].component;
  return (
    <AbsoluteFill style={{ transform: "scale(0.85) translateY(-130px)" }}>
      <Banner lines={SETTINGS.gallerySample.banner} at="top" />
    </AbsoluteFill>
  );
};

export const FaqEffects: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#111", flexDirection: "column" }}>
    {(Object.keys(BANNER_EFFECTS) as BannerEffectName[]).map((name) => (
      <Cell key={name} name={`banner: ${name}`} label={BANNER_EFFECTS[name].label}>
        <Sequence from={10} layout="none">
          <ScaledBanner name={name} />
        </Sequence>
      </Cell>
    ))}
    {(Object.keys(CAPTION_EFFECTS) as CaptionEffectName[]).map((name) => (
      <Cell key={name} name={`caption: ${name}`} label={CAPTION_EFFECTS[name].label}>
        <AbsoluteFill style={{ transform: "translateY(110px)" }}>
          <Captions captions={SAMPLE} pageStarts={[0]} effect={name} />
        </AbsoluteFill>
      </Cell>
    ))}
  </AbsoluteFill>
);

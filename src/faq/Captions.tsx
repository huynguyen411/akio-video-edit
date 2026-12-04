import type { Caption } from "@remotion/captions";
import React, { useMemo } from "react";
import {
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CAPTION_EFFECTS, type CaptionEffectName } from "./effects";
import { fontFamily } from "./font";
import { useLayout } from "./layout";

const LINGER_MS = 700; // how long a line stays up after its last word when the speaker pauses

type Page = {
  startMs: number;
  durationMs: number;
  tokens: { text: string; fromMs: number; toMs: number }[];
};

/**
 * Word-by-word karaoke captions in the lower third. Lines follow `pageStarts` (phrase
 * boundaries computed by the faq-shorts skill's cut.py) instead of a fixed time window.
 */
export const Captions: React.FC<{ captions: Caption[]; pageStarts: number[]; effect: CaptionEffectName | "none" }> = ({
  captions,
  pageStarts,
  effect,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { caption: L } = useLayout();
  const ms = (frame / fps) * 1000;

  const pages = useMemo<Page[]>(() => {
    const bounds = [...pageStarts, captions.length];
    return pageStarts.map((a, i) => {
      const words = captions.slice(a, bounds[i + 1]);
      const next = captions[bounds[i + 1]];
      const end = Math.min(next ? next.startMs : Infinity, words[words.length - 1].endMs + LINGER_MS);
      return {
        startMs: words[0].startMs,
        durationMs: end - words[0].startMs,
        tokens: words.map((w) => ({ text: w.text, fromMs: w.startMs, toMs: w.endMs })),
      };
    });
  }, [captions, pageStarts]);

  const page = pages.find((p) => ms >= p.startMs && ms < p.startMs + p.durationMs);
  if (!page || effect === "none") return null;
  const Word = CAPTION_EFFECTS[effect].component;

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
        left: L.side,
        right: L.side,
        bottom: L.bottom,
        display: "flex",
        justifyContent: "center",
        fontFamily,
      }}
    >
      <div
        style={{
          textAlign: "center",
          fontSize: L.font,
          fontWeight: 900,
          lineHeight: 1.2,
          color: "white",
          WebkitTextStroke: `${L.stroke}px black`,
          paintOrder: "stroke fill",
          textShadow: "0 6px 18px rgba(0,0,0,0.45)",
          transform: `scale(${interpolate(enter, [0, 1], [0.85, 1])})`,
          opacity: enter,
        }}
      >
        {page.tokens.map((t, i) => (
          <Word
            key={i}
            text={t.text}
            active={ms >= t.fromMs && ms < t.toMs}
            spoken={ms >= t.toMs}
            sinceStart={frame - Math.round((t.fromMs / 1000) * fps)}
          />
        ))}
      </div>
    </div>
  );
};

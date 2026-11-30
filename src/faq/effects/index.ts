import type React from "react";
import { PopBanner } from "./banners/pop";
import type { BannerProps } from "./banners/shared";
import { SlideBanner } from "./banners/slide";
import { WipeBanner } from "./banners/wipe";
import { BoxWord } from "./captions/box";
import { HighlightWord } from "./captions/highlight";
import { PopWord } from "./captions/pop";
import type { CaptionEffect } from "./captions/shared";

/**
 * Text effects a clip can choose from (see src/faq/styles.ts). To add one, drop a file in
 * banners/ or captions/ and register it here; the FaqEffects composition in Studio shows them all.
 */
export const BANNER_EFFECTS = {
  wipe: { label: "Wipe — blocks wipe in from the left (reference look)", component: WipeBanner },
  pop: { label: "Pop — sticker-like bounce and tilt", component: PopBanner },
  slide: { label: "Slide — blocks rise from a mask, calm", component: SlideBanner },
} satisfies Record<string, { label: string; component: React.FC<BannerProps> }>;

export const CAPTION_EFFECTS = {
  highlight: { label: "Highlight — spoken word turns yellow", component: HighlightWord },
  pop: { label: "Pop — each word bumps up, spoken words stay yellow", component: PopWord },
  box: { label: "Box — spoken word on a red box", component: BoxWord },
} satisfies Record<string, { label: string; component: CaptionEffect }>;

export type BannerEffectName = keyof typeof BANNER_EFFECTS;
export type CaptionEffectName = keyof typeof CAPTION_EFFECTS;

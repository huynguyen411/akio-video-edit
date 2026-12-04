import { BANNER_EFFECTS, CAPTION_EFFECTS, type BannerEffectName, type CaptionEffectName } from "./effects";
import library from "./library.generated.json";
import type { MusicName } from "./music";

/** The look of one clip: pick a name from src/faq/music.ts and src/faq/effects/index.ts. */
export type ClipStyle = {
  music: MusicName;
  banner: BannerEffectName;
  /** "none" turns the captions off. */
  caption: CaptionEffectName | "none";
};

const isBanner = (n: string): n is BannerEffectName => n in BANNER_EFFECTS;
const isCaption = (n: string): n is CaptionEffectName | "none" => n === "none" || n in CAPTION_EFFECTS;

/**
 * Used when the user doesn't pick a style. Set in the faq-shorts skill's config.json
 * ("defaults"), copied here by the skill's scripts/sync_assets.py.
 */
export const DEFAULT_STYLE: ClipStyle = {
  music: library.defaults.music,
  banner: isBanner(library.defaults.banner) ? library.defaults.banner : "wipe",
  caption: isCaption(library.defaults.caption) ? library.defaults.caption : "highlight",
};

/**
 * Per-clip overrides; anything left out uses DEFAULT_STYLE. Clips made with the skill's short.py
 * carry their chosen style in clips.json instead, which wins over everything here.
 */
export const CLIP_STYLES: Record<string, Partial<ClipStyle>> = {
  FaqQ06: { music: "serene-view" },
};

/** Overrides for every clip whose id starts with the prefix (one per source livestream). */
export const BATCH_STYLES: Record<string, Partial<ClipStyle>> = {
  Faq2711: { music: "serene-view" }, // Thu 6, 27.11 livestream
};

const batchStyle = (id: string): Partial<ClipStyle> =>
  Object.entries(BATCH_STYLES).find(([prefix]) => id.startsWith(prefix))?.[1] ?? {};

export const styleFor = (id: string, chosen?: Partial<ClipStyle>): ClipStyle => ({
  ...DEFAULT_STYLE,
  ...batchStyle(id),
  ...CLIP_STYLES[id],
  ...chosen,
});

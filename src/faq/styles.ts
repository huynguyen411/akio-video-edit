import { BANNER_EFFECTS, CAPTION_EFFECTS, type BannerEffectName, type CaptionEffectName } from "./effects";
import library from "./library.generated.json";
import type { MusicName } from "./music";

/** The look of one clip: pick a name from src/faq/music.ts and src/faq/effects/index.ts. */
export type ClipStyle = {
  music: MusicName;
  banner: BannerEffectName;
  caption: CaptionEffectName;
};

const isBanner = (n: string): n is BannerEffectName => n in BANNER_EFFECTS;
const isCaption = (n: string): n is CaptionEffectName => n in CAPTION_EFFECTS;

/**
 * Used when the user doesn't pick a style. Set in the faq-shorts skill's config.json
 * ("defaults"), copied here by scripts/faq/sync_assets.py.
 */
export const DEFAULT_STYLE: ClipStyle = {
  music: library.defaults.music,
  banner: isBanner(library.defaults.banner) ? library.defaults.banner : "wipe",
  caption: isCaption(library.defaults.caption) ? library.defaults.caption : "highlight",
};

/** Per-clip overrides; anything left out uses DEFAULT_STYLE. */
export const CLIP_STYLES: Record<string, Partial<ClipStyle>> = {
  FaqQ06: { music: "serene-view" },
};

export const styleFor = (id: string): ClipStyle => ({ ...DEFAULT_STYLE, ...CLIP_STYLES[id] });

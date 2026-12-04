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

/** A clip's style: what the user chose in the skill (stored in clips.json), the rest from DEFAULT_STYLE. */
export const styleFor = (chosen?: Partial<ClipStyle>): ClipStyle => ({ ...DEFAULT_STYLE, ...chosen });

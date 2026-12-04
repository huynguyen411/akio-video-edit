import { BANNER_EFFECTS, CAPTION_EFFECTS, type BannerEffectName, type CaptionEffectName } from "./effects";
import type { MusicName } from "./music";
import { SETTINGS } from "./settings";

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
 * Used when a clip didn't choose a style: the faq-shorts skill's config.json -> defaults.
 */
export const DEFAULT_STYLE: ClipStyle = {
  music: SETTINGS.defaults.music,
  banner: isBanner(SETTINGS.defaults.banner) ? SETTINGS.defaults.banner : "wipe",
  caption: isCaption(SETTINGS.defaults.caption) ? SETTINGS.defaults.caption : "highlight",
};

/** A clip's style: what the user chose in the skill (stored in clips.json), the rest from DEFAULT_STYLE. */
export const styleFor = (chosen?: Partial<ClipStyle>): ClipStyle => ({ ...DEFAULT_STYLE, ...chosen });

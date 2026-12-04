import config from "../../.claude/skills/faq-shorts/config.json";
import type { Presenter } from "./types";

/**
 * Show settings, read straight from the faq-shorts skill's config.json (nothing is copied).
 * Change them there; the code holds no show details of its own.
 */
export const SETTINGS = {
  /** Folder under public/ holding clips and library media. */
  media: config.media,
  /** Name tag for clips that don't set their own; null = none. */
  presenter: (config.presenter ?? null) as Presenter | null,
  /** Style for clips that didn't choose one. */
  defaults: config.defaults,
  /** Sample text for the FaqEffects gallery. */
  gallerySample: config.gallerySample,
};

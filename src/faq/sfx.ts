import { staticFile } from "remotion";

export type SfxName = "whoosh" | "pop" | "ding" | "page-turn";

/** Remotion's hosted effects, fetched at render time (rendering needs internet). */
const BUILT_IN: Record<SfxName, string> = {
  whoosh: "https://remotion.media/whoosh.wav",
  pop: "https://remotion.media/mouse-click.wav",
  ding: "https://remotion.media/ding.wav",
  "page-turn": "https://remotion.media/page-turn.wav",
};

export type SfxSet = Record<SfxName, string>;

/**
 * Sound effects for a clip. A file of the same name in the faq-shorts skill's assets/sfx/
 * replaces the built-in; short.py records those per clip in clips.json (`sfx`).
 */
export const sfxFor = (local: Partial<Record<SfxName, string>> = {}): SfxSet =>
  Object.fromEntries(
    (Object.keys(BUILT_IN) as SfxName[]).map((n) => [n, local[n] ? staticFile(local[n]) : BUILT_IN[n]]),
  ) as SfxSet;

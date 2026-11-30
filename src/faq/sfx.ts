import { staticFile } from "remotion";
import library from "./library.generated.json";

/**
 * Sound effects. A file in the faq-shorts skill's asset library (assets/sfx/whoosh.wav, pop,
 * ding, page-turn) replaces the matching built-in; otherwise Remotion's hosted effect is used
 * (fetched at render time, so rendering needs internet).
 */
const local: Record<string, string> = library.sfx;
const pick = (name: string, remote: string) => (local[name] ? staticFile(local[name]) : remote);

export const SFX = {
  whoosh: pick("whoosh", "https://remotion.media/whoosh.wav"),
  pop: pick("pop", "https://remotion.media/mouse-click.wav"),
  ding: pick("ding", "https://remotion.media/ding.wav"),
  pageTurn: pick("page-turn", "https://remotion.media/page-turn.wav"),
};

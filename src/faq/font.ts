import { loadFont } from "@remotion/google-fonts/BeVietnamPro";

/** All of the font's character sets (Latin, Latin Extended, Vietnamese), so any language shows. */
export const { fontFamily } = loadFont("normal", {
  weights: ["700", "800", "900"],
});

import { HIGHLIGHT, type CaptionEffect } from "./shared";

/** The word being spoken turns yellow (karaoke). */
export const HighlightWord: CaptionEffect = ({ text, active }) => (
  <span style={{ color: active ? HIGHLIGHT : "white", whiteSpace: "pre-wrap" }}>{text}</span>
);

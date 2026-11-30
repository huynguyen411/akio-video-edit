import type React from "react";

/** One word of the current caption line, with its timing relative to now. */
export type WordProps = {
  text: string;
  /** The word is being spoken right now. */
  active: boolean;
  /** The word has already been spoken (for effects that keep past words coloured). */
  spoken: boolean;
  /** Frames since this word started (negative before it starts); drives per-word animation. */
  sinceStart: number;
};

export type CaptionEffect = React.FC<WordProps>;

export const HIGHLIGHT = "#FFE14D";
export const RED = "#D7262E";

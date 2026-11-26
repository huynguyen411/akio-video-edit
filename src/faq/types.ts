import type { Caption } from "@remotion/captions";

export type FaqClipProps = {
  /** Question shown at the top, one entry per line. */
  title: string[];
  /** Trimmed clip in public/, e.g. "faq/clips/q01.mp4". */
  src: string;
  durationInFrames: number;
  /** Frames (in the clip) where a pause was cut out — used to alternate zoom. */
  cuts: number[];
  /** Word-level captions, relative to the clip start. */
  captions: Caption[];
};

export type FaqClipEntry = FaqClipProps & { id: string };

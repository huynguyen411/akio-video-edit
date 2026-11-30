import type { Caption } from "@remotion/captions";
import type { ClipStyle } from "./styles";

/** One photo tile on a slide; it pops in while the point is being said. */
export type InsertItem = {
  /** Clip second at which this item pops in (usually when the word is spoken). */
  at: number;
  /** Photo in public/, e.g. "faq/images/mat-ngu.jpg". */
  image: string;
  label: string;
};

/** A full-screen stock clip that cuts away from the doctor while he keeps talking. */
export type BrollCutaway = {
  kind: "broll";
  /** Clip seconds the cutaway is on screen (clamped to the clip end). */
  from: number;
  to: number;
  /** Trimmed, silent clip in public/, e.g. "faq/broll/mat-ngu.mp4". */
  src: string;
  /** Headline: first line white-on-red, second line red-on-white. */
  banner: string[];
  /** Where the headline sits; pick the side that keeps faces clear. Default "top". */
  bannerAt?: "top" | "bottom";
};

/** A full-screen paper-texture slide with a red ribbon title and photo tiles. */
export type SlideCutaway = {
  kind: "slide";
  from: number;
  to: number;
  title: string;
  /** Show a periodic-table style "Mg / Magie" tile above the photos. */
  mineral?: boolean;
  items: InsertItem[];
};

export type Cutaway = BrollCutaway | SlideCutaway;

export type Presenter = { name: string; role: string };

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
  /** Indexes into `captions` where each on-screen caption line starts (phrase boundaries). */
  pageStarts: number[];
  /** Full-screen B-roll and slides; see src/faq/cutaways.ts. */
  cutaways: Cutaway[];
  /** Name tag shown near the start; omit for the livestream doctor, null for no tag. */
  presenter?: Presenter | null;
  /** Music and text effects; see src/faq/styles.ts. */
  style: ClipStyle;
};

export type FaqClipEntry = Omit<FaqClipProps, "cutaways" | "style"> & { id: string };

import type { Caption } from "@remotion/captions";
import type { MusicTrack } from "./music";
import type { SfxName } from "./sfx";
import type { ClipStyle } from "./styles";

/** One photo tile on a slide; it pops in while the point is being said. */
export type InsertItem = {
  /** Clip second at which this item pops in (usually when the word is spoken). */
  at: number;
  /** Photo in public/, e.g. "faq/images/mat-ngu.jpg". */
  image: string;
  label: string;
};

/** Full-screen footage or a photo that cuts away from the speaker while they keep talking. */
export type BrollCutaway = {
  kind: "broll";
  /** Clip seconds the cutaway is on screen (clamped to the clip end). */
  from: number;
  to: number;
  /**
   * Silent video or a photo (.jpg/.png/.webp) in public/, e.g. "faq/broll/mat-ngu.mp4" or
   * "faq/clips/Faq2711Q03/images/dau-phu.jpg". Photos get a slow push-in.
   */
  src: string;
  /** Video only: second of the source to start from (default 0). */
  start?: number;
  /** Video only: playback speed; below 1 stretches a source that is shorter than the cutaway. */
  rate?: number;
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
  /** Trimmed clip in public/, e.g. "faq/clips/Faq2711Q03/faq2711q03.mp4". */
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
  /** The chosen music's file and level, resolved by the skill's short.py. */
  track?: MusicTrack | null;
  /** Sound effects replaced by files in the skill's assets/sfx/, resolved by short.py. */
  sfx?: Partial<Record<SfxName, string>>;
};

export type FaqClipEntry = Omit<FaqClipProps, "cutaways" | "style"> & {
  id: string;
  /** Frame size from the chosen ratio; older clips without it are 1080x1920. */
  width?: number;
  height?: number;
  /** Style chosen for this clip in the skill's edit.json. */
  style?: Partial<ClipStyle>;
};

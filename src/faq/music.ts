import { SETTINGS } from "./settings";

export type MusicTrack = {
  /** Path in public/, or null for no music. */
  file: string | null;
  /** Bed level under the voice: 0.13 sits it roughly 13-18 dB below speech. */
  volume: number;
};

/** A track name from the faq-shorts skill's assets/music/, or "none". */
export type MusicName = string;

/**
 * The bed for a clip. Clips cut with the skill carry their track (file + volume from the
 * track's JSON) in clips.json; for older clips the file is derived from the name.
 */
export const musicFor = (name: MusicName, track?: MusicTrack | null): MusicTrack =>
  track ?? (name === "none" ? { file: null, volume: 0 } : { file: `${SETTINGS.media}/music/${name}.mp3`, volume: 0.13 });

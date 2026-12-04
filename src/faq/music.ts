import library from "./library.generated.json";

export type MusicTrack = {
  /** Path in public/, or null for no music. */
  file: string | null;
  credit: string;
  mood: string;
  /** Bed level under the voice: 0.13 sits it roughly 13-18 dB below speech. */
  volume: number;
};

/**
 * Background music a clip can choose from (see src/faq/styles.ts). Tracks come from the
 * faq-shorts skill's asset library (.claude/skills/faq-shorts/assets/music/), synced by
 * the skill's scripts/sync_assets.py into public/faq/music/ and library.generated.json.
 */
export const MUSIC: Record<string, MusicTrack> = {
  ...library.music,
  none: { file: null, credit: "No music", mood: "voice only", volume: 0 },
};

export type MusicName = string;

export const musicFor = (name: MusicName): MusicTrack => {
  const track = MUSIC[name];
  if (!track) {
    throw new Error(
      `Unknown music "${name}". Choices: ${Object.keys(MUSIC).join(", ")}. ` +
        "Add a track to .claude/skills/faq-shorts/assets/music/ and run .claude/skills/faq-shorts/scripts/sync_assets.py.",
    );
  }
  return track;
};

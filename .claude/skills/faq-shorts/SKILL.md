---
name: faq-shorts
description: Turn a long Q&A / FAQ livestream (one expert answering viewer questions) into one vertical 1080x1920 short per question, in this repo's house style — pause-trimmed talking head, phrase captions, full-screen B-roll cutaways with red/white headlines, paper slides, SFX and a music bed. Use when the user wants to cut, style, fix or re-render FAQ shorts, choose or add background music or text effects, add a new FAQ livestream, or roll the style out to more clips.
---

# FAQ shorts

For a raw video that is already ONE question + answer (no splitting), use the **faq-single** skill; it reuses everything here.

Pipeline: **transcribe → pick questions → choose style → cut → plan cutaways → source assets → preview → render (only when the user says so)**.
Everything for one source video lives under a video name (`faq` today) in `asset/<name>/` (raw, git-ignored) and `public/<name>/` (served via `staticFile`).

| Piece | File |
|---|---|
| Transcription (faster-whisper, word timestamps) | `scripts/faq/tx.py` |
| Cutting, framing, loudness, captions | `scripts/faq/cut.py` |
| Questions: id, title lines, source `parts` | `scripts/faq/spec.json` |
| Caption spelling fixes (phrase → replacement) | `scripts/faq/fixes.json` |
| Name check on the finished clips | `scripts/faq/pii_check.py` |
| Generated clip data (captions, cuts, pageStarts) | `src/faq/clips.json` — never hand-edit |
| Cutaways per clip (hand-authored) | `src/faq/cutaways.ts` |
| Re-time cutaways after a re-cut | `scripts/faq/retime.py` |
| Style per clip: music + text effects | `src/faq/styles.ts` |
| **Asset library — the user drops music / SFX / B-roll / photos here** | `.claude/skills/faq-shorts/assets/{music,sfx,broll,images}/` (see its `README.md`) |
| Sync the library into the project | `scripts/faq/sync_assets.py` → `src/faq/library.generated.json` |
| Sourcing mode + default style when the user doesn't choose | `.claude/skills/faq-shorts/config.json` |
| Stock search / file lookup helpers | `.claude/skills/faq-shorts/scripts/pexels_search.js`, `scripts/faq/pexels_resolve.py` |
| Music choices | `src/faq/music.ts` (library tracks + `none`) |
| Text effect library (choices) | `src/faq/effects/banners/*.tsx`, `src/faq/effects/captions/*.tsx`, registered in `src/faq/effects/index.ts` |
| Effect gallery for choosing | `FaqEffects` composition in Studio (`src/faq/FaqEffects.tsx`) |
| Composition | `src/faq/FaqShort.tsx`, `Cutaway.tsx`, `Captions.tsx`, `QuestionHeader.tsx`, `sfx.ts`, `types.ts` |

## Hard rules

- **No customer PII, ever.** Viewer names go only in the git-ignored `asset/<name>/resources/names.json` (`{"blank": [...], "check": [...]}`) and the transcript. Never in spec titles, `fixes.json`, `cutaways.ts`, captions, banners, commit messages or chat summaries. `parts` must skip the host reading out names. Run `pii_check.py` after every cut.
- **Ask before downloading** anything (stock footage, photos, music): list filename, source URL, licence and approximate size, then wait for a yes. Prefer Pexels (video/photos) and Mixkit (music), both free licences.
- Don't bypass Cloudflare/bot challenges on stock sites. For Pexels video, probe the public CDN directly with HEAD requests: `https://videos.pexels.com/video-files/{id}/{id}-hd_1080_1920_{fps}fps.mp4` (try fps 24/25/30/50/60, and `hd_1080_2048`).
- **Preview first, render later.** After changes, show the clip in Remotion Studio (`.claude/launch.json` → `studio`, URL `http://localhost:3000/FaqQ03?frame=N`) and let the user review. Run `npx remotion render` only when the user asks for the render.
- Commit only when the user asks. Media (`*.mp4/*.mp3/*.wav` in `public/`, all of `asset/`) is git-ignored; photos in `public/<name>/images/*.jpg` are committed.

## Style rules (learned from user feedback — keep them)

- **Framing**: wide, not tight. `cut.py` crops `CROP_W=820` px of the 1920 source (per-clip `cropX` in the spec — the livestream uses 450 — otherwise centred; any landscape resolution is scaled to 1080 tall first, portrait sources fill the frame). Zoom on jump cuts is a gentle eased punch (`PUNCH 1.04`, `EASE_FRAMES 14`) plus a slow 1→1.03 drift. Never snap or punch hard.
- **Jump cuts must not look choppy.** `cut.py` removes pauses > `GAP`, then (a) never leaves a shot shorter than `MIN_SHOT = 2.0 s` between two cuts: it keeps the shorter neighbouring pause instead, only within one `parts` entry so skipped name readouts never come back; and (b) dissolves every remaining join over `DISSOLVE = 6` frames, using frames from the removed pause so speech timing is untouched. If the user still sees a jump, look for two joins close together (print the join times) before tuning anything else; covering a join with a cutaway also hides it.
- **Captions**: one short phrase per line (3–7 words, ≤30 chars), 56 px, word highlight. Fillers ("thì, ạ, à, ờ, nhé, cái, vâng ạ, nói chung là…") and stutters are dropped from captions only (audio untouched). Lines break at punctuation/pauses, never inside a two-syllable word (PMI + `COMPOUNDS` in `cut.py`). If a word is mis-transcribed, add it to `fixes.json`; if unsure of the right word, ask — don't guess medical terms.
- **Illustrations are real photos / footage, not icons**, and they never cover the speaker's face. Use full-screen cutaways (the speaker keeps talking underneath):
  - `broll`: 3–5 s stock clip + two-block headline (line 1 white on red, line 2 red on white), ALL CAPS, ≤ ~16 chars per line.
  - `slide`: crumpled-paper background, red ribbon title, 2–4 photo tiles that pop in as each point is spoken (`at` = the word's time). `mineral: true` adds the Mg tile (make a similar tile for other nutrients if needed).
- **Headlines never cover faces.** For every B-roll check where faces are (see Verify) and set `bannerAt: "top"` (default, y≈160) or `"bottom"` (just above captions).
- Question header fades out during cutaways and back in on the speaker.
- **Audio**: speech at −14 LUFS; music bed (chosen per clip, see Style options) loops under everything at the track's `volume` (0.13 ≈ 13–18 dB under the voice) with 1 s fade-in / 1.5 s fade-out; SFX: whoosh on B-roll cuts and the title, page-turn on slides, pop per photo tile, ding on the mineral tile. Built-in SFX are remote (`remotion.media`), so rendering needs internet (also for Google Fonts); a file named `whoosh`/`pop`/`ding`/`page-turn` in the asset library's `sfx/` replaces the built-in.
- Aim for a cutaway roughly every 8–15 s, tied to concrete nouns the speaker says (symptoms, foods, actions, outcomes). Leave the speaker on screen for the opening hook and for advice moments.

## Style options (let the user choose)

Each clip's look is a `ClipStyle` = `{ music, banner, caption }`. The default for every clip comes from `config.json` → `defaults` (change it there, then run the sync; `src/faq/styles.ts` reads it); put per-clip overrides in `CLIP_STYLES`, e.g. `FaqQ05: { music: "none", caption: "box" }`. At the start of a rollout (or whenever the user asks about the look), show the options and ask which to use; open the `FaqEffects` composition in Studio so they can see every text effect playing side by side.

| Option | Choices today | Where |
|---|---|---|
| `music` | every track in the asset library's `music/` (today: `your-breath`, calm piano), plus `none` | `assets/music/` → `src/faq/music.ts` |
| `banner` (B-roll headline animation) | `wipe` (reference look), `pop` (sticker bounce), `slide` (rises from a mask, calm) | `src/faq/effects/banners/` |
| `caption` (word effect) | `highlight` (spoken word yellow), `pop` (word bumps up, spoken words stay yellow), `box` (spoken word on a red box) | `src/faq/effects/captions/` |

Read the live lists rather than this table; they grow as the user adds files. Always run `python -I -X utf8 scripts/faq/sync_assets.py` first, then read `src/faq/library.generated.json` (music with credit/mood, sfx, broll, images) and `src/faq/effects/index.ts`.

### Asset library (user-supplied media)

`.claude/skills/faq-shorts/assets/` is a drop folder: the user adds files, the sync makes them choices — no code edits.

| Folder | Becomes | Use as |
|---|---|---|
| `music/` (.mp3 .wav .m4a .ogg .flac, optional `<name>.json` with `credit`, `mood`, `volume`) | `public/faq/music/<name>.mp3`, normalised to −14 LUFS | `music: "<name>"` in `styles.ts` |
| `sfx/` (.wav .mp3 .ogg) | `public/faq/sfx/<name>.*` | replaces built-ins named `whoosh`, `pop`, `ding`, `page-turn` |
| `broll/` (.mp4 .mov …) | raw copy in `asset/faq/broll/<name>.*` | trim to `public/faq/broll/` per cutaway, then `broll("<name>")` |
| `images/` (.jpg .png .webp) | `public/faq/images/<name>.jpg`, ≤1080 px wide | `img("<name>")` in slide items |

`<name>` is the file name lower-cased with non-alphanumerics turned into dashes (`Upbeat Morning.mp3` → `upbeat-morning`). When planning cutaways, **prefer the user's own B-roll and photos from the library** before proposing stock downloads. When the user says they added files, run the sync and report what it found (and anything with no licence `credit`). Audio/video in the library is git-ignored; images, JSON and the README are committed.

### Asset sourcing: what happens when the user doesn't choose

Set in `.claude/skills/faq-shorts/config.json` → `assetSourcing` (the sync copies it into `library.generated.json`). If the user names a mode in chat for this run, that wins.

| Mode | Style (music / banner / caption) | B-roll & photos |
|---|---|---|
| `auto-search` (**default**) | `config.json` → `defaults` | 1. Library and earlier downloads (`broll`, `brollReady`, `images` in `library.generated.json`). 2. For the gaps, search Pexels yourself, pick the best candidates from a contact sheet, resolve files and sizes, then ask **once** for the whole batch (one table: cutaway, file id, what it shows, size, licence). Download only after the yes. |
| `library-only` | `defaults` | Never go online. Use the library and earlier downloads only; where nothing fits a cutaway, keep the speaker on screen (or make a text-only point with an existing photo). Say which cutaways were skipped for lack of media. |
| `ask` | ask the user | Show both modes above and let them pick. |

Rules for every mode:
- The user's choice always wins over `defaults` (style per clip in `src/faq/styles.ts` → `CLIP_STYLES`).
- Searching is fine without asking; **downloading always needs the user's yes in chat**, even in `auto-search` — a setting in this skill is not that yes. One batch approval per rollout is the goal: never trickle single-file requests.
- Stay within `maxDownloadsPerClip`. Prefer reusing anything already downloaded over a near-duplicate.
- Music is never searched for unless the user asks for new music or the default track is missing.
- If search is blocked (challenge page, no network), fall back to `library-only` and say so.

Helpers:
- Search: paste `.claude/skills/faq-shorts/scripts/pexels_search.js` (edit `QUERIES`) into `javascript_tool` on a pexels.com tab in the built-in browser. Returns ids, slugs and thumbnail URLs.
- Contact sheet: `curl` each thumbnail with `?auto=compress&w=240` into the scratchpad, label with `drawtext`, `hstack`/`vstack`, then look at it.
- Files and sizes for the approval table: `python -I scripts/faq/pexels_resolve.py v:<videoId> p:<photoId> ...` (HEAD requests only, downloads nothing).
- After the yes: download raw video into `asset/faq/broll/<slug>.mp4` and photos into `public/faq/images/<slug>.jpg`, trim, run the sync, then the face check.

**Adding a music track yourself**: propose 2–3 tracks (title, artist, source, licence, mood, size) and download only after a yes, straight into `assets/music/<name>.mp3` with a `<name>.json` (credit, mood, `volume: 0.13`), then sync. Check the bed by ear in Studio; adjust `volume` in the JSON and re-sync.

**Adding a text effect**: copy the closest file in `effects/banners/` (a `React.FC<BannerProps>` that renders inside `BannerStack` with `blockStyle`) or `effects/captions/` (a `CaptionEffect` that renders one word from `{ text, active, spoken, sinceStart }`), register it in `effects/index.ts` with a one-line label, then check it in the `FaqEffects` gallery. Keep the house colours (red `#D7262E`, white, yellow `#FFE14D`) unless the user asks otherwise.

## Workflow

### 1. Transcribe (once per source, ~1 h CPU)
```bash
ffmpeg -i asset/faq/original/Original.mp4 -vn -ac 1 -ar 16000 audio.wav
python scripts/faq/tx.py audio.wav asset/faq/resources/transcript.json large-v3-turbo
```

### 2. Pick questions → `scripts/faq/spec.json`
Read the transcript, find each question and its full answer. Each entry: `{"id": "FaqQ15", "title": ["line 1", "line 2"], "parts": [[startSec, endSec], ...]}`. Titles are a short rewrite of the question (no names). Use several `parts` to skip name readouts and digressions.

### 3. Cut
```bash
python -I -X utf8 scripts/faq/cut.py asset/faq/original/Original.mp4 asset/faq/resources/transcript.json scripts/faq/spec.json public/faq/clips src/faq/clips.json [FaqQ02]
python -I -X utf8 scripts/faq/pii_check.py public/faq/clips asset/faq/resources/names.json
```
`CAPTIONS_ONLY=1` regenerates captions/pageStarts without re-encoding (after editing `fixes.json` or caption logic). It refuses (prints `SKIPPED`) for clips whose cut timing no longer matches their mp4 — e.g. after `MIN_SHOT`/`GAP` changes — because the captions would drift; re-cut those clips instead. Optional spec field `presenter: {name, role}` (or `null`) sets the name tag; the livestream doctor is the default.

**Re-cutting a clip that already has cutaways** shifts its timing (e.g. when `MIN_SHOT` keeps a pause). Snapshot before, re-time after, then check each B-roll clip is still at least as long as its cutaway (re-trim with more `-t`, or slow it with `setpts=1.5*PTS`, if not):
```bash
python -I -X utf8 scripts/faq/retime.py save  FaqQ03 "$S/snap.json"
python -I -X utf8 scripts/faq/cut.py ... FaqQ03
python -I -X utf8 scripts/faq/retime.py apply FaqQ03 "$S/snap.json"
``` Compositions `FaqQxx` are registered automatically from `clips.json` in `src/Root.tsx`.

### 4. Plan cutaways → `src/faq/cutaways.ts`
Read the clip's captions in `src/faq/clips.json` (times are clip seconds). Draft a table for the user: time range, kind, headline / slide title, what the footage or photo should show. Typically 8–12 B-roll + 1–2 slides for a 2-min clip. Cutaways must not overlap; the last may use `to: 999` (clamped to the end).

### 5. Source assets (after the user approves the list)
- Raw downloads → `asset/faq/broll/<slug>.mp4`, `asset/faq/music/`. Photos → `public/faq/images/<slug>.jpg` (≈1080 px wide is plenty).
- Trim each B-roll to a silent vertical clip **at least as long as its cutaway** (+0.3 s; pick `-ss` where the action is best). If the source is too short, slow it down (`setpts=1.5*PTS,` at the front of `-vf`) rather than letting it run out:
```bash
ffmpeg -y -ss 1 -i asset/faq/broll/X.mp4 -t 6.3 -an -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30" -c:v libx264 -crf 20 -pix_fmt yuv420p public/faq/broll/X.mp4
```
- Finding media: Pexels search pages work in the built-in browser (`fetch('/search/videos/<q>/?orientation=portrait')` from a pexels.com tab, regex out `/video/<slug>-<id>/` or `/photo/<slug>-<id>/`). Build a labelled contact sheet of small thumbnails in the scratchpad, pick, then ask. Newer videos use non-standard file names: resolve them with `curl -sI https://www.pexels.com/download/video/<id>/` and read `Location`.
- Check the asset library first (`library.generated.json` → `broll`, `images`); stock downloads only fill the gaps.
- Music: see Style options.

### 6. Verify, then preview in Studio
1. `npx tsc --noEmit` and `npx eslint src`.
2. **Face check**: grab frames at 0.5 s and 3 s of each trimmed B-roll into one grid and look where faces are; choose `bannerAt` per cutaway.
3. Render stills at points inside each cutaway (late in it — the push-in zoom is strongest there) and on the speaker, stack them into one image and inspect:
```bash
npx remotion still FaqQ02 "$S/x$f.png" --frame=$f --scale=0.3 --log=error   # S = scratchpad dir
ffmpeg -y $(for f in $FRAMES; do echo "-i $S/x$f.png"; done) -filter_complex "hstack=inputs=N" "$S/grid.png"
```
Look for: text on faces, slide content off-centre, header visible over a cutaway, caption lines splitting words.
4. If the user flags a moment, strip frames across it: `ffmpeg -ss T -i public/faq/clips/qNN.mp4 -vf "trim=end_frame=10,scale=180:-2,tile=10x1" -frames:v 1 strip.png`.
5. Open the clip in Studio for the user (reload the tab after a re-cut; it can cache the old clip) and stop there until they approve.

### 7. Render and confirm (only when the user asks)
```bash
npx remotion render FaqQ02 out/faq/FaqQ02.mp4 --log=error; echo "exit=$?"; ls -la out/faq/FaqQ02.mp4
```
A failed render can leave the old file in place: always check `exit=0` **and** a fresh timestamp. Run `pii_check.py` on the clip (copy just that clip into a scratch dir to keep it fast). Spot-check audio (`ffmpeg -i out.mp4 -af volumedetect -f null -`): quiet passages should sit well above silence once music is in. Then send the MP4 to the user.

## Adding a different livestream
Copy the pattern under a new name (`asset/<name>/`, `public/<name>/`, `src/<name>/` or reuse `src/faq` with new data). Things that are source-specific and must be revisited: `cropX` in the spec and `TOP` in `cut.py` (where the speaker sits), `presenter` in the spec (name tag), `FILLERS`/`COMPOUNDS`/`fixes.json` if the language or vocabulary differs, the music track, and the reference style in `asset/<name>/reference/`.

## Gotchas
- `interpolate` throws on non-finite input ranges — never seed frame variables with `-Infinity`.
- Renders time out (`delayRender`) when offline because fonts and SFX are fetched remotely; check connectivity and retry.
- A `fixes.json` rule that is a single syllable can wreck other words (`"triển": "triền"` turned every "phát triển" into "phát triền"); make fixes multi-word phrases and grep all clips' captions after adding one.
- Keep `clips.json` generated; put anything hand-authored (cutaways) in `cutaways.ts`, which `Root.tsx` merges in by id.

---
name: faq-shorts
description: Edit one question video (cut from a livestream by the faq-single skill) into a styled short in this repo's house style — pause-trimmed talking head, phrase captions, full-screen B-roll (video or photo) with red/white headlines, paper slides, SFX and a music bed — in the ratio the user picks (9:16, 4:5, 1:1, 16:9). Takes the question as its argument (e.g. Faq2711Q03). Use when the user wants to edit, style, fix or re-render a FAQ short, add B-roll, music or text effects, or change a short's ratio, captions or on-screen text.
---

# FAQ shorts — one question video → a styled short

**Argument: the question video to edit** — an id (`Faq2711Q03`), a file name, or a path to `asset/<name>/questions/<id>.mp4`. Those videos (plus `<id>.json` transcript and `<id>.spec.json`) come from the **faq-single** skill; if the livestream isn't cut yet, do that first. With no argument, run `short.py list` and ask which one.

Flow: **make the edit folder → ask the choices → cut → B-roll in (user's files and/or download) → plan cutaways → preview → user reviews → render only after the user approves.**

`K=.claude/skills/faq-shorts`; run Python as `python3 -I -X utf8`. Everything goes through `$K/scripts/short.py <command> <id>`:

| Command | Does |
|---|---|
| `list` | every question video available, with title and whether it has an edit folder |
| `init <id>` | creates the edit folder and `edit.json`, prints the status (safe to re-run) |
| `status <id>` | the choices so far and the files in `broll/` |
| `cut <id>` | talking-head clip in the chosen ratio + captions → `public/faq/clips/<id>/`, `src/faq/clips.json`; a re-cut moves the clip's cutaways so they stay on the same words |
| `trim <id> <from> <to>` | leaves out a stretch (a repeat, a slip), given in the short's own time as seen in Studio (`0:03 0:05`); snaps to whole words, prints the words removed, re-cuts. `--list`, `--undo`, `--clear` |
| `media <id>` | every video/photo in `broll/` → fitted to the ratio, silent, 30 fps → `public/faq/clips/<id>/{broll,images}/`, prints each file's length |
| `render <id>` | final MP4 on the GPU → `asset/<name>/shorts/<id>/<id>.mp4`; checks exit code and a fresh file |

## Layout for one short

| Piece | Path |
|---|---|
| Edit folder (git-ignored) | `asset/<name>/shorts/<id>/` |
| User's B-roll: videos **and** photos, any names | `asset/<name>/shorts/<id>/broll/` |
| Choices | `asset/<name>/shorts/<id>/edit.json` |
| Final render | `asset/<name>/shorts/<id>/<id>.mp4` |
| Clip + prepared media (served to Remotion) | `public/faq/clips/<id>/<slug>.mp4`, `broll/<slug>.mp4`, `images/<slug>.jpg` |
| Captions, cuts, size, chosen style (generated — never hand-edit) | `src/faq/clips.json` |
| Cutaways (hand-authored) | `src/faq/cutaways.ts` → `CUTAWAYS["<id>"]` |
| Caption spelling fixes | `$K/fixes.json` |
| Shared library: music, SFX, shared B-roll/photos | `$K/assets/` (see its README), synced by `$K/scripts/sync_assets.py` |

`asset/` and `public/faq/clips` may be symlinks to an external drive; don't create, remove or re-point them. If one is a broken link, the drive isn't mounted: ask the user.

## Settings (no show details in the code)
The scripts and the Remotion code are generic; everything specific to this show lives in the skill. The Remotion code reads `config.json` directly (`src/faq/settings.ts`), so a change takes effect at once:

| Setting | Where |
|---|---|
| Default name tag (`presenter`), media folder under `public/` (`media`), shared B-roll folder (`sharedBroll`), language (`language`), suggested style (`defaults`), effects-gallery text (`gallerySample`), stock limits | `$K/config.json` |
| Caption rules per language: filler words, line-break words, two-syllable words, Whisper language | `$K/languages/<language>.json` |
| Caption spelling fixes | `$K/fixes.json` |
| Music, SFX, shared B-roll and photos | `$K/assets/` → prepared into `public/<media>/` by `sync_assets.py` |

For another presenter, change `presenter`. For another language, copy `languages/vi.json` to `languages/<code>.json`, fill in its lists and set `language`. Never put these values back into the code.

## Hard rules
- **No customer PII, ever.** Viewer names live only in the git-ignored `asset/<name>/resources/names.json`. Never in titles, headlines, `fixes.json`, `cutaways.ts`, commits or chat — report "a viewer name at 12.3 s", never the name.
- **Ask, don't assume** the choices in step 2. Defaults in `config.json` are only what you suggest first.
- **Downloads need the user's yes in chat**, as one batch (file, source, licence, size). Choosing "download" in step 2 is not that yes.
- **Never render before the user has reviewed the preview** and said to render. Every change after that goes back to preview first.
- **Always use the GPU** (Mac: VideoToolbox / MLX; Windows: NVENC, Quick Sync or AMF / CUDA — see "GPU"); fall back to the CPU only when the GPU path fails, and say so.
- Commit only when the user asks. `asset/`, `public/` and `scripts/` are git-ignored: media, clips, photos and specs stay local.

## Workflow

### 1. Make the edit folder
```bash
python3 -I -X utf8 $K/scripts/short.py init <id>
```
Tell the user the folder and that they can drop their own B-roll videos and photos into `…/shorts/<id>/broll/` at any time.

### 2. Ask the choices (AskUserQuestion), then write them into `edit.json`
Before asking, read the live options: run `sync_assets.py` (it prints the music tracks with mood and credit, sound effects, shared B-roll and photos), then read `src/faq/effects/index.ts` (caption and headline effects). Offer to open the `FaqEffects` composition in Studio so the user can see every effect playing.

First question set:
1. **Ratio** — `9:16` (TikTok/Reels/Shorts), `4:5` (feed), `1:1` (square), `16:9` (YouTube).
2. **B-roll** — `own` (I'll add files to the folder), `auto` (find and download, one approval), `mix` (mine first, download the gaps), `none` (speaker only).
3. **Caption style** — each effect in `CAPTION_EFFECTS` (`highlight`, `pop`, `box` today) or `none`.
4. **Music** — each library track (with its mood) or `none`.

Second question set — **the text in the video**:
1. **Header (question) text** — show the title lines from `edit.json` (written by faq-single); keep, or the user types new lines. Two short lines, no names.
2. **Name tag** — the livestream's doctor (`"default"`), none (`null`), or another name/role.
3. **Headline effect** for B-roll banners — each effect in `BANNER_EFFECTS` (`wipe`, `pop`, `slide`).
(The B-roll headline wording itself is approved with the cutaway plan in step 5.)

Write the answers into `edit.json` (keys `ratio`, `broll`, `caption`, `music`, `title`, `presenter`, `banner`).

### 3. Cut
```bash
python3 -I -X utf8 $K/scripts/short.py cut <id>
python3 -I -X utf8 $K/scripts/pii_check.py asset/<name>/resources/names.json public/faq/clips/<id>/
```
It prints `raw -> trimmed, ranges, cuts, WxH mode`. Framing modes: `fill` (source covers the frame, cropped), `framed` (landscape source in 9:16), `pillar` (portrait source in 16:9: whole shot over a blurred copy). If the face sits badly, set `cropX` / `cropY` (0 = top, default 0.3) in `edit.json`, or force `"fit": "pillar"` to keep the whole shot, and cut again.

**Repeats and slips.** Read the captions for a question read out twice, a restarted sentence or a slip, and point them out to the user. When the user asks to cut a stretch ("cut 0:03 to 0:05"):
```bash
python3 -I -X utf8 $K/scripts/short.py trim <id> 0:03 0:05
```
Times are the short's current timeline (what Studio shows), so several trims are given one at a time, each after the last. It prints the words it removed — tell the user, and check the join in a still. Removals are stored in `edit.json` → `remove` (seconds of the question video), so later re-cuts and ratio changes keep them. Cutaways move with the words; one whose words were all removed is flagged `WARNING` — fix or delete it. A cutaway that starts on the join hides the jump.

### 4. Get the B-roll in
Read the clip's captions in `src/faq/clips.json` (clip seconds) and list the concrete things said (symptoms, foods, actions, outcomes) — those are the shots needed.
- **own / mix**: give the user that shot list and the folder path, and wait until they say the files are in.
- **auto / mix (gaps)**: search Pexels yourself (see "Finding stock media"), build a contact sheet, pick, then ask **once** for the batch. After the yes, download straight into `…/shorts/<id>/broll/`.
- **none**: skip to step 5 and use slides with existing library photos only where they help.

Then prepare everything in the folder:
```bash
python3 -I -X utf8 $K/scripts/short.py media <id>
```
Look at what came in: a contact sheet of the user's files (frames at 0.5 s and 3 s of each video, each photo) — you need to see them to place them. Also check where faces are, for `bannerAt`.

### 5. Plan cutaways → `src/faq/cutaways.ts`
Draft a table for the user: time range, kind (`broll` video / `broll` photo / `slide`), headline or slide title, which file. Prefer the user's own files, then the library, then downloads. Rhythm: a cutaway every 8–15 s, tied to what's being said; keep the speaker on screen for the opening hook and advice moments. Show the table; adjust until the user is happy with the text, then write it:
```ts
const m = own("Faq2711Q03");
Faq2711Q03: [
  { kind: "broll", from: 3.1, to: 7.0, src: m.video("dau-phu"), banner: ["ĐẬU NÀNH VÀ", "GIỚI TÍNH?"] },
  { kind: "broll", from: 8.0, to: 11.7, src: m.photo("noi-tiet"), banner: ["TỐT CHO", "NỘI TIẾT TỐ NỮ"], bannerAt: "bottom" },
  { kind: "slide", from: 64.9, to: 76.3, title: "ĐẬU TƯƠNG LÊN MEN", items: [{ at: 65.0, image: m.photo("natto"), label: "Natto" }] },
],
```
Video cutaways: `start` (seconds into the source) picks the best moment; if the source is shorter than the cutaway, set `rate` below 1 (e.g. 0.7) rather than letting it run out — `media` printed each length. Cutaways must not overlap; the last may use `to: 999`.

### 6. Check, then preview — and stop for the user's review
1. `npx tsc --noEmit` and `npx eslint src`.
2. Stills inside each cutaway (late in it) and on the speaker, stacked into one image, and look: text on faces, header over a cutaway, captions splitting words, anything cut off at this ratio.
```bash
npx remotion still <id> "$S/x$f.png" --frame=$f --scale=0.3 --gl=angle --log=error   # S = scratchpad
```
3. Open the clip in Studio (`.claude/launch.json` → `studio`, then `http://localhost:3000/<id>`; reload after a re-cut).
4. **Ask the user to review it** and say what to change (text, cutaways, stretches to trim, style). Apply changes, preview again. Do not render until they say to.

### 7. Render (only after the user approves)
```bash
python3 -I -X utf8 $K/scripts/short.py render <id> > "$S/render.log" 2>&1
python3 -I -X utf8 $K/scripts/pii_check.py asset/<name>/resources/names.json asset/<name>/shorts/<id>/<id>.mp4
```
Run it in the background (about 0.7 s per second of video on the GPU). It needs internet (Google Fonts, built-in SFX). Spot-check audio (`ffmpeg -i out.mp4 -af volumedetect -f null -`), then send the MP4 to the user.

## Style rules (learned from user feedback — keep them)
- **Framing**: wide, not tight. Zoom on jump cuts is a gentle eased punch (`PUNCH 1.04`, `EASE_FRAMES 14`) plus a slow 1→1.03 drift. Never snap or punch hard.
- **Jump cuts must not look choppy.** `cut.py` removes pauses > `GAP`, never leaves a shot shorter than `MIN_SHOT = 2.0 s` (keeps the shorter neighbouring pause instead), and dissolves every remaining join over `DISSOLVE = 6` frames using frames from the removed pause. If the user still sees a jump, look for two joins close together first; a cutaway over a join also hides it.
- **Captions**: one short phrase per line (3–7 words, ≤30 chars), word effect as chosen. Fillers ("thì, ạ, à, ờ, nhé, cái, vâng ạ, nói chung là…") and stutters are dropped from captions only. Lines break at punctuation/pauses, never inside a two-syllable word (PMI over the whole livestream + `COMPOUNDS`). Mis-heard word → add a multi-word phrase to `fixes.json` (a single syllable can wreck other words), then grep all captions. If unsure of a medical term, ask.
- **Illustrations are real photos / footage, not icons**, and never cover the speaker's face. Headlines (`broll`): two blocks, line 1 white on red, line 2 red on white, ALL CAPS, ≤ ~16 chars per line; `bannerAt: "top"` or `"bottom"` — whichever keeps faces clear. Slides: paper background, red ribbon title, 2–4 photo tiles popping in as each point is spoken (`at` = the word's time); `mineral: true` adds the Mg tile.
- The question header fades out during cutaways and back in on the speaker.
- **Audio**: speech at −14 LUFS; the music bed loops under everything at the track's `volume` (0.13) with 1 s fade-in / 1.5 s fade-out; whoosh on B-roll and the title, page-turn on slides, pop per tile, ding on the mineral tile.
- **Other ratios**: 9:16 keeps the reference layout exactly. 4:5, 1:1 and 16:9 put a compact header in the top-left corner and scale captions, headlines, name tag and slide tiles to fit (`src/faq/layout.ts`). Check the stills at that ratio: the header can sit over the head in square/landscape crops — move `cropY` or the header, don't shrink the text further.

## Finding stock media (auto / mix)
- Search: paste `$K/scripts/pexels_search.js` (edit `QUERIES`) into `javascript_tool` on a pexels.com tab in the built-in browser; or `fetch('/search/videos/<q>/?orientation=portrait')` from such a tab (use `landscape` for 16:9). Don't bypass Cloudflare/bot challenges.
- Contact sheet: `curl` each thumbnail with `?auto=compress&w=240` into the scratchpad, label with `drawtext`, `hstack`/`vstack`, look at it.
- Files and sizes for the approval table: `python3 -I $K/scripts/pexels_resolve.py v:<videoId> p:<photoId> ...` (HEAD requests only).
- Stay within `maxDownloadsPerClip` (`config.json`); reuse anything already in the library.
- If search is blocked, say so and continue with the user's files and the library.
- New music only when the user asks: propose 2–3 tracks (title, artist, source, licence, mood, size), download after a yes into `$K/assets/music/<name>.mp3` with a `<name>.json` (credit, mood, `volume: 0.13`), then sync.

## Adding a text effect
Copy the closest file in `src/faq/effects/banners/` (a `React.FC<BannerProps>` inside `BannerStack` with `blockStyle`) or `src/faq/effects/captions/` (a `CaptionEffect` for one word), register it in `src/faq/effects/index.ts` with a one-line label, check it in the `FaqEffects` gallery. Keep the house colours (red `#D7262E`, white, yellow `#FFE14D`) unless asked otherwise.

## GPU
| Step | macOS (Apple Silicon) | Windows / Linux | Fallback |
|---|---|---|---|
| Cut, media (`scripts/gpu.py`) | VideoToolbox decode + `h264_videotoolbox` | NVENC (`-hwaccel cuda` + `h264_nvenc`), else Quick Sync `h264_qsv`, else AMF `h264_amf` — the first that test-encodes | `CUT_CPU=1` or a failed encode → libx264 |
| Name check | MLX `large-v3-turbo` (~13 s per clip) | faster-whisper `large-v3-turbo` on CUDA (NVIDIA only) | faster-whisper `small` on the CPU |
| Render | `--gl=angle --hardware-acceleration=if-possible --video-bitrate=8M` (in `short.py render`) | same | drop the flags |
| Stills | `--gl=angle` | same | – |

Bitrates: 12 Mbps for the talking-head clip, 8 Mbps for B-roll. `cut` and `media` print `encoder: …`; tell the user when it says libx264. Windows needs an ffmpeg build with the GPU encoders on `PATH` (e.g. gyan.dev "full") and, for the CUDA name check, the NVIDIA libraries the faq-single skill lists. On Windows run Python as `python` if `python3` isn't found.

Always pass `--video-bitrate` when hardware-encoding (VideoToolbox ignores `--crf`). Don't pipe a render into `head` (it can kill the render); log to a file. Run `cut` for one clip at a time — each run rewrites `clips.json`.

## Gotchas
- `CAPTIONS_ONLY=1` before `short.py cut` regenerates captions without re-encoding (after `fixes.json` edits); it prints `SKIPPED` when the cut timing changed — re-cut then.
- `interpolate` throws on non-finite input ranges — never seed frame variables with `-Infinity`.
- Renders time out (`delayRender`) when offline (fonts and SFX are remote).
- Studio can cache an old clip after a re-cut: reload the tab.
- Old clips (`FaqQ01`–`FaqQ14`, cut straight from the first livestream) have no `width`/`height` in `clips.json` and stay 1080×1920.

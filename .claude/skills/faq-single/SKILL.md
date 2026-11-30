---
name: faq-single
description: Turn ONE raw FAQ video (a single question and its answer, landscape or phone-portrait) into one vertical 1080x1920 short in the faq-shorts house style, without splitting it into several questions. Use when the user brings a new raw video that is already one Q&A, or asks to edit/style a single FAQ recording rather than a long multi-question livestream.
---

# FAQ single video

Same look and rules as the **faq-shorts** skill (`.claude/skills/faq-shorts/SKILL.md`) — read it first and follow its hard rules (no customer PII, ask before downloading, preview in Studio before rendering, commit only when asked), style rules, style options, asset library and sourcing mode. This skill only replaces its "split the livestream into questions" part: one raw video in, one short out.

| Piece | File |
|---|---|
| Raw video + its transcript (git-ignored) | `asset/faq/singles/<slug>/raw.mp4`, `transcript.json`, optional `names.json` |
| One-entry spec (id, title, parts, cropX, presenter) | `scripts/faq/spec-<slug>.json` |
| Set-up / transcript / cut helper | `scripts/faq/single.py` |
| Output | `public/faq/clips/faq-<slug>.mp4`, entry `Faq-<slug>` in `src/faq/clips.json` (Studio composition `Faq-<slug>`) |
| Cutaways | `src/faq/cutaways.ts` under the key `"Faq-<slug>"` |

`<slug>` is lowercase-with-dashes, named after the topic (e.g. `vitamin-d-tre-em`), never after a person.

## Workflow

### 1. Put the video in place and transcribe
Ask the user for the file if they haven't given a path. Copy it to `asset/faq/singles/<slug>/raw.mp4` (keep the original extension if not mp4), then:
```bash
python -I -X utf8 scripts/faq/single.py init <slug>          # large-v3-turbo; slow on CPU (~6 min per 10 min of video)
```
Run it in the background for anything over a few minutes. Use the `small` model only for a quick test; its Vietnamese is poor ("Má D" for Magie).

### 2. Read it and fill in the spec
```bash
python -I -X utf8 scripts/faq/single.py text <slug>
```
Edit `scripts/faq/spec-<slug>.json`:
- **title**: two short lines rewriting the question (no names), like the livestream titles.
- **parts**: `init` covers first word → last word. Trim greetings / sign-offs / off-topic bits by splitting into several `[start, end]` ranges. **If the question is read out with a viewer's name, start after it** (and add the name to `names.json` `blank`/`check` in the singles folder). Do not split into several shorts; if the answer runs past ~3 minutes, tell the user and offer to trim digressions with `parts`, not to split.
- **cropX** (landscape only): left edge of the 820-px-wide area shown, in the source scaled to 1080 tall. Default is centred. Grab a frame (`ffmpeg -ss 10 -i raw.mp4 -frames:v 1 -vf scale=-2:1080 f.png`), find the speaker's centre x, set `cropX = x - 410`.
- **presenter**: `{"name": "...", "role": "..."}` for the speaker's name tag (it's the expert, not a customer), or `null` for no tag. Leave it out only for the livestream doctor. Ask the user if you don't know who is speaking.
- Portrait (phone) videos fill the frame; `cropX` is ignored. Check in stills that the question header doesn't cover the speaker's face; if it does, tell the user (the header position is shared, so changing it affects every clip).

### 3. Cut, check names
```bash
python -I -X utf8 scripts/faq/single.py cut <slug>
mkdir -p "$S/pii" && cp public/faq/clips/faq-<slug>.mp4 "$S/pii/q-<slug>.mp4" \
  && python -I -X utf8 scripts/faq/pii_check.py "$S/pii" asset/faq/resources/names.json
```
(`pii_check.py` scans files named `q*.mp4` in a folder; copy the clip into a scratch folder under that name. Also pass the single's own `names.json` if it has one.) Fix mis-heard words in `scripts/faq/fixes.json` as multi-word phrases, then `CAPTIONS_ONLY=1 python … single.py cut <slug>`.

### 4. Style, cutaways, assets, preview, render
Exactly as faq-shorts steps 4–7 and its Style options / Asset sourcing sections, using the composition id `Faq-<slug>`:
- Style: per-clip overrides in `src/faq/styles.ts` → `CLIP_STYLES["Faq-<slug>"]`; otherwise `config.json` defaults.
- Cutaways: `CUTAWAYS["Faq-<slug>"]` in `src/faq/cutaways.ts`, from the clip's captions in `clips.json`.
- Assets: library and earlier downloads first; then search per the sourcing mode; one approval batch.
- Preview `http://localhost:3000/Faq-<slug>` in Studio; render `npx remotion render Faq-<slug> out/faq/Faq-<slug>.mp4` only when the user asks.

## Notes
- Any resolution works: landscape sources are scaled to 1080 tall first; portrait sources are scaled/cropped to 1080×1920.
- Re-cutting a clip that already has cutaways: use `scripts/faq/retime.py save/apply Faq-<slug>` around the cut (see faq-shorts).
- `CAPTIONS_ONLY=1` refuses to update a clip whose timing no longer matches its mp4 (e.g. after the cutting rules changed) and prints `SKIPPED`; re-cut that clip instead.

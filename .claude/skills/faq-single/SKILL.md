---
name: faq-single
description: Split a raw FAQ / Q&A livestream into one raw video per question — transcribe it with Whisper, pick each question's time range, and cut it (cut only — no reframing, captions, effects or pause trimming; the source's resolution and orientation are kept). The outputs are the source clips the faq-shorts skill styles later. Use when the user brings a new raw livestream and wants it transcribed and cut into per-question videos.
---

# FAQ single — livestream → one raw video per question

Input: one raw livestream. Output: one plain cut per question, plus that cut's own transcript and a ready spec, for the **faq-shorts** skill to style later. Nothing else happens to the video: no 1080×1920 reframing, captions, cutaways, music, loudness or pause trimming.

All scripts live in this skill's `scripts/` folder:

| Script | Does |
|---|---|
| `scripts/transcribe.py <video> <out_dir> [model]` | Whisper with word timestamps → `transcript.json` + `readable.txt` (GPU: MLX on Mac, CUDA on NVIDIA; CPU fallback) |
| `scripts/split.py <video> <questions.json> <transcript.json> <out_dir> [--names names.json] [ID ...]` | Cuts each question (joining its `parts`), on the GPU (VideoToolbox on Mac; NVENC / Quick Sync / AMF on Windows) → `<id>.mp4`, `<id>.json`, `<id>.spec.json`, `index.json` |

Layout for a livestream named `<name>` (e.g. `thu6-27-11`, lowercase-with-dashes, named after the date/show, never a person):

| Piece | Path |
|---|---|
| Raw livestream (git-ignored) | `asset/<name>/original/<file>` |
| Transcript, readable text, viewer names (git-ignored) | `asset/<name>/resources/transcript.json`, `readable.txt`, `names.json` |
| Question list: id, title, parts (committed, no names) | `scripts/faq/spec-<name>.json` |
| Per-question cuts (git-ignored) | `asset/<name>/questions/<id>.mp4` + `<id>.json` + `<id>.spec.json`, `index.json` |

`asset/` can be a normal folder in the project or, optionally, a symlink to another drive (on this Mac it links to an external SSD to save internal space). The scripts don't care which. Don't create, remove or re-point that link yourself. If `asset/` is a broken link, the drive isn't mounted: ask the user rather than creating a local folder in its place. On exFAT drives macOS adds `._*` sidecar files; ignore them.

## Hard rules
- **No customer PII, ever.** Viewer names go only in the git-ignored `asset/<name>/resources/names.json` (`{"blank": [...], "check": [...]}`) and the transcript. Never in titles, ids, the spec, commit messages or chat — when reporting, say "a viewer name at 12.3 s", never the name. `parts` must skip the host reading a viewer's name out.
- **Always use the GPU** (see "GPU per platform"). The scripts fall back to the CPU only when the GPU path fails, and print that; tell the user when it happens.
- Cut only. Don't add reframing, captions or any styling here — that's faq-shorts.
- Commit only when the user asks (only the spec and this skill are committable; all media and transcripts are git-ignored).

## Workflow
`S=.claude/skills/faq-single/scripts`; always run Python as `python3 -I -X utf8` (on Windows the command is usually `python`; the bash lines work in Git Bash, which Claude Code uses there).

### 1. Put the livestream in place
Ask for the file path if the user hasn't given one. Copy (don't move) it to `asset/<name>/original/`. Check it with `ffprobe` (duration, resolution, audio stream) and the free space where `asset/` really lives (`df -h asset/`): the cuts together take roughly the size of the original.

### 2. Transcribe (once per livestream; minutes on the GPU)
```bash
python3 -I -X utf8 $S/transcribe.py "asset/<name>/original/<file>" asset/<name>/resources > "$SCRATCH/tx.log" 2>&1
```
Run it in the background. The first log line must name a GPU backend — `backend mlx (GPU)` on a Mac, `backend faster-whisper CUDA (GPU)` on Windows/NVIDIA. If it says CPU (or `GPU transcription failed`), the GPU setup is missing (see "GPU per platform") — tell the user before letting an hour-long CPU run continue. Default model `large-v3-turbo` (the only one cached; others download a few hundred MB — ask first). `small` is for quick tests only; its Vietnamese is poor.

### 3. Pick the questions → `scripts/faq/spec-<name>.json`
Read `readable.txt` (and `transcript.json` for exact word times). For each viewer question find where the question starts and where the answer ends:
```json
[{"id": "Faq2711Q01", "title": ["52 tuổi tóc bạc nhiều", "nên bổ sung vi chất gì?"], "parts": [[190.6, 439.8]]}]
```
- **id**: `Faq<DDMM>Q<NN>` in the order asked.
- **title**: two short lines rewriting the question, no names (faq-shorts uses it as the header).
- **parts**: source seconds, increasing. Start after the host reads out the viewer's name; split into several ranges to drop names, greetings, ads or off-topic digressions. When an answer comes back later in the stream, add that range too (it's joined in order). Start ~0.3 s before the first word, end ~0.5 s after the last.
- Add every viewer name you hear to `names.json` (`blank` = always blank out, `check` = look again).
- Optional `presenter` / `cropX` keys are passed through to the spec faq-shorts uses.
Show the user the list (id, title, duration) and let them adjust before cutting.

### 4. Cut
```bash
python3 -I -X utf8 $S/split.py "asset/<name>/original/<file>" scripts/faq/spec-<name>.json \
  asset/<name>/resources/transcript.json asset/<name>/questions \
  --names asset/<name>/resources/names.json [Faq2711Q02 ...] > "$SCRATCH/split.log" 2>&1
```
Run it in the background for a whole livestream (on a Mac about 10 s per minute of output: 5 min of cuts took 45 s). The first log line says which encoder it picked. Each line prints `id: duration, parts`; it warns `(expected …)` if a cut came out the wrong length and `NAME? at …s` if a kept word matches `names.json`. For each `NAME?`, look at that question's `<id>.json` around that time and fix `parts` (then re-cut just that id). Re-running with IDs only re-cuts those; `index.json` keeps the rest.

Each part is widened into the surrounding silence — up to 0.3 s before (`--pad`) and 1.5 s after (`--pad-end`) — so the first and last words aren't clipped and the answer ends with a breath; it never reaches a word outside the part, so a cut that starts right after another word (e.g. a viewer name) stays tight there — check those by ear and move the spec boundary if a word is clipped. `--pad 0 --pad-end 0` cuts exactly.

Output per question: `<id>.mp4` (H.264, source resolution and fps, AAC 256k), `<id>.json` (transcript re-timed to clip seconds), `<id>.spec.json` (`parts: [[0, duration]]`).

### 5. Check and hand over
- Spot-check a few cuts: first and last second (`ffmpeg -ss 0 -t 2` / `-sseof -2`) — no clipped word at either end, no viewer name.
- Report to the user: number of questions, total minutes, where the files are, any fallbacks or name flags. Don't paste names.
- To style a question, go to **faq-shorts**: its `cut.py` takes `<id>.mp4`, `<id>.json` and the spec (copy `<id>.spec.json` into `scripts/faq/`, where `cut.py` finds `fixes.json`).

## GPU per platform
| | Transcribe (`transcribe.py`) | Cut (`split.py`) |
|---|---|---|
| macOS, Apple Silicon | MLX (`pip install mlx-whisper`) | VideoToolbox `h264_videotoolbox` |
| Windows/Linux, NVIDIA | faster-whisper on CUDA, float16 (`pip install faster-whisper nvidia-cublas-cu12 nvidia-cudnn-cu12`; needs a recent NVIDIA driver) | NVENC `h264_nvenc` with CUDA decode |
| Windows, Intel / AMD GPU | CPU only (faster-whisper has no GPU path for them) | Quick Sync `h264_qsv` / AMF `h264_amf` |
| Anything else | faster-whisper on the CPU, int8 | libx264 CRF 16 |

- Both scripts pick automatically: `split.py` test-encodes a few frames with each GPU encoder and uses the first that works (an encoder listed by ffmpeg can still lack the hardware or driver).
- Windows needs an ffmpeg build with those encoders (e.g. the gyan.dev "full" build) on `PATH`.
- If CUDA transcription fails with a missing `cublas64_12.dll` / `cudnn_ops64_9.dll`, the pip NVIDIA libraries aren't on the DLL path; add their `bin` folders under `site-packages/nvidia/*/bin` to `PATH`, or the script will fall back to the CPU.
- The `large-v3-turbo` model downloads once per machine (MLX and faster-whisper use different copies, each a few hundred MB to ~1.6 GB) — tell the user before the first run on a new machine.

## Gotchas
- Phone livestreams are often HEVC portrait with extra data/cover streams; `split.py` keeps only the first video and audio stream and re-encodes to H.264 so Remotion and ffmpeg read it easily.
- Seeking is frame-accurate because the cut re-encodes; stream-copy (`-c copy`) would snap to keyframes and clip words, so don't switch to it.
- `SPLIT_CPU=1` forces libx264 (CRF 16); `TX_BACKEND=cpu` forces faster-whisper.

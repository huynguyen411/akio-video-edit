"""Cut a raw livestream into one raw video per question. Cut only: no reframing, no captions,
no pause trimming, no loudness - each output keeps the source's resolution, orientation and fps.

usage: python -I -X utf8 split.py <video> <questions.json> <transcript.json> <out_dir>
                                  [--names names.json] [--pad 0.3] [--pad-end 1.5] [ID ...]

<questions.json>: [{"id": "Faq2711Q01", "title": ["line 1", "line 2"], "parts": [[start, end], ...]}, ...]
  (source seconds; several parts are joined in order - use them to skip viewer names and digressions;
  any other keys, e.g. presenter/cropX, are passed through).
Only the listed IDs are cut when given.

--pad (default 0.3 s) widens both ends of each part, --pad-end (default 1.5 s) the end of the last one, so the first
and last words aren't clipped and the answer has room to breathe - but only into silence: it stops 0.05 s short of the neighbouring word outside
the part (so a viewer name read just before a question is never pulled in), and a part that starts
or ends inside a word is widened to take that whole word. --pad 0 --pad-end 0 cuts the parts exactly.

Per question, in <out_dir>:
  <id>.mp4        the cut, H.264 on the GPU: VideoToolbox (macOS), else NVENC / Quick Sync / AMF
                  (Windows/Linux, first that works); SPLIT_CPU=1 or a GPU failure -> libx264
  <id>.json       the transcript of just that cut, re-timed to clip seconds (same format as transcript.json)
  <id>.spec.json  a one-entry spec with parts [[0, duration]], ready for faq-shorts' cut.py
and <out_dir>/index.json listing every question cut so far.

--names: {"blank": [...], "check": [...]} - flags kept words that match a listed name. Only the
question id and clip time are printed, never the name itself.
"""
import argparse, json, os, re, subprocess, sys, unicodedata

ap = argparse.ArgumentParser(usage=__doc__)
ap.add_argument("video")
ap.add_argument("questions")
ap.add_argument("transcript")
ap.add_argument("out_dir")
ap.add_argument("--names")
ap.add_argument("--pad", type=float, default=0.3)
ap.add_argument("--pad-end", type=float, default=1.5)
ap.add_argument("ids", nargs="*")
a = ap.parse_intermixed_args()

os.makedirs(a.out_dir, exist_ok=True)
questions = json.load(open(a.questions, encoding="utf-8"))
if a.ids:
    missing = set(a.ids) - {q["id"] for q in questions}
    if missing:
        sys.exit(f"not in {a.questions}: {', '.join(sorted(missing))}")
    questions = [q for q in questions if q["id"] in a.ids]
tx = json.load(open(a.transcript, encoding="utf-8"))
all_words = sorted((w for seg in tx["segments"] for w in seg["words"]), key=lambda w: w["s"])
GAP = 0.05


def pad_parts(parts):
    """Widen each part into the silence around it (see --pad); never into a word outside the part."""
    if a.pad <= 0 and a.pad_end <= 0:
        return parts
    out = []
    for i, (s, e) in enumerate(parts):
        end_pad = a.pad_end if i == len(parts) - 1 else a.pad  # long tail only after the answer's last part
        inside = [w for w in all_words if s <= (w["s"] + w["e"]) / 2 <= e]
        if not inside:
            out.append([s, e])
            continue
        before = [w for w in all_words if (w["s"] + w["e"]) / 2 < s]
        after = [w for w in all_words if (w["s"] + w["e"]) / 2 > e]
        floor = before[-1]["e"] + GAP if before else 0.0
        ceil = after[0]["s"] - GAP if after else src_dur
        ns = min(s, max(inside[0]["s"] - a.pad, floor))
        ne = max(e, min(inside[-1]["e"] + end_pad, ceil))
        if out and ns < out[-1][1]:  # don't overlap the previous part
            ns = out[-1][1]
        out.append([round(max(0.0, ns), 3), round(min(src_dur, ne), 3)])
    return out


def probe(path, entries):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", entries,
                          "-of", "json", path], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


src_info = probe(a.video, "stream=bit_rate:format=duration")
src_dur = float(src_info["format"]["duration"])
src_bps = int(src_info["streams"][0].get("bit_rate") or 8_000_000)
# H.264 needs more bits than the HEVC phones record in; never go below 10 Mbps so later steps start clean.
v_bitrate = max(10_000_000, int(src_bps * 1.6))


def norm(t):
    t = unicodedata.normalize("NFC", t.lower())
    return re.sub(r"[^\w\s]", " ", t).split()


names = []
if a.names:
    nd = json.load(open(a.names, encoding="utf-8"))
    names = [n for n in (norm(x) for x in nd.get("blank", []) + nd.get("check", [])) if n]


def slice_transcript(parts):
    """Words whose midpoint lies inside a part, re-timed to clip seconds; one segment per source segment per part."""
    segs, offset = [], 0.0
    for s0, e0 in parts:
        for seg in tx["segments"]:
            if seg["end"] < s0 or seg["start"] > e0:
                continue
            words = []
            for w in seg["words"]:
                if s0 <= (w["s"] + w["e"]) / 2 <= e0:
                    words.append({"w": w["w"], "s": round(max(w["s"], s0) - s0 + offset, 3),
                                  "e": round(min(w["e"], e0) - s0 + offset, 3)})
            if words:
                segs.append({"start": words[0]["s"], "end": words[-1]["e"],
                             "text": "".join(w["w"] for w in words), "words": words})
        offset += e0 - s0
    return {"language": tx.get("language"), "segments": segs}


def name_hits(clip_tx):
    words = [(t, w["s"]) for seg in clip_tx["segments"] for w in seg["words"] for t in norm(w["w"])]
    toks = [t for t, _ in words]
    hits = []
    for n in names:
        for i in range(len(toks) - len(n) + 1):
            if toks[i:i + len(n)] == n:
                hits.append(round(words[i][1], 1))
    return sorted(set(hits))


# GPU encoders, tried in order; the first that can encode a test frame is used.
# (name, decode args, encode args). Windows/Linux: NVIDIA NVENC, Intel Quick Sync, AMD AMF.
def gpu_encoders():
    rate = ["-b:v", str(v_bitrate), "-maxrate", str(int(v_bitrate * 1.5)), "-bufsize", str(v_bitrate * 2)]
    if sys.platform == "darwin":
        return [("VideoToolbox", ["-hwaccel", "videotoolbox"], ["-c:v", "h264_videotoolbox"] + rate)]
    return [("NVENC (NVIDIA)", ["-hwaccel", "cuda"], ["-c:v", "h264_nvenc", "-preset", "p5"] + rate),
            ("Quick Sync (Intel)", [], ["-c:v", "h264_qsv"] + rate),
            ("AMF (AMD)", [], ["-c:v", "h264_amf"] + rate)]


CPU = ("libx264 (CPU)", [], ["-c:v", "libx264", "-crf", "16", "-preset", "medium"])


def pick_encoder():
    if os.environ.get("SPLIT_CPU") == "1":
        return CPU
    for enc in gpu_encoders():
        test = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=1080x1920:rate=30", "-frames:v", "5",
                *enc[2], "-pix_fmt", "yuv420p", "-f", "null", "-"]
        if subprocess.run(test, capture_output=True).returncode == 0:
            return enc
    print("no GPU encoder works here - using libx264 on the CPU", flush=True)
    return CPU


def encode(parts, out, enc):
    _, dec_args, enc_args = enc
    cmd = ["ffmpeg", "-v", "error", "-stats", "-y"]
    for s, e in parts:
        cmd += dec_args + ["-ss", f"{s:.3f}", "-t", f"{e - s:.3f}", "-i", a.video]
    if len(parts) == 1:
        cmd += ["-map", "0:v:0", "-map", "0:a:0"]
    else:
        chain = "".join(f"[{i}:v:0][{i}:a:0]" for i in range(len(parts)))
        cmd += ["-filter_complex", f"{chain}concat=n={len(parts)}:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]"]
    cmd += enc_args + ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out]
    return subprocess.run(cmd, stderr=subprocess.DEVNULL if not sys.stderr.isatty() else None).returncode == 0


index_path = os.path.join(a.out_dir, "index.json")
index = {q["id"]: q for q in json.load(open(index_path, encoding="utf-8"))} if os.path.exists(index_path) else {}
encoder = pick_encoder()
print(f"encoder: {encoder[0]}", flush=True)
failed = []

for q in questions:
    parts = [[max(0.0, float(s)), min(src_dur, float(e))] for s, e in q["parts"]]
    if any(e <= s for s, e in parts) or any(parts[i][0] < parts[i - 1][1] for i in range(1, len(parts))):
        print(f"{q['id']}: parts must be increasing, non-empty ranges - skipped", flush=True)
        failed.append(q["id"])
        continue
    parts = pad_parts(parts)
    want = sum(e - s for s, e in parts)
    out = os.path.join(a.out_dir, f"{q['id']}.mp4")
    ok = encode(parts, out, encoder)
    if not ok and encoder is not CPU:
        print(f"{q['id']}: {encoder[0]} encode failed - falling back to libx264 on the CPU", flush=True)
        ok = encode(parts, out, CPU)
    if not ok:
        print(f"{q['id']}: ffmpeg failed", flush=True)
        failed.append(q["id"])
        continue
    got = float(probe(out, "format=duration")["format"]["duration"])

    clip_tx = slice_transcript(parts)
    json.dump(clip_tx, open(os.path.join(a.out_dir, f"{q['id']}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    spec = {k: v for k, v in q.items() if k != "parts"}
    spec["parts"] = [[0, round(got, 2)]]
    json.dump([spec], open(os.path.join(a.out_dir, f"{q['id']}.spec.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    index[q["id"]] = {"id": q["id"], "title": q.get("title"), "duration": round(got, 2), "source_parts": parts}

    flag = "" if abs(got - want) < 0.25 else f"  (expected {want:.1f}s)"
    hits = name_hits(clip_tx) if names else []
    warn = f"  NAME? at {', '.join(f'{t}s' for t in hits)}" if hits else ""
    print(f"{q['id']}: {got:6.1f}s, {len(parts)} part(s){flag}{warn}", flush=True)

json.dump(sorted(index.values(), key=lambda x: x["id"]), open(index_path, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"done: {len(questions) - len(failed)} cut, {len(failed)} failed -> {a.out_dir}", flush=True)
sys.exit(1 if failed else 0)

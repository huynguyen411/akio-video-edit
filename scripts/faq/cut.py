"""Cut each Q&A out of the original into a vertical, pause-trimmed clip + caption data.

usage: python cut.py <original.mp4> <transcript.json> <spec.json> <public_dir> <clips_json_out> [only_id]
spec: [{"id": "FaqQ01", "title": [...], "parts": [[s, e], ...], "cropX": optional}]
"""
import json, subprocess, sys, os, re, unicodedata

FPS = 30
GAP = 0.55      # pauses longer than this are cut out
PAD = 0.14      # keep this much air around speech
DEFAULT_CROP_X = 606  # left edge of the 608px-wide 9:16 crop (doctor centred ~x=910)
DROP = 260            # px the speaker is moved down in the 1080x1920 frame
MASK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mask.png")

src, tx_path, spec_path, public_dir, out_json = sys.argv[1:6]
only = sys.argv[6] if len(sys.argv) > 6 else None
tx = json.load(open(tx_path, encoding="utf-8"))
spec = json.load(open(spec_path, encoding="utf-8"))
words_all = sorted((w for s in tx["segments"] for w in s["words"]), key=lambda w: w["s"])
FIXES = json.load(open(os.path.join(os.path.dirname(spec_path), "fixes.json"), encoding="utf-8"))
# Names to blank out of captions are customer PII, so they stay in a git-ignored file next to the transcript.
NAMES_PATH = os.path.join(os.path.dirname(tx_path), "names.json")
if os.path.exists(NAMES_PATH):
    FIXES.update({n: "" for n in json.load(open(NAMES_PATH, encoding="utf-8"))["blank"]})
FIXES = {tuple(unicodedata.normalize("NFC", k).lower().split()): v for k, v in FIXES.items()}
MAXN = max(len(k) for k in FIXES)

norm = lambda t: unicodedata.normalize("NFC", re.sub(r"[.,?!…]+$", "", t.strip())).lower()

def fix_words(words):
    """Apply phrase fixes over the word list, merging matched words into one token."""
    out, i = [], 0
    while i < len(words):
        for n in range(MAXN, 0, -1):
            key = tuple(norm(w["w"]) for w in words[i:i + n])
            if len(key) == n and key in FIXES:
                tail = re.search(r"[.,?!…]+$", words[i + n - 1]["w"].strip())
                rep = FIXES[key]
                if rep:
                    out.append({"w": rep + (tail[0] if tail else ""), "s": words[i]["s"], "e": words[i + n - 1]["e"]})
                i += n
                break
        else:
            out.append(words[i]); i += 1
    return out

existing = {c["id"]: c for c in json.load(open(out_json, encoding="utf-8"))} if os.path.exists(out_json) else {}

for q in spec:
    if only and q["id"] != only:
        continue
    ranges, words = [], []
    for ps, pe in q["parts"]:
        pw = [w for w in words_all if w["s"] >= ps - 0.05 and w["e"] <= pe + 0.15]
        words += pw
        part_ranges = []
        for w in pw:
            s, e = max(ps, w["s"] - PAD), min(pe, w["e"] + PAD)
            if part_ranges and s - part_ranges[-1][1] < GAP - 2 * PAD:
                part_ranges[-1][1] = max(part_ranges[-1][1], e)
            else:
                part_ranges.append([s, e])
        ranges += part_ranges
    ranges = [[round(s * FPS) / FPS, round(e * FPS) / FPS] for s, e in ranges]
    ranges = [r for r in ranges if r[1] - r[0] >= 2 / FPS]

    offsets, t = [], 0.0
    for s, e in ranges:
        offsets.append((s, e, t))
        t += e - s
    total = t

    def remap(x):
        for s, e, o in offsets:
            if x < s:
                return o
            if x <= e:
                return o + (x - s)
        return total

    captions = []
    for w in fix_words(words):
        text = w["w"].strip()
        if not text:
            continue
        # glue number fragments / units onto the previous token: "4" ".12" -> "4.12", "60" "%" -> "60%"
        if captions and re.match(r"^([.,]\d|%|-\d)", text):
            captions[-1]["text"] += text
            captions[-1]["endMs"] = round(remap(w["e"]) * 1000)
            continue
        captions.append({
            "text": " " + text,
            "startMs": round(remap(w["s"]) * 1000),
            "endMs": round(remap(w["e"]) * 1000),
            "timestampMs": None,
            "confidence": None,
        })
    cuts = [round(offsets[i][2] * FPS) for i in range(1, len(offsets))
            if offsets[i][0] - offsets[i - 1][1] > 0.9]

    shift = ranges[0][0] - 2
    crop_x = q.get("cropX", DEFAULT_CROP_X)
    parts, labels = [], []
    for i, (s, e) in enumerate(ranges):
        d = e - s
        f = min(0.02, d / 4)
        a, b = s - shift, e - shift
        parts.append(f"[0:v]trim={a:.4f}:{b:.4f},setpts=PTS-STARTPTS[v{i}]")
        parts.append(f"[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=t=in:d={f:.3f},afade=t=out:st={d - f:.3f}:d={f:.3f}[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    parts.append(f"{''.join(labels)}concat=n={len(ranges)}:v=1:a=1[vc][ac]")
    # Speaker is pushed down DROP px to free headroom for the question header; the gap is
    # filled with a blurred stretch of the backdrop above the head, faded into the footage.
    parts.append(f"[vc]fps={FPS},split[vf][vb]")
    parts.append(f"[vb]crop=608:140:{crop_x}:0,scale=270:480,boxblur=18:2,scale=1080:1920,eq=brightness=0.02:saturation=0.9[bg]")
    parts.append(f"[vf]crop=608:1080:{crop_x}:0,scale=1080:1920:flags=lanczos,crop=1080:{1920 - DROP}:0:0[fg]")
    parts.append(f"[1:v]format=gray,scale=1080:{1920 - DROP}[mask]")
    parts.append("[fg][mask]alphamerge[fa]")
    parts.append(f"[bg][fa]overlay=0:{DROP}:shortest=1,format=yuv420p,setsar=1[vo]")
    parts.append("[ac]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[ao]")
    fc_path = os.path.join(os.path.dirname(spec_path), f".{q['id']}.ffgraph")
    open(fc_path, "w").write(";\n".join(parts))

    num = q["id"][-2:]
    out_mp4 = os.path.join(public_dir, f"q{num}.mp4")
    if os.environ.get("CAPTIONS_ONLY"):
        pass  # keep the existing mp4, only regenerate caption data
    else:
      subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-ss", f"{shift:.3f}", "-to", f"{ranges[-1][1] + 1:.3f}", "-i", src, "-loop", "1", "-i", MASK,
        "-/filter_complex", fc_path, "-map", "[vo]", "-map", "[ao]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out_mp4,
    ], check=True)
    os.remove(fc_path)

    existing[q["id"]] = {
        "id": q["id"],
        "title": q["title"],
        "src": f"faq/clips/q{num}.mp4",
        "durationInFrames": int(total * FPS) - 1,
        "cuts": cuts,
        "captions": captions,
    }
    raw = sum(e - s for s, e in q["parts"])
    print(q["id"], f"{raw:.0f}s -> {total:.0f}s, {len(ranges)} ranges, {len(cuts)} cuts", flush=True)

json.dump(sorted(existing.values(), key=lambda c: c["id"]), open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

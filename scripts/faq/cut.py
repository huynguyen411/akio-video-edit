"""Cut each Q&A out of the original into a vertical, pause-trimmed clip + caption data.

usage: python cut.py <original.mp4> <transcript.json> <spec.json> <public_dir> <clips_json_out> [only_id]
spec: [{"id": "FaqQ01", "title": [...], "parts": [[s, e], ...],
        "cropX": optional left edge of the shown area in a 1080-tall landscape frame (default: centred),
        "presenter": optional {"name": ..., "role": ...} or null for no name tag}]
Landscape sources get the framed layout (sharp crop under the header over a blurred copy);
portrait sources fill the 9:16 frame.
"""
import json, subprocess, sys, os, re, unicodedata

FPS = 30
GAP = 0.55      # pauses longer than this are cut out
PAD = 0.14      # keep this much air around speech
CROP_W = 820          # width of the source area shown (1080 tall); wider = more zoomed out
TOP = 330             # y where the footage starts in the 1080x1920 frame, below the question header
FG_H = round(1080 * 1080 / CROP_W / 2) * 2  # footage height once scaled to 1080 wide

src, tx_path, spec_path, public_dir, out_json = sys.argv[1:6]
only = sys.argv[6] if len(sys.argv) > 6 else None
tx = json.load(open(tx_path, encoding="utf-8"))
SRC_W, SRC_H = map(int, subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", src],
    capture_output=True, text=True, check=True).stdout.strip().split(",")[:2])
PORTRAIT = SRC_H > SRC_W
SCALED_W = round(SRC_W * 1080 / SRC_H / 2) * 2  # width once a landscape source is scaled to 1080 tall
spec = json.load(open(spec_path, encoding="utf-8"))
words_all = sorted((w for s in tx["segments"] for w in s["words"]), key=lambda w: w["s"])
FIXES = json.load(open(os.path.join(os.path.dirname(spec_path), "fixes.json"), encoding="utf-8"))
# Names to blank out of captions are customer PII, so they stay in a git-ignored file next to the transcript.
NAMES_PATH = os.path.join(os.path.dirname(tx_path), "names.json")
if os.path.exists(NAMES_PATH):
    FIXES.update({n: "" for n in json.load(open(NAMES_PATH, encoding="utf-8"))["blank"]})
FIXES = {tuple(unicodedata.normalize("NFC", k).lower().split()): v for k, v in FIXES.items()}
MAXN = max(len(k) for k in FIXES)

# Spoken filler left out of the captions (the audio is untouched). Single words and phrases.
FILLERS = {("cái",), ("thì",), ("ạ",), ("à",), ("ờ",), ("ừ",), ("ừm",), ("ơ",), ("nhé",),
           ("vâng", "ạ"), ("có", "thể", "nói", "là"), ("nói", "chung", "là")}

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

def drop_fillers(words):
    """Remove filler words/phrases and immediate word repeats ("nó nó") from the caption words."""
    out, i = [], 0
    while i < len(words):
        for n in (4, 3, 2, 1):
            key = tuple(norm(w["w"]) for w in words[i:i + n])
            # "cái" is a real pronoun before đó/đấy/này/kia/gì ("những cái đó"), so keep it there.
            if key == ("cái",) and i + 1 < len(words) and norm(words[i + 1]["w"]) in {"đó", "đấy", "này", "kia", "gì"}:
                continue
            if key in FILLERS:
                tail = re.search(r"[.,?!…]+$", words[i + n - 1]["w"].strip())
                if tail and out and not re.search(r"[.,?!…]$", out[-1]["w"].strip()):  # keep sentence end
                    out[-1] = {**out[-1], "w": out[-1]["w"].rstrip() + tail[0]}
                i += n
                break
        else:
            if not (out and norm(out[-1]["w"]) == norm(words[i]["w"]) and not re.search(r"[.,?!…]$", out[-1]["w"].strip())):
                out.append(words[i])
            i += 1
    return out

# Caption line breaking: words a line should not end on, and words a new line reads well starting with.
NO_END = {"của", "các", "những", "một", "là", "có", "cho", "với", "trong", "và", "hay", "hoặc", "được", "bị",
          "đến", "từ", "để", "rằng", "mà", "như", "ở", "chúng", "rất", "đã", "sẽ", "đang", "không", "nhiều", "vào", "cái"}
GOOD_START = {"và", "nhưng", "hoặc", "tuy", "cho", "vì", "nếu", "còn", "đồng", "chẳng", "hay", "để", "khi", "mà", "nên"}
MIN_WORDS, MAX_WORDS, MAX_CHARS = 3, 7, 30

# Vietnamese words are often two syllables ("dạ dày", "dinh dưỡng"); captions hold one syllable
# per token. Syllable pairs that keep occurring together across the whole livestream are
# treated as one word, so a line never breaks between them.
import math
from collections import Counter
_syl = [norm(w["w"]) for w in words_all]
_uni, _bi = Counter(_syl), Counter(zip(_syl, _syl[1:]))
_N = len(_syl)

# Common two-syllable words the statistics above miss (too rare, or first syllable too common).
COMPOUNDS = {("đa", "số"), ("hiện", "tượng"), ("đau", "đầu"), ("đau", "nhức"), ("có", "thể"), ("đau", "khớp"),
             ("cơ", "thể"), ("sức", "khỏe"), ("vấn", "đề"), ("bổ", "sung"), ("chúng", "ta"), ("người", "ta"),
             ("quen", "thuộc"), ("chế", "phẩm"), ("tóm", "lại"), ("bài", "đăng"), ("mặt", "trời"), ("tế", "bào"), ("ung", "thư")}

def cohesion(a, b):
    a, b = norm(a), norm(b)
    if (a, b) in COMPOUNDS:
        return 5.0
    c = _bi[(a, b)]
    if c < 2:
        return 0.0
    return max(0.0, math.log(c * _N / (_uni[a] * _uni[b])))

def page_starts(caps):
    """Split caption tokens into short on-screen lines at natural phrase boundaries."""
    starts, s = [0], 0
    while s < len(caps):
        best, best_e = None, None
        for e in range(s + MIN_WORDS - 1, min(len(caps), s + MAX_WORDS)):
            chars = sum(len(c["text"]) for c in caps[s:e + 1])
            if chars > MAX_CHARS and e > s + MIN_WORDS - 1:
                break
            if e == len(caps) - 1:
                best_e = e; break
            w, nxt = caps[e]["text"].strip(), caps[e + 1]
            gap = nxt["startMs"] - caps[e]["endMs"]
            score = min(gap, 400) / 100
            score -= cohesion(caps[e]["text"], nxt["text"]) * 3
            score += {3: 1, 4: 3, 5: 3, 6: 2}.get(e - s + 1, 0)
            if re.search(r"[.?!]$", w): score += 12
            elif re.search(r"[,;:]$", w): score += 8
            if norm(nxt["text"]) in GOOD_START: score += 4
            if norm(w) in NO_END: score -= 10
            score -= max(0, chars - 22) * 0.4
            if gap > 1000 or re.search(r"[.?!]$", w):  # a long pause or sentence end always closes the line
                score += 100
            if best is None or score > best:
                best, best_e = score, e
        if best_e is None:
            best_e = s
        s = best_e + 1
        if s < len(caps):
            starts.append(s)
    return starts

existing = {c["id"]: c for c in json.load(open(out_json, encoding="utf-8"))} if os.path.exists(out_json) else {}

DISSOLVE = 6 / FPS  # length of the dissolve that hides each jump cut
MIN_SHOT = 2.0      # seconds; shorter shots between jump cuts are merged with a neighbour

def xfade_len(ranges, i):
    """Dissolve after segment i: borrowed from the removed pause, so never longer than the gap."""
    if i >= len(ranges) - 1:
        return 0.0
    gap = ranges[i + 1][0] - ranges[i][1]
    return max(1 / FPS, min(DISSOLVE, round((gap - 1 / FPS) * FPS) / FPS))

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
        # Two jump cuts close together make the head jump twice in a second, which no dissolve
        # hides. So a shot shorter than MIN_SHOT keeps its shorter neighbouring pause instead of
        # being cut. Only within one part: the gaps between parts skip content on purpose (names).
        while len(part_ranges) > 1:
            short = [i for i, (s, e) in enumerate(part_ranges) if e - s < MIN_SHOT]
            if not short:
                break
            i = short[0]
            gaps = [(part_ranges[j + 1][0] - part_ranges[j][1], j) for j in (i - 1, i) if 0 <= j < len(part_ranges) - 1]
            _, j = min(gaps)
            part_ranges[j:j + 2] = [[part_ranges[j][0], part_ranges[j + 1][1]]]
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
    for w in drop_fillers(fix_words(words)):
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

    shift = max(0.0, ranges[0][0] - 2)
    crop_x = min(max(0, q.get("cropX", (SCALED_W - CROP_W) // 2)), max(0, SCALED_W - CROP_W))
    parts, alabels = [], []
    for i, (s, e) in enumerate(ranges):
        d = e - s
        f = min(0.02, d / 4)
        a, b = s - shift, e - shift
        # Each segment's video runs a few frames into the removed pause, and those frames
        # dissolve into the next segment. The head then glides to its new position instead of
        # jumping, while the speech timing (and so the captions) stays exactly the same.
        x = xfade_len(ranges, i)
        parts.append(f"[0:v]trim={a:.4f}:{b + x:.4f},setpts=PTS-STARTPTS,fps={FPS},settb=1/{FPS}[v{i}]")
        parts.append(f"[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=t=in:d={f:.3f},afade=t=out:st={d - f:.3f}:d={f:.3f}[a{i}]")
        alabels.append(f"[a{i}]")
    prev, offset = "[v0]", 0.0
    for i in range(1, len(ranges)):
        offset += ranges[i - 1][1] - ranges[i - 1][0]
        out = "[vc]" if i == len(ranges) - 1 else f"[x{i}]"
        parts.append(f"{prev}[v{i}]xfade=transition=fade:duration={xfade_len(ranges, i - 1):.4f}:offset={offset:.4f}{out}")
        prev = out
    if len(ranges) == 1:
        parts.append("[v0]null[vc]")
    parts.append(f"{''.join(alabels)}concat=n={len(ranges)}:v=0:a=1[ac]")
    # The footage (a wider-than-9:16 crop, scaled to full width) sits below the header; the rest
    # of the frame is a blurred, slightly dimmed copy of the same shot, and the footage's top and
    # bottom edges are feathered into it.
    if PORTRAIT:
        # Already vertical: fill the frame. The question header then sits over the top of the shot.
        parts.append(f"[vc]fps={FPS},scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p,setsar=1[vo]")
    else:
        parts.append(f"[vc]fps={FPS},scale=-2:1080,crop={CROP_W}:1080:{crop_x}:0,split[vf][vb]")
        parts.append("[vb]scale=-2:1920,crop=1080:1920,boxblur=28:2,eq=brightness=-0.03:saturation=0.85[bg]")
        parts.append(f"[vf]scale=1080:{FG_H}:flags=lanczos,format=yuva420p[fgs]")
        parts.append(f"[1:v]format=gray,geq=lum='255*min(1\,min(Y/140\,(H-1-Y)/110))'[mask]")
        parts.append("[fgs][mask]alphamerge[fa]")
        parts.append(f"[bg][fa]overlay=0:{TOP}:shortest=1,format=yuv420p,setsar=1[vo]")
    parts.append("[ac]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[ao]")
    fc_path = os.path.join(os.path.dirname(spec_path), f".{q['id']}.ffgraph")
    open(fc_path, "w").write(";\n".join(parts))

    m = re.fullmatch(r"FaqQ(\d\d)", q["id"])
    fname = f"q{m[1]}.mp4" if m else re.sub(r"[^a-z0-9]+", "-", q["id"].lower()).strip("-") + ".mp4"
    out_mp4 = os.path.join(public_dir, fname)
    if os.environ.get("CAPTIONS_ONLY"):
        pass  # keep the existing mp4, only regenerate caption data
    else:
      subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-ss", f"{shift:.3f}", "-to", f"{ranges[-1][1] + 1:.3f}", "-i", src, *([] if PORTRAIT else ["-f", "lavfi", "-i", f"color=white:s=1080x{FG_H}:r={FPS}"]),
        "-/filter_complex", fc_path, "-map", "[vo]", "-map", "[ao]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out_mp4,
    ], check=True)
    os.remove(fc_path)

    old = existing.get(q["id"])
    if os.environ.get("CAPTIONS_ONLY") and old and old["durationInFrames"] != int(total * FPS) - 1:
        # The cutting rules changed since this clip's mp4 was made; new caption timing would no
        # longer match the video. Keep the old entry; re-cut the clip (without CAPTIONS_ONLY).
        print(q["id"], "SKIPPED: timing differs from its mp4 — re-cut this clip to apply new rules", flush=True)
        continue
    existing[q["id"]] = {
        "id": q["id"],
        "title": q["title"],
        "src": f"faq/clips/{fname}",
        "durationInFrames": int(total * FPS) - 1,
        "cuts": cuts,
        "captions": captions,
        "pageStarts": page_starts(captions),
        **({"presenter": q["presenter"]} if "presenter" in q else {}),
    }
    raw = sum(e - s for s, e in q["parts"])
    print(q["id"], f"{raw:.0f}s -> {total:.0f}s, {len(ranges)} ranges, {len(cuts)} cuts", flush=True)

json.dump(sorted(existing.values(), key=lambda c: c["id"]), open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

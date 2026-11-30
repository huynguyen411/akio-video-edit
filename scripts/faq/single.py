"""Set up one raw FAQ video (a single question + answer) as one short, without splitting it.

usage:
  python -I -X utf8 scripts/faq/single.py init <slug> [whisper_model]
      expects asset/faq/singles/<slug>/raw.<mp4|mov|...>; transcribes it (default model
      large-v3-turbo; "small" is faster but less accurate) and writes
      scripts/faq/spec-<slug>.json with one entry covering the whole answer.
  python -I -X utf8 scripts/faq/single.py text <slug>
      prints the transcript with timestamps, to write the title and trim the parts.
  python -I -X utf8 scripts/faq/single.py cut <slug>
      cuts the clip (wraps cut.py) into public/faq/clips/faq-<slug>.mp4 and src/faq/clips.json.

<slug> is lowercase-with-dashes; the composition id becomes Faq-<slug>.
"""
import glob, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
mode, slug = sys.argv[1], sys.argv[2]
if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
    sys.exit("slug must be lowercase letters/digits with dashes, e.g. vitamin-d-kids")
folder = f"asset/faq/singles/{slug}"
spec_path = f"{HERE}/spec-{slug}.json"
tx_path = f"{folder}/transcript.json"
raws = [p for p in glob.glob(f"{folder}/raw.*") if not p.endswith(".wav")]


def words():
    tx = json.load(open(tx_path, encoding="utf-8"))
    return sorted((w for s in tx["segments"] for w in s["words"]), key=lambda w: w["s"])


if mode == "init":
    if not raws:
        sys.exit(f"put the video at {folder}/raw.mp4 first")
    model = sys.argv[3] if len(sys.argv) > 3 else "large-v3-turbo"
    wav = f"{folder}/raw.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raws[0], "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
    subprocess.run([sys.executable, "-I", "-X", "utf8", f"{HERE}/tx.py", wav, tx_path, model], check=True)
    os.remove(wav)
    w = words()
    spec = [{
        "id": f"Faq-{slug}",
        "title": ["TODO: question line 1", "line 2"],
        "parts": [[round(max(0, w[0]["s"] - 0.3), 2), round(w[-1]["e"] + 0.5, 2)]],
    }]
    json.dump(spec, open(spec_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"wrote {spec_path}: {len(w)} words, answer {w[0]['s']:.1f}-{w[-1]['e']:.1f}s")

elif mode == "text":
    line, start = [], None
    for w in words():
        start = w["s"] if start is None else start
        line.append(w["w"].strip())
        if re.search(r"[.?!]$", w["w"].strip()) or len(line) >= 18:
            print(f"{start:7.1f}  {' '.join(line)}")
            line, start = [], None
    if line:
        print(f"{start:7.1f}  {' '.join(line)}")

elif mode == "cut":
    spec = json.load(open(spec_path, encoding="utf-8"))
    if any("TODO" in t for t in spec[0]["title"]):
        sys.exit(f"write the title in {spec_path} first")
    subprocess.run([sys.executable, "-I", "-X", "utf8", f"{HERE}/cut.py", raws[0], tx_path, spec_path,
                    "public/faq/clips", "src/faq/clips.json"], check=True)

else:
    sys.exit(__doc__)

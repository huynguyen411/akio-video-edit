import json, sys, glob, os, re, unicodedata
from faster_whisper import WhisperModel
# Viewer names live outside git (customer PII): asset/faq/resources/names.json -> {"check": [...]}
NAMES = [n.lower() for n in json.load(open(sys.argv[2], encoding="utf-8"))["check"]]
m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=16)
for f in sorted(glob.glob(os.path.join(sys.argv[1], "q*.mp4"))):
    segs, _ = m.transcribe(f, language="vi", vad_filter=True)
    text = unicodedata.normalize("NFC", " ".join(s.text for s in segs)).lower()
    hits = [n for n in NAMES if re.search(rf"(?<!\w){n}(?!\w)", text)]
    print(os.path.basename(f), "HITS:" if hits else "clean", hits, flush=True)
    for n in hits:
        for mm in re.finditer(rf"(?<!\w){n}(?!\w)", text):
            print("   ...", text[max(0, mm.start()-60):mm.end()+40])

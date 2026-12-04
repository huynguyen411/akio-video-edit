"""Check finished clips for viewer names (customer PII).

usage: python -I -X utf8 pii_check.py <names.json> <video or folder> ...
Re-transcribes each video (every *.mp4 in a folder) and flags viewer names from names.json
({"blank": [...], "check": [...]}, kept outside git). Prints the file and the time, never the name.
On Apple Silicon with `mlx-whisper` installed it transcribes on the GPU via MLX (large-v3-turbo, already used by tx.py); otherwise
faster-whisper on the CPU. Set TX_BACKEND=cpu to force the CPU path.
"""
import json, sys, glob, os, re, platform, unicodedata

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_cfg = json.load(open(os.path.join(SKILL, "config.json"), encoding="utf-8"))
LANGUAGE = json.load(open(os.path.join(SKILL, "languages", f"{_cfg['language']}.json"), encoding="utf-8")).get("whisper")

_nd = json.load(open(sys.argv[1], encoding="utf-8"))
NAMES = sorted({unicodedata.normalize("NFC", n).lower() for n in _nd.get("blank", []) + _nd.get("check", [])})


def use_mlx():
    if os.environ.get("TX_BACKEND") == "cpu" or platform.machine() != "arm64" or sys.platform != "darwin":
        return False
    try:
        import mlx_whisper  # noqa: F401
        return True
    except ImportError:
        return False


if use_mlx():
    import mlx_whisper

    def transcribe(f):
        r = mlx_whisper.transcribe(f, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language=LANGUAGE,
                                   condition_on_previous_text=False, verbose=None)
        return [(s["start"], s["text"]) for s in r["segments"]]
else:
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=16)

    def transcribe(f):
        segs, _ = m.transcribe(f, language=LANGUAGE, vad_filter=True)
        return [(s.start, s.text) for s in segs]


files = []
for arg in sys.argv[2:]:
    files += sorted(glob.glob(os.path.join(arg, "*.mp4"))) if os.path.isdir(arg) else [arg]
files = [f for f in files if not os.path.basename(f).startswith(".")]
for f in files:
    hits = []
    for start, text in transcribe(f):
        text = unicodedata.normalize("NFC", text).lower()
        if any(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", text) for n in NAMES):
            hits.append(f"{start:.1f}s")
    # Only the time is printed: the names themselves are customer PII.
    print(os.path.basename(f), ("NAME? at " + ", ".join(hits)) if hits else "clean", flush=True)

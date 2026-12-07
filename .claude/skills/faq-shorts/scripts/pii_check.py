"""Check finished clips for viewer names (customer PII).

usage: python -I -X utf8 pii_check.py <names.json> <video or folder> ...
Re-transcribes each video (every *.mp4 in a folder) and flags viewer names from names.json
({"blank": [...], "check": [...]}, kept outside git). Prints the file and the time, never the name.
GPU first: Apple Silicon with `mlx-whisper` -> MLX; Windows/Linux with an NVIDIA GPU -> faster-whisper
on CUDA (both large-v3-turbo, the model faq-single already downloaded). Otherwise, or if the GPU path
fails, faster-whisper `small` on the CPU. Set TX_BACKEND=cpu to force the CPU path.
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

    def cuda_ok():
        if os.environ.get("TX_BACKEND") == "cpu":
            return False
        try:
            import ctranslate2
            return ctranslate2.get_cuda_device_count() > 0
        except Exception:
            return False

    _model = {}

    def model(device):
        if device not in _model:
            _model[device] = (WhisperModel("large-v3-turbo", device="cuda", compute_type="float16") if device == "cuda"
                              else WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 8))
        return _model[device]

    device = "cuda" if cuda_ok() else "cpu"
    print(f"backend faster-whisper {'CUDA (GPU)' if device == 'cuda' else '(CPU)'}", flush=True)

    def transcribe(f):
        global device
        try:
            segs, _ = model(device).transcribe(f, language=LANGUAGE, vad_filter=True)
            return [(s.start, s.text) for s in segs]
        except Exception as e:  # e.g. missing cuBLAS / cuDNN DLLs on Windows: fall back, and say so
            if device == "cpu":
                raise
            print(f"GPU transcription failed ({e}); falling back to the CPU", flush=True)
            device = "cpu"
            return transcribe(f)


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

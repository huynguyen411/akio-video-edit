"""Transcribe a raw livestream with word timestamps (Whisper).

usage: python -I -X utf8 transcribe.py <video> <out_dir> [model]     (model default: large-v3-turbo)

Writes <out_dir>/transcript.json  {"language", "segments": [{"start","end","text","words":[{"w","s","e"}]}]}
   and <out_dir>/readable.txt     one "  seconds  text" line per segment, for picking the questions.

GPU first: Apple Silicon with `mlx-whisper` -> MLX; Windows/Linux with an NVIDIA GPU (CUDA 12 cuBLAS +
cuDNN 9) -> faster-whisper on CUDA. Otherwise, or if the GPU path fails, faster-whisper on the CPU
(~1 h per hour of audio). TX_BACKEND=cpu forces the CPU.
"""
import json, os, platform, subprocess, sys, tempfile

if len(sys.argv) < 3:
    sys.exit(__doc__)
video, out_dir = sys.argv[1], sys.argv[2]
model = sys.argv[3] if len(sys.argv) > 3 else "large-v3-turbo"
os.makedirs(out_dir, exist_ok=True)

MLX_MODELS = {
    "large-v3-turbo": "mlx-community/whisper-large-v3-turbo",
    "large-v3": "mlx-community/whisper-large-v3-mlx",
    "medium": "mlx-community/whisper-medium-mlx",
    "small": "mlx-community/whisper-small-mlx",
}


def use_mlx():
    if os.environ.get("TX_BACKEND") == "cpu" or platform.machine() != "arm64" or sys.platform != "darwin":
        return False
    try:
        import mlx_whisper  # noqa: F401
        return True
    except ImportError:
        return False


def run_mlx(wav):
    import mlx_whisper
    print("backend mlx (GPU)", flush=True)
    r = mlx_whisper.transcribe(
        wav, path_or_hf_repo=MLX_MODELS.get(model, model), word_timestamps=True,
        condition_on_previous_text=False,   # avoids repetition loops on long recordings
        hallucination_silence_threshold=2,  # skips made-up text in long silences (no VAD in MLX)
        verbose=False,
    )
    segs = []
    for s in r["segments"]:
        words = [{"w": w["word"], "s": w["start"], "e": w["end"]} for w in s.get("words", [])]
        if words:
            segs.append({"start": s["start"], "end": s["end"], "text": s["text"], "words": words})
    return r["language"], segs


def cuda_ok():
    if os.environ.get("TX_BACKEND") == "cpu":
        return False
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


def run_faster_whisper(wav, device):
    from faster_whisper import WhisperModel
    if device == "cuda":
        print("backend faster-whisper CUDA (GPU)", flush=True)
        m = WhisperModel(model, device="cuda", compute_type="float16")
    else:
        print("backend faster-whisper (CPU)", flush=True)
        m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 8)
    it, info = m.transcribe(wav, word_timestamps=True, vad_filter=True, beam_size=1 if device == "cpu" else 5)
    segs = []
    for s in it:
        segs.append({"start": s.start, "end": s.end, "text": s.text,
                     "words": [{"w": w.word, "s": w.start, "e": w.end} for w in s.words]})
        if len(segs) % 50 == 0:
            print(round(s.end), flush=True)
    return info.language, segs


def run_cpu(wav):
    return run_faster_whisper(wav, "cpu")


def run_gpu_or_cpu(wav):
    """Apple Silicon -> MLX; NVIDIA (Windows/Linux) -> faster-whisper on CUDA; else CPU. GPU failure -> CPU."""
    if use_mlx():
        gpu = run_mlx
    elif cuda_ok():
        gpu = lambda w: run_faster_whisper(w, "cuda")  # noqa: E731
    else:
        return run_cpu(wav)
    try:
        return gpu(wav)
    except Exception as e:  # GPU path failed (e.g. missing cuDNN/cuBLAS DLLs): fall back, and say so
        print(f"GPU transcription failed ({e}); falling back to the CPU", flush=True)
        return run_cpu(wav)


with tempfile.TemporaryDirectory() as tmp:
    wav = os.path.join(tmp, "audio.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "16000", wav],
                   check=True)
    language, segs = run_gpu_or_cpu(wav)

json.dump({"language": language, "segments": segs},
          open(os.path.join(out_dir, "transcript.json"), "w", encoding="utf-8"), ensure_ascii=False)
with open(os.path.join(out_dir, "readable.txt"), "w", encoding="utf-8") as f:
    for s in segs:
        f.write(f"{s['start']:7.1f}  {s['text'].strip()}\n")
print(f"done: language {language}, {len(segs)} segments, {sum(len(s['words']) for s in segs)} words -> {out_dir}",
      flush=True)

import sys, json
from faster_whisper import WhisperModel
src, out, model = sys.argv[1], sys.argv[2], sys.argv[3]
m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=16)
segs, info = m.transcribe(src, word_timestamps=True, vad_filter=True, beam_size=1)
print("lang", info.language, info.language_probability, flush=True)
res = []
for s in segs:
    res.append({"start": s.start, "end": s.end, "text": s.text, "words": [{"w": w.word, "s": w.start, "e": w.end} for w in s.words]})
    if len(res) % 50 == 0: print(round(s.end), flush=True)
json.dump({"language": info.language, "segments": res}, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print("done")

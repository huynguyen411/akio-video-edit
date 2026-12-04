"""Keep hand-timed cutaways in sync when a clip is re-cut and its timing shifts.

usage:
  python -I -X utf8 .claude/skills/faq-shorts/scripts/retime.py save  FaqQ03 <snapshot.json>   # before re-cutting: snapshot the clip's captions
  python -I -X utf8 .claude/skills/faq-shorts/scripts/retime.py apply FaqQ03 <snapshot.json>   # after re-cutting: shift every from/to/at in cutaways.ts

Each time is moved by the same amount as the nearest spoken word at or before it, so a cutaway
still starts on the word it was placed on. The caption words must be unchanged between the two
runs (re-cutting with new pauses is fine; editing fixes.json in between is not).
"""
import json, re, sys

CLIPS, CUTAWAYS = "src/faq/clips.json", "src/faq/cutaways.ts"
mode, clip_id, snap = sys.argv[1:4]
caps = lambda: next(c for c in json.load(open(CLIPS, encoding="utf-8")) if c["id"] == clip_id)["captions"]

if mode == "save":
    json.dump(caps(), open(snap, "w", encoding="utf-8"), ensure_ascii=False)
    sys.exit(0)

old, new = json.load(open(snap, encoding="utf-8")), caps()
if [w["text"] for w in old] != [w["text"] for w in new]:
    sys.exit("caption words changed since the snapshot; re-time by hand")

def move(t):
    ms = t * 1000
    i = max((k for k, w in enumerate(old) if w["startMs"] <= ms), default=0)
    return (new[i]["startMs"] + ms - old[i]["startMs"]) / 1000

src = open(CUTAWAYS, encoding="utf-8").read()
start = src.index(f"{clip_id}: [")
end = src.index("\n  ],", start)
block = re.sub(r"\b(from|to|at): (\d+(?:\.\d+)?)",
               lambda m: m[0] if float(m[2]) >= 900 else f"{m[1]}: {move(float(m[2])):.1f}",
               src[start:end])
open(CUTAWAYS, "w", encoding="utf-8").write(src[:start] + block + src[end:])
print(block)

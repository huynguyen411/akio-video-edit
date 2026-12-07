"""Edit one question video (from the faq-single skill) into a styled short.

usage: python -I -X utf8 short.py <command> <question>
  <question>: an id (Faq2711Q03), a file name (Faq2711Q03.mp4) or a path to asset/<name>/questions/<id>.mp4

commands
  list            every question video available to edit (no <question>)
  init   <q>      create the edit folder asset/<name>/shorts/<id>/ (broll/ drop folder + edit.json); safe to re-run
  status <q>      the choices in edit.json and what is in broll/
  cut    <q>      the talking-head clip in the chosen ratio, with captions -> public/<media>/clips/<id>/, src/faq/clips.json
                  (re-cutting moves the clip's cutaways in src/faq/cutaways.ts so they stay on the same words)
  trim   <q> <from> <to>   leave out a stretch, in the short's own time as seen in Studio ("0:03" "0:05" or 3 5);
                  snapped to whole words, prints what was removed, re-cuts. More options:
  trim   <q> --list | --undo | --clear
  media  <q>      every video / photo in broll/ -> fitted to the ratio in public/<media>/clips/<id>/{broll,images}/
  render <q>      final MP4 on the GPU -> asset/<name>/shorts/<id>/<id>.mp4 (only after the user approved the preview)

edit.json (written by init; the skill fills it from the user's answers):
  ratio     "9:16" | "4:5" | "1:1" | "16:9"
  broll     "own" (user drops files) | "auto" (search + download after one approval) | "mix" | "none"
  caption   caption effect from src/faq/effects/index.ts, or "none"
  banner    B-roll headline effect from src/faq/effects/index.ts
  music     a track from the skill's assets/music, or "none"
  title     the question header, one string per line
  presenter null (no name tag), "default" (config.json -> presenter) or {"name": ..., "role": ...}
  cropX / cropY / fit   optional framing (see cut.py)
  remove    [[s, e], ...] stretches left out, in seconds of the question video (written by trim)
"""
import glob, json, os, re, shutil, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I leaves the script's folder off sys.path
import gpu  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = json.load(open(os.path.join(os.path.dirname(HERE), "config.json"), encoding="utf-8"))
RATIOS = {"9:16": (1080, 1920), "4:5": (1080, 1350), "1:1": (1080, 1080), "16:9": (1920, 1080)}
VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp", ".heic"}
CHOICES = ("ratio", "broll", "caption", "banner", "music", "title", "presenter")


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "file"


def resolve(arg):
    """-> (name, id, question mp4)"""
    if os.path.isfile(arg):
        path = arg
    else:
        qid = os.path.splitext(os.path.basename(arg))[0]
        hits = glob.glob(f"asset/*/questions/{qid}.mp4")
        if not hits:
            sys.exit(f"no asset/*/questions/{qid}.mp4 - run `short.py list`, or cut the livestream with faq-single first")
        if len(hits) > 1:
            sys.exit(f"{qid} is in several livestreams: {', '.join(hits)} - pass the path")
        path = hits[0]
    parts = os.path.normpath(path).split(os.sep)
    if len(parts) < 4 or parts[-2] != "questions" or parts[-4] != "asset":
        sys.exit(f"{path}: expected asset/<name>/questions/<id>.mp4 (made by the faq-single skill)")
    return parts[-3], os.path.splitext(parts[-1])[0], path


def paths(name, qid, video):
    base = os.path.splitext(video)[0]
    return {
        "video": video,
        "transcript": base + ".json",
        "spec": base + ".spec.json",
        "livestream_tx": f"asset/{name}/resources/transcript.json",
        "names": f"asset/{name}/resources/names.json",
        "dir": f"asset/{name}/shorts/{qid}",
        "edit": f"asset/{name}/shorts/{qid}/edit.json",
        "drop": f"asset/{name}/shorts/{qid}/broll",
        "public": f"public/{CONFIG['media']}/clips/{qid}",
        "out": f"asset/{name}/shorts/{qid}/{qid}.mp4",
    }


def size(f):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip()
    return tuple(int(x) for x in out.split(",")[:2]) if out else None


def duration(f):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                         capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return 0.0


def dropped(p):
    if not os.path.isdir(p["drop"]):
        return []
    return sorted(f for f in os.listdir(p["drop"])
                  if not f.startswith(".") and os.path.splitext(f)[1].lower() in VIDEO | IMAGE)


def load_edit(p):
    if not os.path.exists(p["edit"]):
        sys.exit(f"no {p['edit']} - run `short.py init` first")
    return json.load(open(p["edit"], encoding="utf-8"))


def show(qid, p, e):
    print(f"question  {qid}: {p['video']} ({duration(p['video']):.1f}s)")
    print(f"folder    {p['dir']}/")
    print(f"drop here {p['drop']}/   (videos {' '.join(sorted(VIDEO))}; photos {' '.join(sorted(IMAGE))})")
    for k in CHOICES:
        v = e.get(k)
        print(f"  {k:<9} {'-- not chosen --' if v is None else json.dumps(v, ensure_ascii=False)}")
    files = dropped(p)
    print(f"broll/    {len(files)} file(s)" + "".join(f"\n  {f}" for f in files))
    if os.path.exists(p["out"]):
        print(f"rendered  {p['out']}")


def cmd_list():
    for idx in sorted(glob.glob("asset/*/questions/index.json")):
        name = idx.split(os.sep)[1]
        for q in json.load(open(idx, encoding="utf-8")):
            done = "edited" if os.path.isdir(f"asset/{name}/shorts/{q['id']}") else ""
            print(f"{name:<14} {q['id']:<12} {q['duration']:6.1f}s  {' / '.join(q.get('title') or [])}  {done}")


def cmd_init(arg):
    name, qid, video = resolve(arg)
    p = paths(name, qid, video)
    for k in ("transcript", "spec"):
        if not os.path.exists(p[k]):
            sys.exit(f"missing {p[k]} - re-cut {qid} with faq-single")
    os.makedirs(p["drop"], exist_ok=True)
    if not os.path.exists(p["edit"]):
        q = json.load(open(p["spec"], encoding="utf-8"))[0]
        e = {"id": qid, "source": video, **{k: None for k in CHOICES}, "title": q.get("title")}
        if "presenter" in q:
            e["presenter"] = q["presenter"]
        for k in ("cropX", "cropY", "fit"):
            if k in q:
                e[k] = q[k]
        json.dump(e, open(p["edit"], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"created {p['dir']}/")
    show(qid, p, load_edit(p))


def cmd_status(arg):
    name, qid, video = resolve(arg)
    p = paths(name, qid, video)
    show(qid, p, load_edit(p))


CLIPS, CUTAWAYS = "src/faq/clips.json", "src/faq/cutaways.ts"


def clip_entry(qid):
    if not os.path.exists(CLIPS):
        return None
    return next((c for c in json.load(open(CLIPS, encoding="utf-8")) if c["id"] == qid), None)


def to_source(segs, t):
    """Short's time -> seconds of the question video."""
    o = 0.0
    for s, e in segs:
        if t <= o + (e - s):
            return s + max(0.0, t - o)
        o += e - s
    return segs[-1][1]


def to_clip(segs, x):
    """Seconds of the question video -> short's time; a removed moment maps to where the cut joins."""
    o = 0.0
    for s, e in segs:
        if x < s:
            return o
        if x <= e:
            return o + x - s
        o += e - s
    return o


def retime_cutaways(qid, old, new):
    """Keep this clip's cutaways on the same words after a re-cut."""
    src = open(CUTAWAYS, encoding="utf-8").read()
    key = f"  {qid}: ["
    if key not in src:
        return
    a = src.index(key)
    b = src.index("\n  ],", a)
    moved = lambda t: round(to_clip(new, to_source(old, t)), 1)
    block = re.sub(r"\b(from|to|at): (\d+(?:\.\d+)?)",
                   lambda m: m[0] if float(m[2]) >= 900 else f"{m[1]}: {moved(float(m[2]))}", src[a:b])
    if block == src[a:b]:
        return
    open(CUTAWAYS, "w", encoding="utf-8").write(src[:a] + block + src[b:])
    print("cutaways re-timed in", CUTAWAYS)
    for m in re.finditer(r"from: ([\d.]+), to: ([\d.]+)", block):
        if float(m[2]) < 900 and float(m[2]) - float(m[1]) < 1.0:
            print(f"  WARNING: a cutaway at {m[1]}s is now {float(m[2]) - float(m[1]):.1f}s long - its words were removed; fix or delete it")


def music_track(name):
    """The chosen music's prepared file and level (from assets/music/<name>.json)."""
    if name == "none":
        return None
    f = f"public/{CONFIG['media']}/music/{name}.mp3"
    if not os.path.exists(f):
        sys.exit(f"music {name!r} isn't prepared - run sync_assets.py (or pick another track)")
    meta = os.path.join(os.path.dirname(HERE), "assets", "music", f"{name}.json")
    volume = json.load(open(meta, encoding="utf-8")).get("volume", 0.13) if os.path.exists(meta) else 0.13
    return {"file": os.path.relpath(f, "public"), "volume": float(volume)}


def local_sfx():
    """Sound effects replaced by files in assets/sfx/ (prepared into public/<media>/sfx/)."""
    d = f"public/{CONFIG['media']}/sfx"
    files = sorted(f for f in os.listdir(d) if not f.startswith(".")) if os.path.isdir(d) else []
    return {os.path.splitext(f)[0]: os.path.relpath(os.path.join(d, f), "public") for f in files}


def cmd_cut(arg):
    rc = run_cut(arg)
    sys.exit(rc)


def run_cut(arg):
    name, qid, video = resolve(arg)
    p = paths(name, qid, video)
    e = load_edit(p)
    old = (clip_entry(qid) or {}).get("segments")
    missing = [k for k in ("ratio", "caption", "banner", "music", "title") if e.get(k) is None]
    if missing:
        sys.exit(f"choose first: {', '.join(missing)} (in {p['edit']})")
    q = json.load(open(p["spec"], encoding="utf-8"))[0]
    q["title"] = e["title"]
    q["style"] = {"music": e["music"], "banner": e["banner"], "caption": e["caption"]}
    pres = e.get("presenter")
    q.pop("presenter", None)
    if pres != "default":
        q["presenter"] = pres  # null hides the tag; an object replaces the default doctor
    for k in ("cropX", "cropY", "fit"):
        if k in e:
            q[k] = e[k]
    q["remove"] = e.get("remove", [])
    q["track"] = music_track(e["music"])
    q["sfx"] = local_sfx()
    spec = os.path.join(p["dir"], ".spec.json")
    json.dump([q], open(spec, "w", encoding="utf-8"), ensure_ascii=False)
    cmd = [sys.executable, "-I", "-X", "utf8", os.path.join(HERE, "cut.py"), video, p["transcript"], spec,
           p["public"], "src/faq/clips.json", qid, "--ratio", e["ratio"], "--names", p["names"]]
    if os.path.exists(p["livestream_tx"]):
        cmd += ["--stats", p["livestream_tx"]]
    rc = subprocess.run(cmd).returncode
    new = (clip_entry(qid) or {}).get("segments")
    if rc == 0 and old and new and old != new:
        retime_cutaways(qid, old, new)
    return rc


def clock(t):
    """'1:02.5' / '0:03' / '3' -> seconds"""
    sec = 0.0
    for part in t.split(":"):
        sec = sec * 60 + float(part)
    return sec


def cmd_trim(arg):
    name, qid, video = resolve(arg)
    p = paths(name, qid, video)
    e = load_edit(p)
    opts = sys.argv[3:]
    words = sorted((w for seg in json.load(open(p["transcript"], encoding="utf-8"))["segments"] for w in seg["words"]),
                   key=lambda w: w["s"])
    said = lambda s0, e0: "".join(w["w"] for w in words if s0 <= (w["s"] + w["e"]) / 2 <= e0).strip()
    if opts in (["--list"], []):
        for s0, e0 in e.get("remove", []):
            print(f"removed {s0:.2f}-{e0:.2f}s of the question video: {said(s0, e0)}")
        return
    if opts in (["--undo"], ["--clear"]):
        if not e.get("remove"):
            sys.exit("nothing removed")
        e["remove"] = e["remove"][:-1] if opts == ["--undo"] else []
    else:
        if len(opts) != 2:
            sys.exit("usage: short.py trim <q> <from> <to>   (the short's time, e.g. 0:03 0:05)")
        segs = (clip_entry(qid) or {}).get("segments")
        if not segs:  # cut before segments were recorded: cut once (same timing) to get them
            if run_cut(arg) != 0:
                sys.exit("cut failed")
            segs = clip_entry(qid)["segments"]
        a, b = sorted(clock(x) for x in opts)
        sa, sb = to_source(segs, a), to_source(segs, b)
        hit = [i for i, w in enumerate(words) if sa <= (w["s"] + w["e"]) / 2 <= sb]
        if not hit:
            sys.exit(f"no words between {a}s and {b}s of the short")
        i, j = hit[0], hit[-1]
        # Cut in the middle of the pauses around those words, so the words on either side stay whole.
        rs = (words[i - 1]["e"] + words[i]["s"]) / 2 if i > 0 else max(0.0, words[i]["s"] - 0.2)
        re_ = (words[j]["e"] + words[j + 1]["s"]) / 2 if j + 1 < len(words) else words[j]["e"] + 0.2
        print(f"removing {to_clip(segs, words[i]['s']):.2f}-{to_clip(segs, words[j]['e']):.2f}s of the short: "
              f"{''.join(w['w'] for w in words[i:j + 1]).strip()}")
        e["remove"] = sorted(e.get("remove", []) + [[round(rs, 3), round(re_, 3)]])
    json.dump(e, open(p["edit"], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if run_cut(arg) != 0:
        sys.exit("cut failed")


def ff(*args):
    return subprocess.run(["ffmpeg", "-v", "error", "-y", *args]).returncode == 0


def cmd_media(arg):
    name, qid, video = resolve(arg)
    p = paths(name, qid, video)
    e = load_edit(p)
    if not e.get("ratio"):
        sys.exit("choose the ratio first")
    w, h = RATIOS[e["ratio"]]
    vdir, idir = os.path.join(p["public"], "broll"), os.path.join(p["public"], "images")
    os.makedirs(vdir, exist_ok=True)
    os.makedirs(idir, exist_ok=True)
    files = dropped(p)
    if not files:
        print(f"nothing in {p['drop']}/")
    fit = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1"
    enc, cpu = None, gpu.cpu(20)  # encoder picked at the first video
    for f in files:
        src = os.path.join(p["drop"], f)
        base, ext = os.path.splitext(f)
        s = slug(base)
        if ext.lower() in VIDEO:
            dst = os.path.join(vdir, s + ".mp4")
            if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src) or size(dst) != (w, h):
                if enc is None:
                    enc = gpu.pick("8M", 20)  # GPU (VideoToolbox / NVENC / Quick Sync / AMF) or libx264
                    print(f"encoder: {enc[0]}")
                ok = ff(*enc[1], "-i", src, "-an", "-vf", f"{fit},fps=30",
                        *enc[2], "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst)
                if not ok and enc[0] != cpu[0]:
                    print(f"  {f}: {enc[0]} encode failed - libx264 on the CPU")
                    ok = ff("-i", src, "-an", "-vf", f"{fit},fps=30", *cpu[2],
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst)
                if not ok:
                    print(f"  {f}: FAILED")
                    continue
            print(f"video  {os.path.relpath(dst, 'public'):<55} {duration(dst):5.1f}s")
        else:
            dst = os.path.join(idir, s + ".jpg")
            if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
                # Long side up to 1.15x the frame, so the slow push-in stays sharp.
                big = round(max(w, h) * 1.15)
                if not ff("-i", src, "-vf", f"scale=w='min(iw,{big})':h='min(ih,{big})':force_original_aspect_ratio=decrease",
                          "-q:v", "3", "-frames:v", "1", dst):
                    print(f"  {f}: FAILED")
                    continue
            print(f"photo  {os.path.relpath(dst, 'public')}")


def cmd_render(arg):
    name, qid, video = resolve(arg)
    p = paths(name, qid, video)
    before = os.path.getmtime(p["out"]) if os.path.exists(p["out"]) else 0
    t = time.time()
    # shutil.which finds npx.cmd on Windows, where a bare "npx" isn't found by subprocess.
    rc = subprocess.run([shutil.which("npx") or "npx", "remotion", "render", qid, p["out"], "--gl=angle",
                         "--hardware-acceleration=if-possible", "--video-bitrate=8M", "--log=error"]).returncode
    fresh = os.path.exists(p["out"]) and os.path.getmtime(p["out"]) > before
    if rc != 0 or not fresh:
        sys.exit(f"render FAILED (exit {rc}, {'new' if fresh else 'no new'} file)")
    print(f"rendered {p['out']}: {duration(p['out']):.1f}s, {os.path.getsize(p['out']) / 1e6:.0f} MB "
          f"in {time.time() - t:.0f}s")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in {"list", "init", "status", "cut", "trim", "media", "render"}:
        sys.exit(__doc__)
    if sys.argv[1] == "list":
        cmd_list()
    elif len(sys.argv) < 3:
        sys.exit(__doc__)
    else:
        globals()["cmd_" + sys.argv[1]](sys.argv[2])

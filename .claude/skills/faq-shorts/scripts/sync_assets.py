"""Turn the faq-shorts skill's asset folder into choices the videos can use.

usage: python -I -X utf8 .claude/skills/faq-shorts/scripts/sync_assets.py [assets_dir]
  (default assets_dir: .claude/skills/faq-shorts/assets)

music/  -> public/faq/music/<name>.mp3   (normalised to -14 LUFS)
sfx/    -> public/faq/sfx/<name>.<ext>
broll/  -> asset/faq/broll/<name>.<ext>  (raw; trim per cutaway, see the skill)
images/ -> public/faq/images/<name>.jpg  (max 1080 px wide)
Writes src/faq/library.generated.json. Files already up to date are skipped.
"""
import json, os, re, shutil, subprocess, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else ".claude/skills/faq-shorts/assets"
OUT = "src/faq/library.generated.json"
KINDS = {
    "music": ({".mp3", ".wav", ".m4a", ".ogg", ".flac"}, "public/faq/music"),
    "sfx": ({".wav", ".mp3", ".ogg"}, "public/faq/sfx"),
    "broll": ({".mp4", ".mov", ".m4v", ".webm"}, "asset/faq/broll"),
    "images": ({".jpg", ".jpeg", ".png", ".webp"}, "public/faq/images"),
}


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not s:
        sys.exit(f"cannot make an option name from {name!r}; rename it with letters/digits")
    return s


def stale(src, dst):
    return not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src)


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


library = {"music": {}, "sfx": {}, "broll": [], "images": []}
for kind, (exts, dest) in KINDS.items():
    folder = os.path.join(ROOT, kind)
    if not os.path.isdir(folder):
        continue
    os.makedirs(dest, exist_ok=True)
    for f in sorted(os.listdir(folder)):
        base, ext = os.path.splitext(f)
        if f.startswith(".") or ext.lower() not in exts:  # skips macOS ._ sidecar files on exFAT
            continue
        src, name = os.path.join(folder, f), slug(base)
        if kind == "music":
            dst = f"{dest}/{name}.mp3"
            if stale(src, dst):
                print("music  ", f, "-> normalising")
                ffmpeg("-i", src, "-vn", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-b:a", "192k", dst)
            meta_path = os.path.join(folder, base + ".json")
            meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
            library["music"][name] = {
                "file": dst.removeprefix("public/"),
                "credit": meta.get("credit", f"{f} (licence not recorded)"),
                "mood": meta.get("mood", ""),
                "volume": float(meta.get("volume", 0.13)),
            }
        elif kind == "sfx":
            dst = f"{dest}/{name}{ext.lower()}"
            if stale(src, dst):
                shutil.copyfile(src, dst)
            library["sfx"][name] = dst.removeprefix("public/")
        elif kind == "broll":
            dst = f"{dest}/{name}{ext.lower()}"
            if stale(src, dst):
                shutil.copyfile(src, dst)
            library["broll"].append(name)
        else:
            dst = f"{dest}/{name}.jpg"
            if stale(src, dst):
                ffmpeg("-i", src, "-vf", "scale='min(1080,iw)':-2", "-q:v", "3", dst)
            library["images"].append(name)

# Everything already in the project counts too (earlier stock downloads), so it is reused
# before anything new is searched for. "ready" B-roll is already trimmed for a cutaway.
names = lambda d, exts: sorted({os.path.splitext(f)[0] for f in os.listdir(d)
                                if not f.startswith(".") and os.path.splitext(f)[1].lower() in exts}) if os.path.isdir(d) else []
library["broll"] = names("asset/faq/broll", KINDS["broll"][0])
library["brollReady"] = names("public/faq/broll", KINDS["broll"][0])
library["images"] = names("public/faq/images", {".jpg"})

config = json.load(open(os.path.join(ROOT, "..", "config.json"), encoding="utf-8"))
library["defaults"] = config["defaults"]
library["assetSourcing"] = config["assetSourcing"]
if library["defaults"]["music"] not in library["music"] and library["defaults"]["music"] != "none":
    sys.exit(f"config.json default music {library['defaults']['music']!r} is not in assets/music/")

json.dump(library, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{OUT}: {len(library['music'])} music, {len(library['sfx'])} sfx, "
      f"{len(library['broll'])} broll ({len(library['brollReady'])} trimmed), {len(library['images'])} images; "
      f"sourcing={library['assetSourcing']}, defaults={library['defaults']}")

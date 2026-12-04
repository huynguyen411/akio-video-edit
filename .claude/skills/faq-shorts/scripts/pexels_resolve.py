"""Find the downloadable file and size for Pexels videos / photos, without downloading them.

usage: python -I .claude/skills/faq-shorts/scripts/pexels_resolve.py v:6942132 v:39693220 p:8633662 ...
Prints "kind id url bytes" per item, for the approval list. Nothing is saved.
Videos: the site's /download/video/<id>/ redirect names the file (newer videos don't follow
the old {id}-hd_1080_1920_{fps}fps.mp4 pattern); falls back to probing that pattern.
"""
import sys, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (faq-shorts asset check)"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


head_opener = urllib.request.build_opener(NoRedirect)


def head(url):
    req = urllib.request.Request(url, method="HEAD", headers=UA)
    try:
        r = head_opener.open(req, timeout=20)
        return r.status, r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.headers


def video(vid):
    status, h = head(f"https://www.pexels.com/download/video/{vid}/")
    candidates = [h.get("Location")] if status in (301, 302) and h.get("Location") else []
    for res in ("hd_1080_1920", "hd_1080_2048", "uhd_2160_3840", "hd_720_1280"):
        for fps in (24, 25, 30, 50, 60):
            candidates.append(f"https://videos.pexels.com/video-files/{vid}/{vid}-{res}_{fps}fps.mp4")
    for url in candidates:
        status, h = head(url)
        if status == 200:
            return url, h.get("Content-Length")
    return None, None


def photo(pid):
    url = f"https://images.pexels.com/photos/{pid}/pexels-photo-{pid}.jpeg?auto=compress&cs=tinysrgb&w=1080"
    status, h = head(url)
    return (url, h.get("Content-Length")) if status == 200 else (None, None)


for item in sys.argv[1:]:
    kind, _, ident = item.partition(":")
    url, size = video(ident) if kind == "v" else photo(ident)
    mb = f"{int(size) / 1e6:.1f} MB" if size else "?"
    print(kind, ident, url or "NOT FOUND", mb, flush=True)

"""Pick the H.264 encoder for cut.py and `short.py media`: the GPU first, the CPU as fallback.

macOS: VideoToolbox. Windows/Linux: NVIDIA NVENC, Intel Quick Sync, AMD AMF, in that order; the first
that can encode a few test frames is used (ffmpeg may list an encoder whose hardware or driver is
missing). CUT_CPU=1 forces libx264. Windows needs an ffmpeg build with these encoders (e.g. gyan.dev "full").

pick(bitrate, crf) -> (name, decode args, encode args). Decode args go before the video's -i; frames
come back to system memory, so the usual CPU filters still work. GPU encoders ignore CRF, so they get
a fixed bitrate; libx264 gets the CRF.
"""
import os, subprocess, sys

_tested = {}


def cpu(crf):
    return ("libx264 (CPU)", [], ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf)])


def _candidates(bitrate):
    rate = ["-b:v", bitrate]
    if sys.platform == "darwin":
        return [("VideoToolbox", ["-hwaccel", "videotoolbox"], ["-c:v", "h264_videotoolbox"] + rate)]
    return [("NVENC (NVIDIA)", ["-hwaccel", "cuda"], ["-c:v", "h264_nvenc", "-preset", "p5"] + rate),
            ("Quick Sync (Intel)", [], ["-c:v", "h264_qsv"] + rate),
            ("AMF (AMD)", [], ["-c:v", "h264_amf"] + rate)]


def _works(enc_args):
    key = enc_args[1]
    if key not in _tested:
        test = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=1080x1920:rate=30", "-frames:v", "5",
                *enc_args, "-pix_fmt", "yuv420p", "-f", "null", "-"]
        _tested[key] = subprocess.run(test, capture_output=True).returncode == 0
    return _tested[key]


def pick(bitrate, crf):
    if os.environ.get("CUT_CPU"):
        return cpu(crf)
    for enc in _candidates(bitrate):
        if _works(enc[2]):
            return enc
    print("no GPU encoder works here - using libx264 on the CPU", flush=True)
    return cpu(crf)

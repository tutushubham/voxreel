"""Checks a finished reel and writes checks.json beside it. Exits with 1 if anything must be fixed.

    python film/check.py out/<reel>/final --timing out/<reel>/work/timing.json --voice <narration.wav>

It can't judge whether the reel looks good or makes sense. Look at sheet.jpg and watch it once.
"""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, correlate, resample_poly, sosfilt

LONGEST = 180  # YouTube Shorts, and the longest reel Instagram shows to new people
STILL_WARN, STILL_FAIL = 2.5, 6.0


def probe(file):
    return json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(file)], capture_output=True, text=True, check=True).stdout)


def listen(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args, "-f", "null", "-"], capture_output=True, text=True, check=True).stderr


def voice_delay(video, voice):
    """Seconds the voice in the video starts after the recorded voice. Compares loudness shapes, so music doesn't matter."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", f"{d}/a.wav"], check=True)
        mixed, _ = sf.read(f"{d}/a.wav")
    clean, rate = sf.read(voice)
    clean = clean.mean(axis=1) if clean.ndim > 1 else clean
    g = np.gcd(rate, 16000)
    clean = resample_poly(clean, 16000 // g, rate // g)
    sos = butter(4, [300, 3400], "band", fs=16000, output="sos")

    def shape(x):
        x = np.abs(sosfilt(sos, x))
        x = np.convolve(x, np.ones(80) / 80, "same")[::16]  # one value per millisecond
        return (x - x.mean()) / (x.std() or 1)

    a, b = shape(mixed), shape(clean)
    n = min(len(a), len(b))
    c = correlate(a[:n], b[:n], "same", method="fft") / n
    mid = n // 2
    near = c[max(0, mid - 1000) : mid + 1000]
    return (int(np.argmax(near)) - min(1000, mid)) / 1000, float(near.max())


def check(folder, timing_file, voice, longest=LONGEST):
    folder, results = Path(folder), []

    def add(name, ok, detail, must=True):
        results.append({"name": name, "ok": bool(ok), "must": must, "detail": detail})

    video, cover = folder / "video.mp4", folder / "cover.jpg"
    timing = json.loads(Path(timing_file).read_text())
    add("voice is recorded", not timing.get("draft") and Path(voice).is_file(), "timing comes from the recording" if not timing.get("draft") else "timing is only guessed from the script")
    add("video exists", video.is_file(), str(video.name))
    add("cover exists", cover.is_file(), str(cover.name))
    if cover.is_file():
        s = probe(cover)["streams"][0]
        add("cover size", (s["width"], s["height"]) == (1080, 1920) and cover.stat().st_size < 2_000_000, f'{s["width"]}x{s["height"]}, {cover.stat().st_size / 1e6:.2f} MB')
    if video.is_file():
        info = probe(video)
        streams = {s["codec_type"]: s for s in info["streams"]}
        v, a = streams.get("video"), streams.get("audio")
        add("has picture and sound", v and a, ", ".join(streams))
        if v and a:
            length, top, bottom = float(info["format"]["duration"]), *map(int, v["avg_frame_rate"].split("/"))
            add("picture", (v["codec_name"], v["pix_fmt"], v["width"], v["height"]) == ("h264", "yuv420p", 1080, 1920), f'{v["codec_name"]} {v["width"]}x{v["height"]} {v["pix_fmt"]}')
            add("frame rate", abs(top / bottom - 60) < 0.05, f"{top / bottom:.2f} a second")
            add("sound format", a["codec_name"] == "aac" and a["sample_rate"] == "48000", f'{a["codec_name"]} {a["sample_rate"]} Hz')
            add("length", 3 <= length <= longest, f"{length:.2f}s, limit {longest:g}s")
            speech = timing["words"][-1]["end"]
            add("last word is heard", length >= speech + 0.3, f"speech ends at {speech:.2f}s")
            add("picture and sound end together", abs(float(v["duration"]) - float(a["duration"])) < 0.15, f'{float(v["duration"]):.2f}s and {float(a["duration"]):.2f}s')

            loud = listen(["-i", str(video), "-vn", "-af", "ebur128=peak=true"])
            lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", loud)[-1])
            peak = float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", loud)[-1])
            add("loudness", -18 <= lufs <= -13, f"{lufs} LUFS, wanted -18 to -13")
            add("no distortion", peak <= -0.5, f"highest peak {peak} dB")

            seen = listen(["-i", str(video), "-an", "-vf", "scale=270:-1,blackdetect=d=0.05:pix_th=0.05,freezedetect=n=0.0005:d=1.5"])
            black = re.findall(r"black_start:([\d.]+)", seen)
            add("no black frames", not black, "none" if not black else f"at {', '.join(black)}s")
            starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", seen)]
            lasts = [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", seen)]
            lasts += [length - s for s in starts[len(lasts) :]]
            stills = [(s, d) for s, d in zip(starts, lasts) if d > STILL_WARN and s + d < speech + 1]
            words = ", ".join(f"{d:.1f}s from {s:.1f}s" for s, d in stills) or "always moving"
            add("picture never stops", not any(d > STILL_FAIL for _, d in stills), words)
            if stills:
                add("picture keeps changing", False, words, must=False)
            if Path(voice).is_file() and not timing.get("draft"):
                delay, sure = voice_delay(video, voice)
                add("captions match the voice", abs(delay) <= 0.08 and sure > 0.5, f"voice is {delay * 1000:+.0f} ms from its timing (match {sure:.2f})")
    report = {
        "passed": all(r["ok"] for r in results if r["must"]),
        "video_sha256": hashlib.sha256(video.read_bytes()).hexdigest() if video.is_file() else None,
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "checks": results,
    }
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "checks.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    p = argparse.ArgumentParser(description="Check a finished reel.")
    p.add_argument("folder")
    p.add_argument("--timing", required=True)
    p.add_argument("--voice", required=True)
    p.add_argument("--longest", type=float, default=LONGEST, help="most seconds this page allows")
    a = p.parse_args()
    report = check(a.folder, a.timing, a.voice, min(a.longest, LONGEST))
    for r in report["checks"]:
        print(f'  {"ok  " if r["ok"] else "FIX " if r["must"] else "look"} {r["name"]}: {r["detail"]}')
    print("Passed." if report["passed"] else "Not ready. Fix the lines marked FIX.")
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()

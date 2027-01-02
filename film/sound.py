"""Mixes one reel's sound: the voice, a sound for each thing that moves, and music.

Everything is made from scratch here, so nothing needs a licence. Any effect works with
any look. A reel chooses its music in reel.json:

    "music": {"style": "marimba", "volume": 1, "moods": {"2": "dark", "11": "quiet"}}

Styles: marimba, pluck, none. A mood is for one scene: bright (the default), dark or quiet.
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

SR = 48000
rng = np.random.default_rng(11)
MOODS = ("bright", "dark", "quiet")
LOUDNESS, PEAK = -15.5, -2.0  # what reels 1 and 2 were finished at


def clock(d):
    return np.arange(int(d * SR)) / SR


def noise(d):
    return rng.standard_normal(int(d * SR))


def band(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)


def fade(x, attack, decay):
    return np.minimum(x / attack, 1) * np.exp(-x / decay)


# ---- effects
def pop(f=None):
    x, f = clock(0.13), f or rng.uniform(330, 560)
    return np.sin(2 * np.pi * (f * x + f * 4.5 * x * x)) * np.exp(-x * 34) * np.minimum(x / 0.002, 1)


def thump():
    x = clock(0.45)
    return np.sin(2 * np.pi * (58 * x + 8 * (1 - np.exp(-x * 30)))) * np.exp(-x * 11) + band(noise(0.45), 250, 2200) * np.exp(-x * 55) * 0.6


def slide():
    x = clock(0.34) / 0.34
    return band(noise(0.34), 500, 4200) * np.sin(np.pi * x**0.6) ** 1.6 * 0.6


def rustle(d=0.25):
    n = int(d * SR)
    grain = np.repeat(rng.random(n // 240 + 1) ** 2.5, 240)[:n]
    return band(noise(d), 1800, 9000) * grain * fade(clock(d), 0.004, d / 2.5) * 1.1


def tear(d=0.45):
    n = int(d * SR)
    crackle = (rng.random(n) < 0.012) * rng.standard_normal(n) * 5
    return (band(crackle, 1200, 9000) * 1.6 + band(noise(d), 2000, 8000) * 0.35) * np.linspace(0.6, 1, n) * np.exp(-np.linspace(0, 1, n) ** 6 * 4)


def notes(freqs, d, decay):
    x = clock(d)
    return np.concatenate([(np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x)) * np.exp(-x * decay) * np.minimum(x / 0.003, 1) for f in freqs]) * 0.5


def buzz(d=0.55):
    x = clock(d)
    return np.tanh(3 * np.sin(2 * np.pi * 165 * x)) * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 14 * x))) * np.minimum(x / 0.01, 1) * np.minimum((d - x) / 0.03, 1) * 0.35


def alarm():
    x = clock(0.12)
    return np.concatenate([np.tanh(2 * np.sin(2 * np.pi * f * x)) * np.minimum((0.12 - x) / 0.02, 1) * np.minimum(x / 0.005, 1) for f in (880, 660) * 3]) * 0.33


def ring():
    x = clock(0.7)
    return (np.sin(2 * np.pi * 1900 * x) + np.sin(2 * np.pi * 2350 * x)) * np.abs(np.sin(2 * np.pi * 11 * x)) * np.minimum((0.7 - x) / 0.05, 1) * 0.25


EFFECTS = {
    "pop": lambda: pop() * 0.5,
    "tick": lambda: pop(900) * 0.32,
    "slide": lambda: slide() * 0.6,
    "thump": lambda: thump() * 0.9,
    "no": lambda: notes([220, 165], 0.13, 6) * 0.75,
    "good": lambda: notes([523, 659, 784], 0.1, 5) * 0.7,
    "boop": lambda: notes([392, 523], 0.09, 12) * 0.7,
    "buzz": buzz,
    "alarm": alarm,
    "ring": ring,
    "click": lambda: band(noise(0.05), 1500, 7000) * np.exp(-clock(0.05) * 90) * 1.6,
    "clap": lambda: band(noise(0.12), 700, 4000) * fade(clock(0.12), 0.001, 0.025) * 1.8,
    "hum": lambda: notes([392, 440, 494, 440, 392], 0.2, 5) * 0.35,
    "rustle": lambda: rustle() * 0.6,
    "tear": lambda: tear() * 0.6,
}


# ---- music
def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


class Track:
    def __init__(self, length):
        self.n = int(length * SR)
        self.data = np.zeros((self.n, 2))

    def put(self, sound, at, gain=1.0, pan=0.0):
        i = max(0, int(at * SR))
        sound = sound[: max(0, self.n - i)]
        self.data[i : i + len(sound), 0] += sound * gain * np.sqrt(1 - pan)
        self.data[i : i + len(sound), 1] += sound * gain * np.sqrt(1 + pan)

    def level(self):
        peak = np.abs(self.data).max()
        return self.data / peak if peak > 0 else self.data


def marimba_note(m):
    x, f = clock(0.7), hz(m)
    return (np.sin(2 * np.pi * f * x) * np.exp(-x * 6.5) + 0.35 * np.sin(2 * np.pi * 3.93 * f * x) * np.exp(-x * 20) + 0.1 * np.sin(2 * np.pi * 9.2 * f * x) * np.exp(-x * 45)) * np.minimum(x / 0.002, 1)


def bass_note(m):
    x, f = clock(0.5), hz(m)
    return np.tanh(1.6 * (np.sin(2 * np.pi * f * x) + 0.35 * np.sin(4 * np.pi * f * x))) * np.exp(-x * 4.5) * np.minimum(x / 0.006, 1) * np.minimum((0.5 - x) / 0.05, 1)


def marimba(track, length, mood_at):
    """A marimba, a walking bass and a shaker at 112 beats a minute, with a light swing."""
    beat = 60 / 112
    bright = [(41, [65, 69, 72, 76]), (38, [65, 69, 72, 74]), (43, [65, 70, 74, 77]), (36, [64, 67, 70, 76])]
    dark = [(38, [62, 65, 69, 72]), (34, [62, 65, 70, 74]), (43, [62, 67, 70, 74]), (33, [61, 64, 69, 73])]
    riffs = [[0, None, 2, 1, None, 3, 2, None], [1, None, 0, 2, None, 1, 3, None], [0, 2, None, 3, None, 2, 1, None], [2, None, 1, 0, None, 1, 2, 3]]
    shaker = lambda: band(noise(0.07), 5000, 12000) * np.exp(-clock(0.07) * 60)  # noqa: E731
    wood = np.sin(2 * np.pi * 900 * clock(0.09)) * np.exp(-clock(0.09) * 55)
    bar = 0
    while bar * 4 * beat < length - 2:
        start, mood = bar * 4 * beat, mood_at(bar * 4 * beat + 0.5)
        low, quiet = mood != "bright", mood == "quiet"
        root, chord = (dark if low else bright)[bar % 4]
        walk = [root, root + (3 if low else 4), root + 7, root + (10 if bar % 2 else 9)]
        for q in range(4):
            x = start + q * beat
            if not (quiet and q % 2):
                track.put(bass_note(walk[q] + (0 if root > 35 else 12)), x, 0.5)
            if q % 2 and not quiet:
                track.put(wood, x, 0.16, 0.3)
            if not low:
                track.put(shaker(), x, 0.2, -0.4)
                track.put(shaker(), x + 0.62 * beat, 0.11, -0.4)
        for e, k in enumerate(riffs[bar % 4]):
            if k is None or (quiet and e % 4) or (mood == "dark" and e in (3, 7)):
                continue
            track.put(marimba_note(chord[k]), start + (e // 2 + (0.62 if e % 2 else 0)) * beat, 0.42, 0.3 if e % 2 else -0.25)
        bar += 1
    for i, m in enumerate((53, 65, 69, 72, 77)):
        track.put(marimba_note(m), length - 1.5 + i * 0.05, 0.5)


def pluck(track, length, mood_at):
    """Plucked strings and a soft kick at 100 beats a minute."""
    beat, cache = 0.6, {}

    def string(m):
        if m not in cache:
            n, period = int(1.1 * SR), int(SR / hz(m))
            loop = rng.uniform(-1, 1, period)
            loop, out, i = np.convolve(np.r_[loop, loop], np.ones(5) / 5, "same")[:period], np.empty(n), 0
            while i < n:
                k = min(period, n - i)
                out[i : i + k] = loop[:k]
                loop = 0.996 * (0.5 * loop + 0.5 * np.roll(loop, 1))
                i += k
            cache[m] = out * np.minimum(np.arange(n) / 60, 1) * np.exp(-np.arange(n) / SR * 2.2)
        return cache[m]

    x = clock(0.3)
    kick = np.sin(2 * np.pi * (50 * x + 4 * (1 - np.exp(-x * 40)))) * np.exp(-x * 14)
    bright = [(48, [60, 64, 67, 71]), (45, [60, 64, 69, 72]), (41, [60, 65, 69, 72]), (43, [59, 62, 67, 74])]
    dark = [(45, [57, 60, 64, 69]), (41, [57, 60, 65, 69]), (38, [57, 62, 65, 69]), (40, [56, 59, 64, 68])]
    bar = 0
    while bar * 4 * beat < length - 1.2:
        start, mood = bar * 4 * beat, mood_at(bar * 4 * beat + 0.4)
        root, chord = (bright if mood == "bright" else dark)[bar % 4]
        for e in range(8):
            at = start + e * beat / 2
            if at > length - 1.4:
                continue
            if e in (0, 3, 6):
                track.put(string(root), at, 0.62)
            if not (mood == "dark" and e % 2) and not (mood == "quiet" and e % 4):
                track.put(string(chord[[0, 2, 1, 3, 2, 1, 3, 2][e]]), at, 0.36 + 0.1 * (e % 4 == 0), 0.35 if e % 2 else -0.35)
            if e in (0, 4) and mood != "quiet":
                track.put(kick, at, 0.5)
            if e in (2, 6) and mood == "bright":
                track.put(rustle(0.09), at, 0.45)
        bar += 1
    for m in (48, 60, 64, 67, 72):
        track.put(string(m), length - 1.3, 0.5)


STYLES = {"marimba": marimba, "pluck": pluck, "none": None}


def read_voice(path):
    voice, rate = sf.read(path, dtype="float64")
    if voice.ndim > 1:
        voice = voice.mean(axis=1)
    if rate != SR:
        d = np.gcd(rate, SR)
        voice = resample_poly(voice, SR // d, rate // d)
    return voice


def mix(voice, timing, cues, length, music=None):
    """Returns the finished stereo sound, before its loudness is set."""
    music = {"style": "marimba", "volume": 1, "moods": {}, **(music or {})}
    if music["style"] not in STYLES:
        raise SystemExit(f'There is no music called "{music["style"]}". Use one of: {", ".join(STYLES)}.')
    wrong = {m for m in music["moods"].values() if m not in MOODS}
    if wrong:
        raise SystemExit(f'There is no mood called {", ".join(sorted(wrong))}. Use one of: {", ".join(MOODS)}.')
    unknown = {c[0] for c in cues} - set(EFFECTS)
    if unknown:
        raise SystemExit(f'There is no sound called {", ".join(sorted(unknown))}. Use one of: {", ".join(EFFECTS)}.')
    scenes = timing["scenes"].values() if isinstance(timing["scenes"], dict) else timing["scenes"]
    starts = [0] + [s["start"] - 0.12 for s in list(scenes)[1:]]

    def mood_at(t):
        return music["moods"].get(str(max(i for i, s in enumerate(starts) if s <= t) + 1), "bright")

    fx, tune, last = Track(length), Track(length), {}
    for name, at, gain in sorted(cues, key=lambda c: c[1]):
        if at - last.get(name, -9) < 0.06:  # the same sound twice at once is just louder
            continue
        last[name] = at
        fx.put(EFFECTS[name](), at, gain, rng.uniform(-0.35, 0.35))
    if STYLES[music["style"]]:
        STYLES[music["style"]](tune, length, mood_at)

    v = np.zeros(fx.n)
    v[: min(fx.n, len(voice))] = voice[: fx.n]
    v = sosfilt(butter(2, 75, "high", fs=SR, output="sos"), v)
    loud = v[np.abs(v) > 0.01]
    if not len(loud):
        raise SystemExit("The narration is silent.")
    v *= 0.105 / np.sqrt(np.mean(loud**2))
    # the music steps back while someone is speaking
    energy = np.convolve(np.abs(v[::480]), np.ones(25) / 25, "same")
    duck = np.repeat(1 - 0.62 * np.clip(energy / 0.05, 0, 1), 480)[: fx.n]
    duck = np.pad(duck, (0, fx.n - len(duck)), "edge")[:, None]
    out = v[:, None] + tune.level() * 0.2 * music["volume"] * duck + fx.level() * 0.34 * (0.3 + 0.7 * duck)
    f = int(0.6 * SR)
    out[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.2
    return np.tanh(out * 1.1) / 1.1


def set_loudness(raw, out):
    """Measure first, then apply, so quiet and loud parts keep their shape."""
    base = f"loudnorm=I={LOUDNESS}:TP={PEAK}:LRA=11"
    seen = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", f"{base}:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    m = json.loads(seen[seen.rindex("{") : seen.rindex("}") + 1])
    exact = f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", exact, "-ar", str(SR), out], check=True)


def main():
    p = argparse.ArgumentParser(description="Mix a reel's sound.")
    for name in ("timing", "voice", "cues", "reel", "out"):
        p.add_argument(f"--{name}", required=True)
    p.add_argument("--length", type=float, required=True)
    a = p.parse_args()
    read = lambda f: json.loads(Path(f).read_text())  # noqa: E731
    sound = mix(read_voice(a.voice), read(a.timing), read(a.cues), a.length, read(a.reel).get("music"))
    with tempfile.TemporaryDirectory() as d:
        sf.write(f"{d}/raw.wav", sound, SR, subtype="PCM_24")
        set_loudness(f"{d}/raw.wav", a.out)
    print(f"Sound is mixed: {a.length:.1f}s")


if __name__ == "__main__":
    main()

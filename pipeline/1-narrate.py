"""
Stage 1: Chatterbox TTS — script.md → narration.wav + scenes.json

Reads scripts/<concept>.md, generates one audio chunk per "# Scene N" section
using the cloned voice (voices/<name>-reference.wav), concatenates with 0.4s
silence between scenes, and records each scene's start time in scenes.json.

NOTE: synthesize PER SCENE (whole scene text in one Chatterbox call), not per
sentence. Chatterbox produces natural connective prosody across sentences when
it sees the full scene; isolating sentences + inserting gaps reads choppy/abrupt.
This per-scene version is the known-good config (see marcus-aurelius).
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path

import frontmatter
import numpy as np
import soundfile as sf
import torch
import torchaudio
from chatterbox.tts import ChatterboxTTS
from faster_whisper import WhisperModel

from spoken_words import heard_wrong, respell

ROOT = Path(__file__).resolve().parent.parent
GAP_SECONDS = 0.4
SILENCE_RMS_THRESHOLD = 0.02   # RMS below this (~ -34 dBFS) is silence (speech is -20 to -25 dB ≈ 0.05+)
SILENCE_WINDOW_MS = 50         # check RMS over windows of this duration
SILENCE_PAD_SECONDS = 0.15     # keep this much breathing room around speech


def trim_silence(wav: np.ndarray, sr: int) -> np.ndarray:
    """Trim leading and trailing silence from an audio array using windowed RMS.

    Chatterbox sometimes pads scenes with multiple seconds of low-level noise
    (breathing, model artifacts) before/after the actual speech. Pointwise
    amplitude checks miss this because individual peaks can poke above any
    reasonable threshold while the audio is still silence. We instead compute
    RMS over short windows and find the first/last window where the RMS
    crosses our speech threshold.
    """
    if wav.size == 0:
        return wav
    win = max(1, int(sr * SILENCE_WINDOW_MS / 1000))
    n_windows = wav.size // win
    if n_windows == 0:
        return wav
    # window-wise RMS
    trimmed_len = n_windows * win
    reshaped = wav[:trimmed_len].reshape(n_windows, win)
    rms = np.sqrt((reshaped ** 2).mean(axis=1))
    speech_windows = np.where(rms > SILENCE_RMS_THRESHOLD)[0]
    if speech_windows.size == 0:
        return wav  # all silence — return as-is rather than empty
    pad = int(SILENCE_PAD_SECONDS * sr)
    start = max(0, speech_windows[0] * win - pad)
    end = min(wav.size, (speech_windows[-1] + 1) * win + pad)
    return wav[start:end]


def best_take(model, listener, text: str, voice_ref: str, args) -> tuple[np.ndarray, list[str]]:
    """Speak the text until a listener hears every word right, or takes run out."""
    best: tuple[np.ndarray, list[str]] | None = None
    for take in range(1, args.takes + 1):
        torch.manual_seed(take)
        wav = model.generate(respell(text), audio_prompt_path=voice_ref, cfg_weight=args.cfg_weight,
                             exaggeration=args.exaggeration, temperature=args.temperature)
        wav = wav.detach().cpu().numpy().squeeze().astype(np.float32)
        audio = torchaudio.functional.resample(torch.from_numpy(wav), model.sr, 16000).numpy()
        segments, _ = listener.transcribe(audio, language="en")
        wrong = heard_wrong(text, " ".join(s.text for s in segments))
        print(f"    take {take}: {'all words clear' if not wrong else 'unclear: ' + ', '.join(wrong)}")
        if best is None or len(wrong) < len(best[1]):
            best = (wav, wrong)
        if not wrong:
            break
    return best


def split_scenes(body: str) -> list[dict]:
    """Split markdown body on `# Scene N` headers, return [{id, title, text}]."""
    pattern = re.compile(r"^#\s+Scene\s+(\d+)\s*[·\-:]?\s*(.*?)$", re.MULTILINE)
    parts = pattern.split(body)
    # parts = [pre, num, title, text, num, title, text, ...]
    scenes = []
    for i in range(1, len(parts), 3):
        num = int(parts[i])
        title = parts[i + 1].strip()
        text = parts[i + 2].strip()
        # collapse whitespace, keep sentence punctuation
        text = re.sub(r"\s+", " ", text)
        scenes.append({"id": f"s{num}", "title": title, "text": text})
    return scenes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script", help="path to scripts/<concept>.md")
    ap.add_argument("--device", default="cpu", choices=["cpu", "cuda", "mps"])
    ap.add_argument("--cfg-weight", type=float, default=0.5, dest="cfg_weight",
                    help="how closely to follow the reference voice (default 0.5; 0 crashes)")
    ap.add_argument("--exaggeration", type=float, default=0.35,
                    help="emotional intensity (default 0.35)")
    ap.add_argument("--temperature", type=float, default=0.55,
                    help="lower = steadier, more even speech (default 0.55)")
    ap.add_argument("--takes", type=int, default=3,
                    help="record a scene up to this many times if words come out wrong (default 3)")
    args = ap.parse_args()

    script_path = Path(args.script)
    concept = script_path.stem
    out_dir = ROOT / "out" / concept
    out_dir.mkdir(parents=True, exist_ok=True)

    post = frontmatter.load(script_path)
    voice_ref = ROOT / "voices" / f"{post.get('voice', 'my-voice')}-reference.wav"
    if not voice_ref.exists():
        raise FileNotFoundError(
            f"Voice reference not found at {voice_ref}.\n"
            "Record a 30s clean WAV reading calmly — see voices/RECORDING_SCRIPT.md"
        )

    scenes = split_scenes(post.content)
    if not scenes:
        raise ValueError(
            "No '# Scene N' headers found in script body. "
            "Each scene must start with a markdown header line like:\n"
            "  # Scene 1 · Title\n"
            "  # Scene 2 · Story\n"
            "(note the leading '#' and a space after 'Scene'). "
            f"Got body starting with:\n  {post.content[:200]!r}"
        )

    print(f"[narrate] loading Chatterbox on {args.device}…")
    model = ChatterboxTTS.from_pretrained(device=args.device)
    sr = model.sr  # 24000

    listener = WhisperModel("small.en", device="cpu", compute_type="int8")

    print(f"[narrate] generating {len(scenes)} scenes with cloned voice…")
    chunks: list[np.ndarray] = []
    scenes_meta: list[dict] = []
    cursor = 0.0
    gap = np.zeros(int(GAP_SECONDS * sr), dtype=np.float32)

    for scene in scenes:
        print(f"  · {scene['id']} ({scene['title']}): {scene['text'][:60]}…")
        wav, wrong = best_take(model, listener, scene["text"], str(voice_ref), args)
        if wrong:
            print(f"    still unclear after {args.takes} takes: {', '.join(wrong)}")
        raw_duration = len(wav) / sr
        wav = trim_silence(wav, sr)
        duration = len(wav) / sr
        if raw_duration - duration > 0.5:
            print(f"    trimmed {raw_duration - duration:.1f}s of silence")
        scenes_meta.append({
            "id": scene["id"],
            "title": scene["title"],
            "text": scene["text"],
            "start": cursor,
            "duration": duration,
        })
        chunks.append(wav)
        chunks.append(gap)
        cursor += duration + GAP_SECONDS

    full = np.concatenate(chunks)
    out_wav = out_dir / "narration.wav"
    sf.write(out_wav, full, sr)
    print(f"[narrate] wrote {out_wav} ({len(full)/sr:.1f}s @ {sr}Hz)")

    scenes_json = out_dir / "scenes.json"
    scenes_json.write_text(json.dumps({
        "concept": concept,
        "title": post.get("title"),
        "mood": post.get("mood", "thoughtful"),
        "template": post.get("template", "concept-explainer"),
        "sample_rate": sr,
        "total_duration": len(full) / sr,
        "scenes": scenes_meta,
    }, indent=2))
    print(f"[narrate] wrote {scenes_json}")


if __name__ == "__main__":
    main()

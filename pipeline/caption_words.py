"""Show the script's own words in captions, using WhisperX only for the timing.

WhisperX transcribes by ear, so it can caption "stood for" as "extrude for" or
"judgement" as "judgment". The script is already known, so its words win.
"""
from __future__ import annotations
import difflib
import re


def _key(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower())


def use_script_words(script_text: str, heard: list[dict]) -> list[dict]:
    """Return the script's words with start/end times taken from `heard`."""
    script = script_text.split()
    if not heard:
        return []
    matcher = difflib.SequenceMatcher(
        None, [_key(w) for w in script], [_key(w["word"]) for w in heard], autojunk=False
    )
    out: list[dict] = []
    for tag, a0, a1, b0, b1 in matcher.get_opcodes():
        if tag == "equal":
            out += [{**heard[b0 + i], "word": script[a0 + i]} for i in range(a1 - a0)]
            continue
        if a0 == a1:  # heard something that isn't in the script
            continue
        # Share the misheard stretch evenly between the script words it covers.
        # With no usable times, leave None: the compose stage interpolates.
        times = [t for w in heard[b0:b1] for t in (w["start"], w["end"]) if t is not None]
        n = a1 - a0
        for i in range(n):
            start = end = None
            if times:
                lo, step = min(times), (max(times) - min(times)) / n
                start, end = lo + step * i, lo + step * (i + 1)
            out.append({"word": script[a0 + i], "start": start, "end": end})
    return out


def fill_gaps(words: list[dict]) -> list[dict]:
    """Give words with no time (often spoken numbers) a share of the gap around them."""
    out = [dict(w) for w in words]
    i = 0
    while i < len(out):
        if out[i]["start"] is not None:
            i += 1
            continue
        j = i
        while j < len(out) and out[j]["start"] is None:
            j += 1
        lo = out[i - 1]["end"] if i else 0.0
        hi = out[j]["start"] if j < len(out) else lo + 0.3 * (j - i)
        step = max(hi - lo, 0.0) / (j - i)
        for k in range(i, j):
            out[k].update(start=round(lo + step * (k - i), 3), end=round(lo + step * (k - i + 1), 3))
        i = j
    return out

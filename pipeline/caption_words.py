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

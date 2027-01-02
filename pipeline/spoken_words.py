"""Help the cloned voice say every word clearly.

`respell` swaps hard words for spellings the voice reads correctly. Captions
still show the original. `heard_wrong` lists script words a listener missed.
"""
from __future__ import annotations
import difflib
import json
import re
from pathlib import Path

RESPELLINGS = Path(__file__).with_name("respellings.json")


def respell(text: str, table: dict[str, str] | None = None) -> str:
    if table is None:
        table = json.loads(RESPELLINGS.read_text())
    for word, sound in table.items():
        text = re.sub(rf"\b{re.escape(word)}\b", sound, text)
    return text


_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _number(match: re.Match) -> str:
    n = int(match.group())
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + (" " + _ONES[n % 10] if n % 10 else "")
    if n % 100 == 0 and n < 1000:
        return _ONES[n // 100] + " hundred"
    return match.group()


# British and American spellings sound the same, so a listener may write either.
_SAME_SOUND = {"licence": "license", "colour": "color", "grey": "gray", "centre": "center"}


def _words(text: str) -> list[str]:
    text = re.sub(r"\d+", _number, text.lower().replace("%", " percent")).replace("’", "'").replace("-", " ")
    words = re.sub(r"[^a-z0-9' ]", " ", text).replace("'", "").split()
    return [_SAME_SOUND.get(w, w) for w in words]


def heard_wrong(script: str, heard: str) -> list[str]:
    want, got = _words(script), _words(heard)
    # "teammate" and "team mate" are the same sound, so compare without spaces.
    wrong = []
    for tag, a0, a1, b0, b1 in difflib.SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
        if tag == "equal" or "".join(want[a0:a1]) == "".join(got[b0:b1]):
            continue
        wrong += want[a0:a1] or [f"(extra) {w}" for w in got[b0:b1]]
    return wrong

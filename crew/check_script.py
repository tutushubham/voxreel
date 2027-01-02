"""Check a script before the voice is recorded: length, opening and wording.

    python3 crew/check_script.py reels/01-code-reviewer/script.md --page tech

Exits with 1 if something must be fixed. It can't judge whether the
explanation is clear or complete. That is the audience critic's job.
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / ".claude" / "skills"
PAGES = Path(__file__).resolve().parent / "pages"
sys.path[:0] = [str(SKILLS / "ig-reel"), str(SKILLS / "ig-human")]
from detect import check_slop  # noqa: E402
from hookscore import DEALBREAKERS, words  # noqa: E402

# Measured from finished narration, pauses included. See crew/voice.md.
EASY_PACE = 171
FASTEST_PACE = 203
LONG_LINE_SECONDS = 4
HIDDEN = re.compile("[\u00ad\u200b-\u200f\u2060-\u2064\ufeff]")


def spoken_sentences(script: str) -> list[str]:
    """The words the voice will say. Headings are for the crew only."""
    lines = (line.strip() for line in script.splitlines())
    text = " ".join(line for line in lines if line and not line.startswith("#"))
    return re.findall(r"\S[^.!?]*[.!?]*", text)


def seconds(text: str, pace: float = EASY_PACE) -> float:
    return len(words(text)) * 60 / pace


def clock(total: float) -> str:
    return f"{int(total // 60)}:{int(total % 60):02d}"


def longest(page: str) -> int:
    return json.loads((PAGES / f"{page}.json").read_text(encoding="utf-8"))["longest_seconds"]


def words_over(text: str, pace: float, limit: int) -> int:
    """How many words to cut to fit the limit at this pace. Zero if it fits."""
    return max(0, len(words(text)) - int(limit * pace / 60))


def check(script: str, page: str = "tech") -> tuple[list[str], list[str]]:
    """Returns what must be fixed, and what is worth knowing."""
    sentences = spoken_sentences(script)
    if not sentences:
        return ["There are no spoken words in this script."], []
    text, limit = " ".join(sentences), longest(page)
    fix, notes = [], [f"Length: {len(words(text))} words. About {clock(seconds(text))} at an easy pace, "
                      f"{clock(seconds(text, FASTEST_PACE))} at the fastest."]

    if words_over(text, FASTEST_PACE, limit):
        fix.append(f"Too long. Cut {words_over(text, FASTEST_PACE, limit)} words to fit {clock(limit)} at the fastest pace, "
                   f"or {words_over(text, EASY_PACE, limit)} at an easy one.")
    elif words_over(text, EASY_PACE, limit):
        notes.append(f"It only fits {clock(limit)} if it is spoken fast. Cut {words_over(text, EASY_PACE, limit)} words for an easy pace.")
    fix += [f"Opening: {message}" for pattern, message in DEALBREAKERS if pattern.search(sentences[0])]
    if HIDDEN.search(script):
        fix.append("There are invisible characters in the text. Retype the line they are in.")

    lexicon = json.loads((SKILLS / "ig-human" / "slop.json").read_text(encoding="utf-8"))
    score, detail = check_slop(text, lexicon)
    if score < 100:
        notes.append(f"Overused phrases: {detail}.")
    long_lines = [s for s in sentences if seconds(s) > LONG_LINE_SECONDS]
    if long_lines:
        notes.append(f"Sentences that run past {LONG_LINE_SECONDS} seconds: {len(long_lines)}. "
                     "The picture must change during each one:")
        notes += [f"  {seconds(s):.1f}s  {s}" for s in long_lines]
    return fix, notes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script", type=Path)
    ap.add_argument("--page", default="tech", choices=sorted(f.stem for f in PAGES.glob("*.json")))
    args = ap.parse_args()
    fix, notes = check(args.script.read_text(encoding="utf-8"), args.page)
    print("\n".join(notes))
    print("\nFix before recording:\n" + "\n".join(f"- {f}" for f in fix) if fix else "\nReady to record.")
    return 1 if fix else 0


if __name__ == "__main__":
    sys.exit(main())

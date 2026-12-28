"""Record what each role used on a reel, and compare one reel with another.

    python3 crew/log.py add 01-code-reviewer scriptwriter --tokens 9000 --score 7
    python3 crew/log.py report 02-agent-studio --against 01-code-reviewer
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

REELS = Path(__file__).resolve().parent.parent / "reels"
USED = ("tokens", "tools", "seconds", "redos")
BOTS = ("power-hour-director", "content-researcher", "viral-trend-bot", "short-form-director",
        "scripting-bot", "reels-editor", "media-editor", "social-media-manager",
        "carousel-maker", "coach-assistant")


def add(reel: str, role: str, numbers: dict, root: Path = REELS) -> None:
    folder = root / reel
    folder.mkdir(parents=True, exist_ok=True)
    entry = {"role": role, **{k: v for k, v in numbers.items() if v is not None}}
    with (folder / "log.jsonl").open("a") as f:
        f.write(json.dumps(entry) + "\n")


def _entries(reel: str, root: Path) -> list[dict]:
    log = root / reel / "log.jsonl"
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def totals(reel: str, root: Path = REELS) -> dict[str, dict]:
    """Per role: everything used is added up, and the latest score counts."""
    roles: dict[str, dict] = {}
    for entry in _entries(reel, root):
        role = roles.setdefault(entry["role"], {})
        for key in USED:
            if key in entry:
                role[key] = role.get(key, 0) + entry[key]
        if "score" in entry:
            role["score"] = entry["score"]
    return roles


def credits(reel: str, root: Path = REELS) -> tuple[str, list[str]]:
    """What each bot made, and the bots with neither work nor a reason to skip."""
    entries = _entries(reel, root)
    lines, missing = [], []
    for bot in BOTS:
        made = [e["made"] for e in entries if e["role"] == bot and e.get("made")]
        skipped = [e["skipped"] for e in entries if e["role"] == bot and e.get("skipped")]
        if made:
            lines.append(f"- {bot}: made {', '.join(dict.fromkeys(made))}")
        elif skipped:
            lines.append(f"- {bot}: not needed, {skipped[-1]}")
        else:
            lines.append(f"- {bot}: DID NOT RUN")
            missing.append(bot)
    return "\n".join(lines), missing


def _sum(roles: dict[str, dict], key: str):
    values = [r[key] for r in roles.values() if key in r]
    return sum(values) if values else None


def _mean_score(roles: dict[str, dict]):
    values = [r["score"] for r in roles.values() if "score" in r]
    return round(sum(values) / len(values), 1) if values else None


def _show(value) -> str:
    if value is None:
        return "not recorded"
    return f"{int(value) if value == int(value) else value:,}"


def report(reel: str, against: str | None = None, root: Path = REELS) -> str:
    now = totals(reel, root)
    lines = ["| Role | Tokens | Tool calls | Seconds | Redos | Score |",
             "| --- | --- | --- | --- | --- | --- |"]
    for role, r in sorted(now.items(), key=lambda kv: -kv[1].get("tokens", 0)):
        lines.append(f"| {role} | " + " | ".join(_show(r.get(k)) for k in (*USED, "score")) + " |")
    lines.append("| **Whole reel** | " + " | ".join(_show(_sum(now, k)) for k in USED)
                 + f" | {_show(_mean_score(now))} |")
    unknown = [e["role"] for e in _entries(reel, root) if "tokens" not in e and not e.get("skipped")]
    if unknown:
        lines += ["", f"Tokens are missing for {len(unknown)} run(s), so the real total is higher: "
                      f"{', '.join(dict.fromkeys(unknown))}."]
    if against:
        before = totals(against, root)
        lines += ["", f"Compared with {against}:"]
        for key in USED:
            old, new = _sum(before, key), _sum(now, key)
            if not old or new is None:
                lines.append(f"- {key}: can't compare")
            else:
                lines.append(f"- {key}: {old:,} to {new:,} ({(new - old) / old:+.0%})")
        lines.append(f"- score: {_show(_mean_score(before))} to {_show(_mean_score(now))}")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    a = sub.add_parser("add")
    a.add_argument("reel")
    a.add_argument("role")
    for key in USED:
        a.add_argument(f"--{key}", type=int)
    a.add_argument("--score", type=float)
    outcome = a.add_mutually_exclusive_group()
    outcome.add_argument("--made", help="the files this bot made")
    outcome.add_argument("--skipped", help="why this bot was not needed")
    r = sub.add_parser("report")
    r.add_argument("reel")
    r.add_argument("--against")
    c = sub.add_parser("credits")
    c.add_argument("reel")
    args = ap.parse_args()
    if args.command == "add":
        add(args.reel, args.role, {k: getattr(args, k) for k in (*USED, "score", "made", "skipped")})
    elif args.command == "credits":
        text, missing = credits(args.reel)
        print(text)
        if missing:
            raise SystemExit(f"{len(missing)} of {len(BOTS)} bots have not done their job.")
    else:
        print(report(args.reel, args.against))


if __name__ == "__main__":
    main()

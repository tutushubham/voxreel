"""Keep real numbers for every reel, and prove or undo each change to the pipeline.

    python3 metrics/scorekeeper.py mark 03-agent-identity script start < session.json
    python3 metrics/scorekeeper.py mark 03-agent-identity script end < session.json
    python3 metrics/scorekeeper.py clock 03-agent-identity script on
    python3 metrics/scorekeeper.py video 03-agent-identity out/03-agent-identity/final --hook "true story" --look clay --topic security
    python3 metrics/scorekeeper.py verdict 03-agent-identity video yes --redos 1 --words "looks good"
    python3 metrics/scorekeeper.py audience 03-agent-identity out/03-agent-identity/final
    python3 metrics/scorekeeper.py change 03-agent-identity "Fresh chat for each reel" --metric cost_usd --target 10
    python3 metrics/scorekeeper.py judge 1 04-next-reel
    python3 metrics/scorekeeper.py board scoreboard.html

See metrics/README.md. A number that wasn't measured is "not recorded", never zero and never a guess.
"""
from __future__ import annotations
import argparse
import html
import json
import os
import statistics
import subprocess
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEPS = ("script", "voice", "video", "post")  # each ends where the author is asked for a yes
STAGES = ("script", "voice", "video")
COUNTERS = ("cost_usd", "input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens")
WORK = ("cost_usd", "tokens", "minutes")
DAYS = (3, 7, 28)
POSTS_NEEDED = 8
NONE = "not recorded"
INSTAGRAM = ("views", "reach", "likes", "comments", "saved", "shares", "reposts",
             "ig_reels_avg_watch_time", "reels_skip_rate")
YOUTUBE = ("views", "engagedViews", "likes", "comments", "shares", "averageViewDuration",
           "averageViewPercentage", "subscribersGained")
LOWER_IS_BETTER = {"cost_usd", "tokens", "minutes", "redos", "reels_skip_rate"}


class Stop(Exception):
    """A reason not to record something, in plain words."""


def store() -> Path:
    """Shared project files outlive one cloud machine, so use them when they exist."""
    if os.environ.get("REEL_METRICS"):
        return Path(os.environ["REEL_METRICS"])
    shared = Path("/mnt/project-files")
    return shared / "metrics" if shared.is_dir() else ROOT / "reels" / "_metrics"


def now() -> datetime:
    return datetime.now(timezone.utc)


# ---------- saving ----------

def _read(name: str) -> list[dict]:
    f = store() / f"{name}.jsonl"
    return [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()] if f.exists() else []


def _save(name: str, entry: dict) -> dict:
    if "/" in name or name.startswith("."):
        raise Stop("A reel's name can't contain / or start with a dot")
    entry = {"at": now().isoformat(timespec="seconds"), **entry}
    store().mkdir(parents=True, exist_ok=True)
    with (store() / f"{name}.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def reels() -> list[str]:
    return sorted(f.stem for f in store().glob("*.jsonl") if f.stem != "changes") if store().is_dir() else []


def _of(reel: str, kind: str) -> list[dict]:
    return [e for e in _read(reel) if e["kind"] == kind]


# ---------- cost, tokens and time ----------

def find_usage(record) -> dict | None:
    """The running totals, wherever they sit in the record Claude was given."""
    if isinstance(record, dict):
        if all(isinstance(record.get(k), (int, float)) for k in COUNTERS):
            return {k: record[k] for k in COUNTERS}
        record = list(record.values())
    if isinstance(record, list):
        for value in record:
            found = find_usage(value)
            if found:
                return found
    return None


def find_thread(record) -> str:
    if isinstance(record, dict):
        if str(record.get("id", "")).startswith("session_"):
            return record["id"]
        return next((t for t in map(find_thread, record.values()) if t), "")
    return ""


def mark(reel: str, step: str, edge: str, record: dict) -> dict:
    usage, thread = find_usage(record), find_thread(record)
    if not usage or not thread:
        raise Stop("That isn't a whole session record. Paste everything get_session returned")
    marks = sorted(({**e, "reel": r} for r in reels() for e in _of(r, "mark") if e["thread"] == thread),
                   key=lambda e: e["at"])
    last = marks[-1] if marks else None
    if last:
        lower = [k for k in COUNTERS if usage[k] < last["usage"][k]]
        if lower:
            raise Stop(f"{', '.join(lower)} went down since the last reading, and running totals can't. Copy the record again")
    is_open = bool(last and last["edge"] == "start")
    if edge == "start" and is_open:
        raise Stop(f"{last['step']} on {last['reel']} is still open in this chat. End it first, or both would be charged for the same work")
    if edge == "end" and not (is_open and (last["reel"], last["step"]) == (reel, step)):
        raise Stop(f"{step} on {reel} was never started in this chat, so its cost can't be known")
    if edge == "end" and usage == last["usage"]:
        raise Stop("The record hasn't moved since the start. It only updates when Claude finishes a reply, so read it first thing next time")
    return _save(reel, {"kind": "mark", "step": step, "edge": edge, "thread": thread, "usage": usage})


def clock(reel: str, step: str, edge: str) -> dict:
    """Working time, without the hours spent waiting for the author."""
    last = ([e for e in _of(reel, "clock") if e["step"] == step] or [{"edge": "off"}])[-1]
    if last["edge"] == edge:
        raise Stop(f"The clock for {step} is already {edge}")
    return _save(reel, {"kind": "clock", "step": step, "edge": edge})


def minutes(reel: str) -> dict[str, float]:
    spent, on = {}, {}
    for e in _of(reel, "clock"):
        if e["edge"] == "on":
            on[e["step"]] = datetime.fromisoformat(e["at"])
        elif e["step"] in on:
            gone = datetime.fromisoformat(e["at"]) - on.pop(e["step"])
            spent[e["step"]] = spent.get(e["step"], 0) + gone.total_seconds() / 60
    return spent


def work(reel: str) -> dict[str, dict]:
    """Per step: dollars and tokens between each start and its end, and the minutes on the clock."""
    steps, opened = {}, {}
    for e in _of(reel, "mark"):
        key = (e["thread"], e["step"])
        if e["edge"] == "start":
            opened[key] = e
        elif key in opened:
            s = opened.pop(key)
            used = {k: e["usage"][k] - s["usage"][k] for k in COUNTERS}
            row = steps.setdefault(e["step"], {"cost_usd": 0, "tokens": 0})
            row["cost_usd"] += used["cost_usd"]
            row["tokens"] += sum(v for k, v in used.items() if k != "cost_usd")
    for step, spent in minutes(reel).items():
        steps.setdefault(step, {})["minutes"] = spent
    return steps


# ---------- the video and its quality ----------

def video(reel: str, folder: Path, tags: dict) -> dict:
    f = folder / "video.mp4" if folder.is_dir() else folder
    try:
        info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(f)],
                                         capture_output=True, text=True, check=True).stdout)
    except subprocess.CalledProcessError as e:
        raise Stop(f"The video can't be read: {e.stderr.strip()}") from None
    kinds = {s["codec_type"]: s for s in info["streams"]}
    if "video" not in kinds:
        raise Stop("That file has no picture")
    top, bottom = map(int, kinds["video"]["avg_frame_rate"].split("/"))
    checks = f.parent / "checks.json"
    passed = json.loads(checks.read_text(encoding="utf-8")).get("passed") if checks.exists() else None
    return _save(reel, {"kind": "video", "file": f.name, "seconds": round(float(info["format"]["duration"]), 1),
                        "width": kinds["video"]["width"], "height": kinds["video"]["height"],
                        "fps": round(top / bottom, 2) if bottom else None, "sound": "audio" in kinds,
                        "megabytes": round(int(info["format"]["size"]) / 1e6, 1), "checks_passed": passed,
                        **{k: v for k, v in tags.items() if v}})


# ---------- what viewers did ----------

def posting():
    """The keys and web calls live in the posting step."""
    sys.path.insert(0, str(ROOT / "posting"))
    try:
        import post
    except ImportError:
        raise Stop("The posting step isn't in this copy yet, so there is nothing to read from") from None
    return post


def due(reel: str, platform: str, posted_at: str, today: datetime | None = None) -> list[int]:
    """Which readings can be taken fairly today.

    Instagram only gives totals up to now, so its reading must be close to the day. YouTube can
    give totals up to a past date, but takes up to three days to fill them in.
    """
    age = ((today or now()) - datetime.fromisoformat(posted_at.replace("Z", "+00:00"))).total_seconds() / 86400
    have = {e["day"] for e in _of(reel, "audience") if e["platform"] == platform}
    return [d for d in DAYS if d not in have and (d <= age < d + 2 if platform == "instagram" else age >= d + 3)]


def read_instagram(post, media: str) -> dict:
    token, numbers = post.secret("INSTAGRAM_TOKEN"), {}
    for name in INSTAGRAM:  # one at a time, so one missing number doesn't lose the rest
        try:
            data = post.call("GET", f"{post.GRAPH}/{media}/insights?metric={name}", token=token)[2].get("data", [])
        except post.Stop as e:
            if name == "views":
                raise Stop(str(e)) from None
            continue
        if data:
            value = data[0].get("total_value") or (data[0].get("values") or [{}])[0]
            if value.get("value") is not None:
                numbers[name] = value["value"]
    return numbers


def read_youtube(post, video_id: str, posted_at: str, day: int) -> dict:
    start = datetime.fromisoformat(posted_at.replace("Z", "+00:00")).date()
    query = urllib.parse.urlencode({"ids": "channel==MINE", "filters": f"video=={video_id}", "metrics": ",".join(YOUTUBE),
                                    "startDate": start - timedelta(days=1), "endDate": start + timedelta(days=day)})
    try:
        body = post.call("GET", f"https://youtubeanalytics.googleapis.com/v2/reports?{query}", token=post.youtube_token())[2]
    except post.Stop as e:
        raise Stop(str(e)) from None
    if not body.get("rows"):
        return {}
    return dict(zip([c["name"] for c in body["columnHeaders"]], body["rows"][0]))


def audience(reel: str, folder: Path) -> list[str]:
    f = folder / "posted.json"
    if not f.exists():
        raise Stop("This reel hasn't been posted, so it has no viewers yet")
    said = []
    for platform, p in json.loads(f.read_text(encoding="utf-8")).items():
        if p.get("state") != "posted" or not p.get("at"):
            said.append(f"{platform}: not posted")
            continue
        days = due(reel, platform, p["at"])
        if not days:
            said.append(f"{platform}: no reading is due today")
        for day in days:
            post = posting()
            n = read_instagram(post, p["id"]) if platform == "instagram" else read_youtube(post, p["id"], p["at"], day)
            if n:
                _save(reel, {"kind": "audience", "platform": platform, "day": day, "numbers": n})
            said.append(f"{platform}, day {day}: {f'{len(n)} numbers saved' if n else 'no numbers yet'}")
    return said


# ---------- looking numbers up ----------

def measured(reel: str, what: str) -> dict[str, float]:
    return {step: w[what] for step, w in work(reel).items() if what in w}


def value(reel: str, metric: str):
    """One number, or None. Examples: cost_usd, cost_usd:voice, redos, critic, instagram:views:7"""
    parts = metric.split(":")
    if parts[0] in WORK and len(parts) <= 2:
        found = measured(reel, parts[0])
        if len(parts) == 2:
            found = {k: v for k, v in found.items() if k == parts[1]}
        return round(sum(found.values()), 2) if found else None
    if metric == "redos":
        latest = {e["stage"]: e["redos"] for e in _of(reel, "verdict") if e.get("redos") is not None}
        return sum(latest.values()) if latest else None
    if metric == "critic":
        scores = _of(reel, "critic")
        return scores[-1]["score"] if scores else None
    if len(parts) == 3 and parts[0] in ("instagram", "youtube") and parts[2].isdigit():
        found = [e["numbers"].get(parts[1]) for e in _of(reel, "audience")
                 if e["platform"] == parts[0] and e["day"] == int(parts[2])]
        return found[-1] if found else None
    raise Stop(f'"{metric}" isn\'t a number I keep. Try cost_usd, tokens, minutes, redos, critic, cost_usd:voice or instagram:views:7')


def quality(reel: str) -> dict:
    last = {e["stage"]: e["accepted"] for e in _of(reel, "verdict")}
    clips = _of(reel, "video")
    return {"accepted": last.get("video"), "checks": clips[-1].get("checks_passed") if clips else None,
            "redos": value(reel, "redos")}


# ---------- the improvement loop ----------

def changes() -> list[dict]:
    """Each change with its latest result."""
    found = {}
    for e in _read("changes"):
        if e["kind"] == "change":
            found[e["id"]] = {**e, "result": "waiting", "why": ""}
        else:
            found[e["id"]].update(result=e["result"], why=e["why"], tested_on=e["tested_on"])
    return list(found.values())


def change(reel: str, what: str, metric: str, target: float) -> dict:
    value(reel, metric)  # refuses a metric nobody measures
    same = [c for c in changes() if c["from"] == reel]
    if len(same) >= 3:
        raise Stop("Three changes at most from one reel, or nobody can tell which one worked")
    if any(c["metric"] == metric and c["result"] == "waiting" for c in changes()):
        raise Stop(f"Another change is already being judged by {metric}. Judge that one first")
    return _save("changes", {"kind": "change", "id": len(changes()) + 1, "from": reel, "what": what,
                             "metric": metric, "target": target})


def _verdict(c: dict, reel: str) -> tuple[str, str]:
    metric, old_reel = c["metric"], c["from"]
    viewers = metric.startswith(("instagram:", "youtube:"))
    lower = (metric.split(":")[1] if viewers else metric.split(":")[0]) in LOWER_IS_BETTER
    if viewers:
        before = [v for r in reels() if r <= old_reel and (v := value(r, metric)) is not None][-POSTS_NEEDED:]
        after = [v for r in reels() if r > old_reel and (v := value(r, metric)) is not None][:POSTS_NEEDED]
        if min(len(before), len(after)) < POSTS_NEEDED:
            return "waiting", f"needs {POSTS_NEEDED} posts on each side, has {len(before)} and {len(after)}"
        old, new = statistics.median(before), statistics.median(after)
    else:
        old, new = value(old_reel, metric), value(reel, metric)
        if old is None or new is None:
            return "waiting", f"{metric} is {NONE} for {old_reel if old is None else reel}"
        if metric in WORK and set(measured(old_reel, metric)) != set(measured(reel, metric)):
            return "waiting", "the two reels didn't have the same steps measured, so the totals can't be compared"
        was, is_now = quality(old_reel), quality(reel)
        if is_now["checks"] is False:
            return "undo", "the video failed its checks"
        if is_now["accepted"] is False:
            return "undo", "the author didn't accept the video"
        if is_now["accepted"] is None or is_now["checks"] is None:
            return "waiting", "the author's verdict or the final checks are missing"
        if was["redos"] is not None and is_now["redos"] is not None and is_now["redos"] > was["redos"]:
            return "undo", f"the author asked for more redos, {was['redos']} to {is_now['redos']}"
    better, hit = (new < old, new <= c["target"]) if lower else (new > old, new >= c["target"])
    line = f"{metric} went from {old:g} to {new:g}, target {c['target']:g}"
    return ("keep", line + (" reached" if hit else " not reached yet")) if better else ("undo", line)


def judge(number: int, reel: str) -> dict:
    c = next((c for c in changes() if c["id"] == number), None)
    if not c:
        raise Stop(f"There is no change {number}")
    if reel <= c["from"]:
        raise Stop("A change is tested on a later reel than the one it came from")
    result, why = _verdict(c, reel)
    if result != "waiting":
        _save("changes", {"kind": "result", "id": number, "result": result, "why": why, "tested_on": reel})
    return {**c, "result": result, "why": why}


# ---------- the scoreboard ----------

def _show(v, form: str = "{:,.0f}") -> str:
    return NONE if v is None else ("yes" if v else "no") if isinstance(v, bool) else form.format(v)


def rows() -> list[tuple[str, list[str]]]:
    names, out = reels(), []
    clips = {r: (_of(r, "video") or [{}])[-1] for r in names}

    def line(title, get, form="{:,.0f}"):
        out.append((title, [_show(get(r), form) for r in names]))
    line("Cost, list price estimate", lambda r: value(r, "cost_usd"), "${:,.2f}")
    line("Tokens", lambda r: value(r, "tokens"))
    line("Working minutes", lambda r: value(r, "minutes"))
    out.append(("Steps with a measured cost", [f"{len(measured(r, 'cost_usd'))} of {len(STEPS)}" for r in names]))
    line("Passed its final checks", lambda r: quality(r)["checks"])
    line("You accepted the video", lambda r: quality(r)["accepted"])
    line("Redos you asked for", lambda r: value(r, "redos"))
    line("Critic's score out of 10 (opinion)", lambda r: value(r, "critic"), "{:.1f}")
    line("Length in seconds", lambda r: clips[r].get("seconds"))
    for key in ("hook", "look", "topic"):
        out.append((key.capitalize(), [clips[r].get(key, NONE) for r in names]))
    for platform, wanted in (("instagram", (("views", "views"), ("likes", "likes"), ("saved", "saves"), ("shares", "shares"),
                                            ("reels_skip_rate", "skipped early, %"))),
                             ("youtube", (("views", "views"), ("likes", "likes"), ("shares", "shares"),
                                          ("averageViewPercentage", "average watched, %"), ("subscribersGained", "new followers")))):
        for metric, words in wanted:
            line(f"{'Instagram' if platform == 'instagram' else 'YouTube'} {words}, day 7",
                 lambda r, p=platform, m=metric: value(r, f"{p}:{m}:7"))
    out.append(("Ad clicks", [NONE] * len(names)))
    return out


def board() -> str:
    e, names = html.escape, reels()

    def cell(v):
        return f'<td class="none">{e(v)}</td>' if v == NONE else f"<td>{e(v)}</td>"
    body = "".join(f'<tr><th scope="row">{e(t)}</th>{"".join(map(cell, v))}</tr>' for t, v in rows())
    steps = "".join(f"<tr><th scope='row'>{e(r)}: {e(s)}</th>{cell(_show(w.get('cost_usd'), '${:,.2f}'))}{cell(_show(w.get('tokens')))}{cell(_show(w.get('minutes')))}</tr>"
                    for r in names for s, w in work(r).items())
    tested = "".join(f"<tr><th scope='row'>{c['id']}. {e(c['what'])}</th><td>{e(c['metric'])}, target {c['target']:g}</td>"
                     f"<td>{e(c['result'])}</td><td>{e(c['why'])}</td></tr>" for c in changes())
    costs = {r: value(r, "cost_usd") for r in names}
    most = max([c for c in costs.values() if c] or [1])
    bars = "".join(f'<div class="bar"><span>{e(r)}</span><span>{f'<i style="width:{c / most * 100:.0f}%"></i>' if c else ''}</span><b>{_show(c, "${:,.2f}")}</b></div>'
                   for r, c in costs.items())
    template = (Path(__file__).parent / "board.html").read_text(encoding="utf-8")
    for key, text in {"HEAD": "".join(f'<th scope="col">{e(r)}</th>' for r in names), "ROWS": body,
                      "STEPS": steps or '<tr><td colspan="4" class="none">No step has been measured yet.</td></tr>',
                      "BARS": bars, "CHANGES": tested or '<tr><td colspan="4" class="none">No changes yet.</td></tr>',
                      "DATE": now().strftime("%-d %B %Y")}.items():
        template = template.replace(f"<!--{key}-->", text)
    return template


# ---------- commands ----------

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="do", required=True)
    a = sub.add_parser("mark", help="paste the whole get_session answer on standard input")
    a.add_argument("reel"), a.add_argument("step", choices=STEPS), a.add_argument("edge", choices=("start", "end"))
    a = sub.add_parser("clock")
    a.add_argument("reel"), a.add_argument("step", choices=STEPS), a.add_argument("edge", choices=("on", "off"))
    a = sub.add_parser("video")
    a.add_argument("reel"), a.add_argument("folder", type=Path)
    for tag in ("hook", "look", "topic"):
        a.add_argument(f"--{tag}")
    a = sub.add_parser("verdict", help="what the author said")
    a.add_argument("reel"), a.add_argument("stage", choices=STAGES), a.add_argument("accepted", choices=("yes", "no"))
    a.add_argument("--redos", type=int, help="how many times the author has sent this stage back so far")
    a.add_argument("--words", required=True, help="the author's own words")
    a = sub.add_parser("critic")
    a.add_argument("reel"), a.add_argument("score", type=float)
    a = sub.add_parser("audience")
    a.add_argument("reel"), a.add_argument("folder", type=Path)
    a = sub.add_parser("change")
    a.add_argument("reel"), a.add_argument("what"), a.add_argument("--metric", required=True)
    a.add_argument("--target", type=float, required=True)
    a = sub.add_parser("judge")
    a.add_argument("number", type=int), a.add_argument("reel")
    a = sub.add_parser("board")
    a.add_argument("file", type=Path)
    a = p.parse_args()
    try:
        if a.do == "mark":
            try:
                record = json.load(sys.stdin)
            except json.JSONDecodeError as e:
                raise Stop(f"The pasted record is broken: {e}") from None
            mark(a.reel, a.step, a.edge, record)
            print(f"{a.step} {'started' if a.edge == 'start' else 'ended'} on {a.reel}")
        elif a.do == "clock":
            clock(a.reel, a.step, a.edge)
        elif a.do == "video":
            print(json.dumps(video(a.reel, a.folder, {"hook": a.hook, "look": a.look, "topic": a.topic})))
        elif a.do == "verdict":
            _save(a.reel, {"kind": "verdict", "stage": a.stage, "accepted": a.accepted == "yes", "redos": a.redos, "words": a.words})
        elif a.do == "critic":
            _save(a.reel, {"kind": "critic", "score": a.score})
        elif a.do == "audience":
            print("\n".join(audience(a.reel, a.folder)))
        elif a.do == "change":
            print(f"Change {change(a.reel, a.what, a.metric, a.target)['id']} recorded")
        elif a.do == "judge":
            c = judge(a.number, a.reel)
            print(f"{c['result']}: {c['why']}")
        else:
            a.file.write_text(board(), encoding="utf-8")
            print(f"Saved {a.file}")
    except Stop as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

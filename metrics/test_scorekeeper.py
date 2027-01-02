"""No test here talks to Instagram or YouTube."""
import json
import subprocess
import types
from datetime import datetime, timedelta, timezone

import pytest

import scorekeeper as s

POSTED = "2027-01-10T10:00:00+00:00"


@pytest.fixture(autouse=True)
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv("REEL_METRICS", str(tmp_path / "m"))
    return tmp_path


@pytest.fixture
def clock(monkeypatch):
    t = [datetime(2027, 1, 1, tzinfo=timezone.utc)]
    monkeypatch.setattr(s, "now", lambda: t[0])
    return lambda minutes: t.__setitem__(0, t[0] + timedelta(minutes=minutes))


def record(cost, tokens=0, thread="session_a"):
    return {"ccr": {"id": thread, "external_metadata": {"usage": {
        "cost_usd": cost, "input_tokens": 0, "output_tokens": tokens, "cache_read_tokens": 0, "cache_write_tokens": 0}}}}


def step(reel, name, cost, clock):
    chat = f"session_{reel}_{name}"
    s.mark(reel, name, "start", record(1, thread=chat))
    clock(5)
    s.mark(reel, name, "end", record(1 + cost, 100, thread=chat))


def good(reel, redos=0, accepted=True, checks=True):
    s._save(reel, {"kind": "verdict", "stage": "video", "accepted": accepted, "redos": redos, "words": "x"})
    s._save(reel, {"kind": "video", "seconds": 170, "checks_passed": checks})


def test_cost_is_the_difference_between_two_readings(clock):
    s.mark("01", "script", "start", record(50, 1000))
    clock(12)
    s.mark("01", "script", "end", record(53.5, 1800))
    assert s.work("01") == {"script": {"cost_usd": 3.5, "tokens": 800}}


def test_totals_that_go_down_are_refused(clock):
    s.mark("01", "script", "start", record(50))
    with pytest.raises(s.Stop, match="went down"):
        s.mark("01", "script", "end", record(5))


def test_two_open_steps_in_one_chat_are_refused(clock):
    s.mark("01", "script", "start", record(1))
    with pytest.raises(s.Stop, match="still open"):
        s.mark("02", "voice", "start", record(1))


def test_an_end_needs_its_own_start(clock):
    with pytest.raises(s.Stop, match="never started"):
        s.mark("01", "script", "end", record(1))


def test_a_stale_reading_is_refused(clock):
    s.mark("01", "script", "start", record(5))
    with pytest.raises(s.Stop, match="hasn't moved"):
        s.mark("01", "script", "end", record(5))


def test_waiting_for_the_author_is_not_working_time(clock):
    for work, wait in ((10, 600), (5, 0)):
        s.clock("01", "script", "on")
        clock(work)
        s.clock("01", "script", "off")
        clock(wait)
    assert s.value("01", "minutes") == 15
    assert s.value("01", "cost_usd") is None


def test_half_a_record_is_refused():
    with pytest.raises(s.Stop, match="whole session record"):
        s.mark("01", "script", "start", {"usage": {"cost_usd": 3}})


def test_an_open_step_and_an_unmeasured_reel_have_no_cost(clock):
    s.mark("01", "script", "start", record(1))
    assert s.value("01", "cost_usd") is None
    assert dict(s.rows())["Cost, list price estimate"] == [s.NONE]


def test_cheaper_and_still_good_is_kept(clock):
    step("01", "script", 10, clock), step("02", "script", 6, clock)
    good("01"), good("02")
    s.change("01", "fresh chat", "cost_usd", 5)
    assert s.judge(1, "02")["result"] == "keep"
    assert "not reached yet" in s.changes()[0]["why"]


@pytest.mark.parametrize("cost,bad", [(12, {}), (6, {"accepted": False}), (6, {"checks": False}), (6, {"redos": 2})])
def test_dearer_or_worse_is_undone(clock, cost, bad):
    step("01", "script", 10, clock), step("02", "script", cost, clock)
    good("01"), good("02", **bad)
    s.change("01", "fresh chat", "cost_usd", 5)
    assert s.judge(1, "02")["result"] == "undo"


def test_missing_steps_are_not_a_saving(clock):
    step("01", "script", 10, clock), step("01", "video", 10, clock), step("02", "script", 6, clock)
    good("01"), good("02")
    s.change("01", "fresh chat", "cost_usd", 5)
    assert s.judge(1, "02")["result"] == "waiting"


def test_no_verdict_yet_means_wait(clock):
    step("01", "script", 10, clock), step("02", "script", 6, clock)
    s.change("01", "fresh chat", "cost_usd", 5)
    assert s.judge(1, "02")["result"] == "waiting"
    assert s.changes()[0]["result"] == "waiting"


def test_views_need_eight_posts_on_each_side():
    def seen(n, views):
        s._save(f"{n:02}", {"kind": "audience", "platform": "instagram", "day": 7, "numbers": {"views": views}})
    for n in range(1, 16):
        seen(n, 100 if n <= 8 else 300)
    s.change("08", "true story hooks", "instagram:views:7", 200)
    assert s.judge(1, "15")["result"] == "waiting"
    seen(16, 300)
    assert s.judge(1, "16")["result"] == "keep"


def test_at_most_three_changes_and_one_per_number():
    for m in ("redos", "critic", "minutes"):
        s.change("01", m, m, 1)
    with pytest.raises(s.Stop, match="Three changes"):
        s.change("01", "x", "tokens", 1)
    with pytest.raises(s.Stop, match="already being judged"):
        s.change("02", "x", "redos", 1)
    with pytest.raises(s.Stop, match="isn't a number I keep"):
        s.change("02", "x", "vibes", 1)


def test_readings_are_only_taken_when_they_are_fair():
    at = lambda days: datetime.fromisoformat(POSTED) + timedelta(days=days)
    assert s.due("01", "instagram", POSTED, at(3.5)) == [3]
    assert s.due("01", "instagram", POSTED, at(6)) == []
    assert s.due("01", "youtube", POSTED, at(5)) == []
    assert s.due("01", "youtube", POSTED, at(10)) == [3, 7]


def test_audience_numbers_are_saved_and_missing_ones_left_out(folder, monkeypatch):
    class Stop(Exception):
        pass

    def call(method, url, token="", form=None):
        assert method == "GET"
        if "youtubeanalytics" in url:
            return 200, {}, {"columnHeaders": [{"name": "views"}, {"name": "likes"}], "rows": [[40, 2]]}
        name = url.split("metric=")[1]
        if name == "reels_skip_rate":
            raise Stop("not available")
        return 200, {}, {"data": [{"name": name, "values": [{"value": 9}]}]}
    monkeypatch.setattr(s, "posting", lambda: types.SimpleNamespace(
        Stop=Stop, GRAPH="g", call=call, secret=lambda n: "k", youtube_token=lambda: "k"))
    monkeypatch.setattr(s, "now", lambda: datetime.fromisoformat(POSTED) + timedelta(days=7.2))
    (folder / "posted.json").write_text(json.dumps({p: {"state": "posted", "id": "1", "at": POSTED} for p in ("instagram", "youtube")}))
    s.audience("01", folder)
    assert s.value("01", "instagram:views:7") == 9
    assert s.value("01", "instagram:reels_skip_rate:7") is None
    assert s.value("01", "youtube:likes:3") == 2
    assert s.value("01", "youtube:likes:7") is None


def test_video_details_come_from_the_file(folder):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=90x160:r=60:d=2", "-pix_fmt", "yuv420p",
                    str(folder / "video.mp4")], check=True)
    (folder / "checks.json").write_text('{"passed": true}')
    v = s.video("01", folder, {"look": "clay", "hook": None})
    assert (v["seconds"], v["fps"], v["sound"], v["checks_passed"], v["look"]) == (2, 60, False, True, "clay")
    assert "hook" not in v


def test_the_page_shows_names_as_text():
    s._save("<u>", {"kind": "critic", "score": 7})
    page = s.board()
    assert "&lt;u&gt;" in page and "<u>" not in page and "<!--ROWS-->" not in page

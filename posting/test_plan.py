import json
from datetime import date, datetime

import pytest

import plan
import post as p


@pytest.fixture
def made(tmp_path, monkeypatch):
    (tmp_path / "content").mkdir()
    (tmp_path / "content/settings.json").write_text('{"days": ["wed", "sun"], "time": "20:00", "zone": "Asia/Kolkata"}')
    (tmp_path / "content/list.csv").write_text(
        "reel,title,not_before,source\nr1,One,2027-01-03,\nr2,Two,2027-01-06,\nr3,Three,,a topic\n")
    rows, settings = plan.load(tmp_path / "content/list.csv")
    sent = []

    def post(final, place):
        if place in fails:
            raise p.Stop("no connection")
        sent.append((final.parent.name, place))
        p.remember(final, place, state="posted", at="2027-01-06T14:31:00+00:00")
        return "link"
    fails = set()
    monkeypatch.setattr(p, "post", post)

    def yes(reel, on=("instagram", "youtube")):
        d = tmp_path / reel / "final"
        d.mkdir(parents=True)
        (d / "approval.json").write_text(json.dumps({"on": list(on)}))
    return rows, settings, sent, yes, fails


def at(settings, *when):
    return datetime(*when, tzinfo=settings["zone"])


def test_every_reel_gets_its_own_day_and_never_too_early(made):
    rows, settings, *_ = made
    days = [(d, r["reel"] if r else None) for d, r in plan.forecast(rows, settings, at(settings, 2027, 1, 2, 12))]
    assert days == [(date(2027, 1, 3), "r1"), (date(2027, 1, 6), "r2"), (date(2027, 1, 10), "r3")]
    assert plan.forecast(rows, settings, at(settings, 2027, 1, 3, 21))[0][0] == date(2027, 1, 6)


def test_an_approved_reel_goes_out_once_on_its_day(made):
    rows, settings, sent, yes, _ = made
    yes("r2")
    for when in ((2027, 1, 5, 21), (2027, 1, 6, 19)):
        assert plan.due(rows, settings, at(settings, *when))[0]
    assert sent == []
    evening = at(settings, 2027, 1, 6, 20, 1)
    assert plan.due(rows, settings, evening)[0]
    assert sent == [("r2", "instagram"), ("r2", "youtube")]
    yes("r1")
    assert "already out" in plan.due(rows, settings, evening)[1] and len(sent) == 2


def test_without_a_yes_nothing_goes_out(made):
    rows, settings, sent, *_ = made
    fine, said = plan.due(rows, settings, at(settings, 2027, 1, 6, 21))
    assert not fine and "Nothing is approved" in said and sent == []


def test_one_place_failing_doesnt_stop_or_repeat_the_other(made):
    rows, settings, sent, yes, fails = made
    yes("r1")
    fails.add("instagram")
    evening = at(settings, 2027, 1, 6, 20, 5)
    fine, said = plan.due(rows, settings, evening)
    assert not fine and "instagram: NOT posted" in said and sent == [("r1", "youtube")]
    fails.clear()
    assert plan.due(rows, settings, evening)[0]
    assert sent == [("r1", "youtube"), ("r1", "instagram")]


def test_the_calendar_flags_what_is_late(made):
    rows, settings, _, yes, _ = made
    yes("r1")
    text = plan.show(rows, settings, at(settings, 2027, 1, 2, 12))
    assert "| One | approved |" in text and "| Two | not started (late) |" in text and "| Three | not started |" in text

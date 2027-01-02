from pathlib import Path

from log import BOTS, add, credits, report, totals


def test_repeat_runs_add_up_and_latest_score_counts(tmp_path):
    add("r1", "editor", {"tokens": 100, "redos": 0, "score": 5}, tmp_path)
    add("r1", "editor", {"tokens": 50, "redos": 1, "score": 8}, tmp_path)
    assert totals("r1", tmp_path) == {"editor": {"tokens": 150, "redos": 1, "score": 8}}


def test_missing_numbers_are_not_counted_as_zero(tmp_path):
    add("r1", "editor", {"tokens": None, "score": 7}, tmp_path)
    assert "| editor | not recorded |" in report("r1", root=tmp_path)


def test_comparison_shows_the_change(tmp_path):
    add("r1", "editor", {"tokens": 200, "score": 7}, tmp_path)
    add("r2", "editor", {"tokens": 150, "score": 8}, tmp_path)
    text = report("r2", "r1", tmp_path)
    assert "- tokens: 200 to 150 (-25%)" in text
    assert "- score: 7 to 8" in text
    assert "- seconds: can't compare" in text


def test_credits_name_any_bot_that_did_not_run(tmp_path):
    for bot in BOTS[2:]:
        add("r1", bot, {"made": "a file"}, tmp_path)
    add("r1", BOTS[0], {"skipped": "nothing to plan"}, tmp_path)
    text, missing = credits("r1", tmp_path)
    assert missing == [BOTS[1]]
    assert f"{BOTS[0]}: not needed, nothing to plan" in text


def test_nobody_ran_before_the_log_exists(tmp_path):
    assert credits("new", tmp_path)[1] == list(BOTS)


def test_every_bot_has_a_sheet():
    agents = Path(__file__).parent.parent / ".claude" / "agents"
    assert all((agents / f"{bot}.md").exists() for bot in BOTS)


def test_report_says_when_a_run_has_no_token_count(tmp_path):
    add("r1", "audience-critic", {"tokens": 100}, tmp_path)
    assert "Tokens are missing" not in report("r1", root=tmp_path)
    add("r1", "audience-critic", {"score": 8}, tmp_path)
    assert "Tokens are missing for 1 run(s)" in report("r1", root=tmp_path)

from log import add, report, totals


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

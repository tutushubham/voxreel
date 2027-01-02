import json

from check_script import FASTEST_PACE, PAGES, check, seconds, spoken_sentences


def test_headings_are_not_spoken():
    assert spoken_sentences("# Scene 1\n\nIt works. Here's why.") == ["It works.", "Here's why."]


def test_length_matches_the_recorded_reels():
    assert abs(seconds("word " * 152) - 53.5) < 1
    assert abs(seconds("word " * 584, FASTEST_PACE) - 172.6) < 1


def test_too_long_says_how_much_to_cut():
    fix, _ = check("word " * 700 + ".")
    assert any("Cut 108 words" in f for f in fix)


def test_a_script_that_only_fits_when_rushed_gets_a_note():
    fix, notes = check("word " * 550 + ".")
    assert fix == []
    assert any("spoken fast" in n for n in notes)


def test_greeting_and_hidden_characters_must_be_fixed():
    fix, _ = check("Hey guys, a bug got\u200b through.")
    assert len(fix) == 2


def test_long_sentences_are_listed_for_the_storyboard():
    _, notes = check("Short one. " + "word " * 20 + "end.")
    assert any(n.startswith("Sentences that run past 4 seconds: 1.") for n in notes)


def test_empty_script_is_not_ready():
    assert check("# Scene 1\n")[0]


def test_a_clean_script_is_ready():
    assert check("My robot rejected my code. So I fixed it.")[0] == []


def test_each_page_has_its_own_length():
    script = "word " * 90 + "."
    assert check(script, "tech")[0] == []
    assert any("to fit 0:20" in f for f in check(script, "life")[0])


def test_every_page_has_the_same_settings():
    pages = [json.loads(f.read_text()) for f in PAGES.glob("*.json")]
    assert len(pages) >= 2 and all(p.keys() == pages[0].keys() for p in pages)

from spoken_words import heard_wrong, respell


def test_misheard_word_is_reported():
    assert heard_wrong("Nobody files a complaint.", "Nobody fires a complaint.") == ["files"]


def test_same_sound_written_differently_is_fine():
    assert heard_wrong("Forty-seven teammates can't wait.", "47 team mates can’t wait") == []


def test_extra_word_is_reported():
    assert heard_wrong("It said no.", "It said oh no.") == ["(extra) oh"]


def test_respell_only_changes_whole_words():
    assert respell("AI said AIM", {"AI": "A.I."}) == "A.I. said AIM"


def test_british_spelling_is_not_a_mistake():
    assert heard_wrong("The full licence.", "The full license.") == []


def test_numbers_written_as_digits_are_not_mistakes():
    assert heard_wrong("Fifty percent over? Seven hundred words.", "50% over? 700 words.") == []

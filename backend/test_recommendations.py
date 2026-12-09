from recommendations import words_in, word_overlap


def test_words_ignore_case_plurals_and_small_words():
    assert words_in("Calculus Textbooks for MATH 1510") == {"calculu", "textbook", "math", "1510"}
    assert "the" not in words_in("the desk")


def test_word_overlap():
    assert word_overlap({"desk", "lamp"}, {"desk", "lamp"}) == 1
    assert word_overlap({"desk", "lamp"}, {"desk", "chair"}) == 1 / 3
    assert word_overlap(set(), {"desk"}) == 0

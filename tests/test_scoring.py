import pytest

from app.questionnaire import QUESTIONS
from app.scoring import (
    MAX_SCORE,
    MIN_SCORE,
    InvalidAnswersError,
    risk_level,
    total_score,
)

ALL_A = {q.id: "a" for q in QUESTIONS}


def test_questionnaire_spans_exactly_the_score_range():
    scores = [[o.score for o in q.options] for q in QUESTIONS]
    assert sum(map(min, scores)) == MIN_SCORE == 7
    assert sum(map(max, scores)) == MAX_SCORE == 35


def test_question_and_option_ids_are_unique():
    assert len({q.id for q in QUESTIONS}) == len(QUESTIONS)
    for q in QUESTIONS:
        assert len({o.id for o in q.options}) == len(q.options)


@pytest.mark.parametrize("option, expected", [("a", 7), ("b", 14), ("c", 21), ("d", 28), ("e", 35)])
def test_total_score(option, expected):
    assert total_score({q.id: option for q in QUESTIONS}) == expected


@pytest.mark.parametrize(
    "score, level_id",
    [
        (7, "conservative"), (10, "conservative"),
        (11, "stable"), (15, "stable"),
        (16, "moderate"), (22, "moderate"),
        (23, "growth"), (30, "growth"),
        (31, "aggressive"), (35, "aggressive"),
    ],
)
def test_level_boundaries(score, level_id):
    assert risk_level(score).id == level_id


@pytest.mark.parametrize("score", [6, 36])
def test_score_out_of_range(score):
    with pytest.raises(ValueError):
        risk_level(score)


@pytest.mark.parametrize(
    "lang, message",
    [("en", r"Not answered yet: What is your age\?"), ("zh-TW", "尚未作答：您的年齡是？")],
)
def test_missing_answer(lang, message):
    answers = {k: v for k, v in ALL_A.items() if k != "age"}
    with pytest.raises(InvalidAnswersError, match=message):
        total_score(answers, lang)


@pytest.mark.parametrize(
    "lang, message",
    [("en", "'f' is not an option for \"What is your age"), ("zh-TW", "沒有 'f' 這個選項")],
)
def test_option_out_of_range(lang, message):
    with pytest.raises(InvalidAnswersError, match=message):
        total_score(ALL_A | {"age": "f"}, lang)


@pytest.mark.parametrize("lang, message", [("en", "Unknown questions"), ("zh-TW", "未知的題目")])
def test_unknown_question(lang, message):
    with pytest.raises(InvalidAnswersError, match=message):
        total_score(ALL_A | {"salary": "a"}, lang)

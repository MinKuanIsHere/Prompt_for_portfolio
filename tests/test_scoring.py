import re
from pathlib import Path

import pytest

from app.questionnaire import QUESTIONS
from app.scoring import (
    MAX_SCORE,
    MIN_SCORE,
    RISK_LEVELS,
    InvalidAnswersError,
    risk_level,
    total_score,
)

README = Path(__file__).resolve().parent.parent / "README.md"
ALL_A = {q.id: "a" for q in QUESTIONS}


def test_levels_match_readme_table():
    rows = re.findall(
        r"^\| *(\S+型)\s*\| *(\d+) *[-–] *(\d+) *\| *(.*?) *\|$",
        README.read_text(encoding="utf-8"),
        re.M,
    )
    assert rows == [
        (r.name, str(r.min_score), str(r.max_score), r.description) for r in RISK_LEVELS
    ]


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
    "score, name",
    [
        (7, "保守型"), (10, "保守型"),
        (11, "安穩型"), (15, "安穩型"),
        (16, "穩健型"), (22, "穩健型"),
        (23, "成長型"), (30, "成長型"),
        (31, "積極型"), (35, "積極型"),
    ],
)
def test_level_boundaries(score, name):
    assert risk_level(score).name == name


@pytest.mark.parametrize("score", [6, 36])
def test_score_out_of_range(score):
    with pytest.raises(ValueError):
        risk_level(score)


def test_missing_answer():
    answers = {k: v for k, v in ALL_A.items() if k != "age"}
    with pytest.raises(InvalidAnswersError, match="尚未作答：您的年齡是？"):
        total_score(answers)


def test_option_out_of_range():
    with pytest.raises(InvalidAnswersError, match="沒有 'f' 這個選項"):
        total_score(ALL_A | {"age": "f"})


def test_unknown_question():
    with pytest.raises(InvalidAnswersError, match="未知的題目"):
        total_score(ALL_A | {"salary": "a"})

import pytest

from app.advice import NOTES, build_advice, polish
from app.allocation import allocate
from app.questionnaire import QUESTIONS
from app.scoring import risk_level

LEVEL = risk_level(20)
ALLOCATION = allocate(LEVEL.id)


def test_polish_returns_text_unchanged():
    assert polish("原文\n\n第二段") == "原文\n\n第二段"


def test_polisher_output_is_used():
    assert build_advice(LEVEL, 20, ALLOCATION, {}, polisher=lambda text: "潤飾後") == "潤飾後"


def _fail(text):
    raise TimeoutError


@pytest.mark.parametrize("polisher", [_fail, lambda text: " ", lambda text: None])
def test_falls_back_to_rule_based_text(polisher):
    text = build_advice(LEVEL, 20, ALLOCATION, {}, polisher=polisher)
    assert text == build_advice(LEVEL, 20, ALLOCATION, {})
    assert "穩健型" in text


def test_notes_refer_to_existing_options():
    valid = {(q.id, o.id) for q in QUESTIONS for o in q.options}
    assert NOTES.keys() <= valid


def test_loss_note_says_the_level_is_already_limited():
    note = NOTES["loss_tolerance", "a"]
    assert "不要只看總分" not in note
    assert "系統已依這個底線" in note
    assert "「保守型」" in note


def test_notes_appear_only_for_matching_answers():
    note = NOTES["loss_tolerance", "a"]
    assert note in build_advice(LEVEL, 20, ALLOCATION, {"loss_tolerance": "a"})
    assert note not in build_advice(LEVEL, 20, ALLOCATION, {"loss_tolerance": "b"})

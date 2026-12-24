import pytest

from app.advice import NOTES, build_advice, polish
from app.allocation import STOCKS, allocate
from app.overrides import apply_caps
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


@pytest.mark.parametrize("question_id", ["loss_tolerance", "horizon"])
def test_notes_on_capped_answers_match_the_allocation_they_lead_to(question_id):
    note = NOTES[question_id, "a"]
    level = apply_caps(risk_level(31), {question_id: "a"}).level
    stocks = next(r for r in allocate(level.id) if r.asset == STOCKS)
    assert f"限制在「{level.name}」" in note
    assert "不配置股票" in note
    assert stocks.max_percent == 0
    assert "債券仍可能虧損" in note


def test_level_description_is_not_presented_as_the_users_own_view_after_a_cap():
    conservative = risk_level(7)
    allocation = allocate(conservative.id)
    capped = build_advice(conservative, 31, allocation, {"horizon": "a"})
    uncapped = build_advice(conservative, 7, allocation, {})
    assert "通用說明，不一定符合您的每項回答：代表您不願意接受任何投資風險" in capped
    assert "通用說明" not in uncapped


def test_notes_appear_only_for_matching_answers():
    note = NOTES["loss_tolerance", "a"]
    assert note in build_advice(LEVEL, 20, ALLOCATION, {"loss_tolerance": "a"})
    assert note not in build_advice(LEVEL, 20, ALLOCATION, {"loss_tolerance": "b"})

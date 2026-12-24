import pytest

from app.overrides import CAP_RULES, CapRule, apply_caps, cap_notice
from app.questionnaire import QUESTIONS
from app.scoring import RISK_LEVELS, risk_level

NO_TRIGGER = {q.id: "e" for q in QUESTIONS}
LOSS = {"loss_tolerance": "a"}
DROP = {"drop_reaction": "a"}


def test_rules_refer_to_existing_options_and_levels():
    options = {(q.id, o.id) for q in QUESTIONS for o in q.options}
    assert {(r.question_id, r.option_id) for r in CAP_RULES} <= options
    assert {r.max_level_id for r in CAP_RULES} <= {level.id for level in RISK_LEVELS}


# 只要有一題選 a，實際總分最高是 31；33 與 35 在此驗證封頂與分數高低無關。
@pytest.mark.parametrize("score", [16, 23, 31, 33, 35])
@pytest.mark.parametrize(
    "trigger, answer", [(LOSS, "完全不能接受虧損"), (DROP, "全部賣出")], ids=["loss", "drop"]
)
def test_level_above_stable_is_capped(score, trigger, answer):
    result = apply_caps(risk_level(score), NO_TRIGGER | trigger)
    assert result.level.id == "stable"
    assert [r.answer for r in result.reasons] == [answer]


def test_both_triggers_are_listed():
    result = apply_caps(risk_level(27), NO_TRIGGER | LOSS | DROP)
    assert result.level.id == "stable"
    assert [r.question_id for r in result.reasons] == ["loss_tolerance", "drop_reaction"]


@pytest.mark.parametrize("option", ["b", "c", "d", "e"])
@pytest.mark.parametrize("score", [7, 15, 16, 31, 35])
def test_level_is_unchanged_without_a_trigger(score, option):
    answers = NO_TRIGGER | {"loss_tolerance": option, "drop_reaction": option}
    result = apply_caps(risk_level(score), answers)
    assert result.level == risk_level(score)
    assert result.reasons == ()


def test_option_a_on_other_questions_does_not_trigger():
    answers = {q.id: "a" for q in QUESTIONS} | {"loss_tolerance": "e", "drop_reaction": "e"}
    assert apply_caps(risk_level(31), answers).reasons == ()


@pytest.mark.parametrize("score", [7, 9, 10, 11, 15])
def test_cap_never_raises_or_reports_a_level_already_within_it(score):
    result = apply_caps(risk_level(score), NO_TRIGGER | LOSS | DROP)
    assert result.level == risk_level(score)
    assert result.reasons == ()


def test_strictest_rule_wins():
    rules = (
        CapRule("loss_tolerance", "a", "conservative"),
        CapRule("drop_reaction", "a", "stable"),
    )
    for ordered in (rules, rules[::-1]):
        result = apply_caps(risk_level(31), LOSS | DROP, ordered)
        assert result.level.id == "conservative"
        assert len(result.reasons) == 2


def test_notice_states_score_both_levels_and_every_reason():
    level = risk_level(27)
    notice = cap_notice(27, level, apply_caps(level, NO_TRIGGER | LOSS | DROP))
    for text in ("27 分", "成長型", "安穩型", "完全不能接受虧損", "全部賣出"):
        assert text in notice


def test_no_notice_without_a_cap():
    level = risk_level(31)
    assert cap_notice(31, level, apply_caps(level, NO_TRIGGER)) is None

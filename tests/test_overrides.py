import pytest

from app.overrides import CAP_RULES, CapRule, apply_caps, cap_notice
from app.questionnaire import QUESTIONS
from app.scoring import RISK_LEVELS, risk_level

NO_TRIGGER = {q.id: "e" for q in QUESTIONS}
LOSS = {"loss_tolerance": "a"}
DROP = {"drop_reaction": "a"}
HORIZON = {"horizon": "a"}


def test_rules_refer_to_existing_options_and_levels():
    options = {(q.id, o.id) for q in QUESTIONS for o in q.options}
    assert {(r.question_id, r.option_id) for r in CAP_RULES} <= options
    assert {r.max_level_id for r in CAP_RULES} <= {level.id for level in RISK_LEVELS}


# 只要有一題選 a，實際總分最高是 31；33 與 35 在此驗證封頂與分數高低無關。
@pytest.mark.parametrize("score", [16, 23, 31, 33, 35])
@pytest.mark.parametrize(
    "trigger, answer, level_id",
    [
        (LOSS, "完全不能接受虧損", "conservative"),
        (DROP, "全部賣出", "stable"),
        (HORIZON, "未滿 1 年", "stable"),
    ],
    ids=["loss", "drop", "horizon"],
)
def test_level_above_the_cap_is_lowered_to_it(score, trigger, answer, level_id):
    result = apply_caps(risk_level(score), NO_TRIGGER | trigger)
    assert result.level.id == level_id
    assert [r.answer for r in result.reasons] == [answer]


# 11 與 15 分本來就是安穩型：只有 loss_tolerance 會再降級，但其他觸發的條件仍要列出。
@pytest.mark.parametrize("score", [11, 15, 16, 23, 27])
@pytest.mark.parametrize(
    "triggers",
    [LOSS | DROP, LOSS | HORIZON, LOSS | DROP | HORIZON],
    ids=["loss-drop", "loss-horizon", "all"],
)
def test_lowest_cap_wins_and_every_trigger_is_listed(score, triggers):
    result = apply_caps(risk_level(score), NO_TRIGGER | triggers)
    assert result.level.id == "conservative"
    assert {r.question_id for r in result.reasons} == triggers.keys()


def test_drop_and_horizon_together_cap_at_stable():
    result = apply_caps(risk_level(27), NO_TRIGGER | DROP | HORIZON)
    assert result.level.id == "stable"
    assert {r.question_id for r in result.reasons} == {"drop_reaction", "horizon"}


@pytest.mark.parametrize("option", ["b", "c", "d", "e"])
@pytest.mark.parametrize("score", [7, 15, 16, 31, 35])
def test_level_is_unchanged_without_a_trigger(score, option):
    answers = NO_TRIGGER | dict.fromkeys(["loss_tolerance", "drop_reaction", "horizon"], option)
    result = apply_caps(risk_level(score), answers)
    assert result.level == risk_level(score)
    assert result.reasons == ()


def test_option_a_on_other_questions_does_not_trigger():
    answers = {q.id: "a" for q in QUESTIONS} | dict.fromkeys(
        ["loss_tolerance", "drop_reaction", "horizon"], "e"
    )
    assert apply_caps(risk_level(31), answers).reasons == ()


@pytest.mark.parametrize(
    "score, triggers",
    [
        (7, LOSS | DROP | HORIZON),
        (9, LOSS | DROP | HORIZON),
        (10, LOSS | DROP | HORIZON),
        (9, DROP | HORIZON),
        (11, DROP | HORIZON),
        (15, DROP | HORIZON),
    ],
)
def test_cap_never_raises_or_reports_a_level_already_within_it(score, triggers):
    result = apply_caps(risk_level(score), NO_TRIGGER | triggers)
    assert result.level == risk_level(score)
    assert result.reasons == ()


def test_strictest_rule_wins_regardless_of_order():
    rules = (
        CapRule("loss_tolerance", "a", "conservative"),
        CapRule("drop_reaction", "a", "stable"),
    )
    for ordered in (rules, rules[::-1]):
        result = apply_caps(risk_level(31), LOSS | DROP, ordered)
        assert result.level.id == "conservative"
        assert len(result.reasons) == 2


def test_notice_states_score_both_levels_and_every_reason():
    level = risk_level(23)
    notice = cap_notice(23, level, apply_caps(level, NO_TRIGGER | LOSS | DROP | HORIZON))
    for text in (
        "23 分", "成長型", "調整為「保守型」", "完全不能接受虧損", "全部賣出", "未滿 1 年",
    ):
        assert text in notice


def test_no_notice_without_a_cap():
    level = risk_level(31)
    assert cap_notice(31, level, apply_caps(level, NO_TRIGGER)) is None

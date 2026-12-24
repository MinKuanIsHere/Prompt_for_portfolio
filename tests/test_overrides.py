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
    "trigger, level_id",
    [(LOSS, "conservative"), (DROP, "stable"), (HORIZON, "conservative")],
    ids=["loss", "drop", "horizon"],
)
def test_level_above_the_cap_is_lowered_to_it(score, trigger, level_id):
    result = apply_caps(risk_level(score), NO_TRIGGER | trigger)
    assert result.level.id == level_id
    assert {r.question_id: r.option_id for r in result.reasons} == trigger


# 11 與 15 分本來就是安穩型：drop_reaction 單獨不會再降級，但仍要列出。
@pytest.mark.parametrize("score", [11, 15, 16, 23, 27])
@pytest.mark.parametrize(
    "triggers",
    [LOSS | DROP, LOSS | HORIZON, DROP | HORIZON, LOSS | DROP | HORIZON],
    ids=["loss-drop", "loss-horizon", "drop-horizon", "all"],
)
def test_lowest_cap_wins_and_every_trigger_is_listed(score, triggers):
    result = apply_caps(risk_level(score), NO_TRIGGER | triggers)
    assert result.level.id == "conservative"
    assert {r.question_id for r in result.reasons} == triggers.keys()


def test_each_reason_carries_its_own_cap_and_whether_it_decided_the_level():
    result = apply_caps(risk_level(23), NO_TRIGGER | LOSS | DROP | HORIZON)
    assert {r.question_id: (r.max_level.id, r.decisive) for r in result.reasons} == {
        "loss_tolerance": ("conservative", True),
        "drop_reaction": ("stable", False),
        "horizon": ("conservative", True),
    }


def test_a_single_reason_is_decisive():
    (reason,) = apply_caps(risk_level(31), NO_TRIGGER | DROP).reasons
    assert (reason.max_level.id, reason.decisive) == ("stable", True)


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
        (7, HORIZON),
        (9, HORIZON),
        (9, DROP | HORIZON),
        (11, DROP),
        (15, DROP),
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
    notice = _notice(23, LOSS | DROP | HORIZON)
    for text in (
        "23 分", "成長型", "調整為「保守型」", "完全不能接受虧損", "全部賣出", "未滿 1 年",
    ):
        assert text in notice


def _notice(score, triggers, lang="zh-TW"):
    level = risk_level(score)
    return cap_notice(score, level, apply_caps(level, NO_TRIGGER | triggers), lang)


def test_english_notice_shows_each_cap_and_which_answer_decided():
    assert _notice(27, DROP | HORIZON, "en") == (
        "Your total score is 27 (Growth), but 2 of your answers each set a cap on your risk level:\n"
        '• "If your investment fell 20% in a short period, what would you most likely do?" '
        'You answered "Sell everything": capped at "Moderately Conservative"\n'
        '• "How long until you expect to use this money?" '
        'You answered "Less than 1 year": capped at "Conservative" (applied)\n'
        "When the caps differ, the lowest one applies. "
        'The lowest cap comes from "Less than 1 year", '
        'so we have adjusted your risk profile to "Conservative".'
    )


def test_english_notice_names_every_deciding_answer():
    notice = _notice(23, LOSS | DROP | HORIZON, "en")
    assert 'comes from "I cannot accept any loss" and "Less than 1 year", so' in notice
    assert notice.count("(applied)") == 2


def test_english_notice_does_not_compare_caps_that_are_equal():
    notice = _notice(27, LOSS | HORIZON, "en")
    assert notice.endswith(
        'These answers are all capped at "Conservative", '
        'so we have adjusted your risk profile to "Conservative".'
    )
    assert "(applied)" not in notice


def test_notice_for_one_reason():
    assert _notice(31, HORIZON) == (
        "您的總分是 31 分（積極型），但您在「這筆資金預計多久之後才會動用？」回答「未滿 1 年」，"
        "這項回答的等級上限是「保守型」，因此我們將您的風險屬性調整為「保守型」。"
    )


def test_notice_shows_each_cap_and_which_answer_decided():
    assert _notice(27, DROP | HORIZON) == (
        "您的總分是 27 分（成長型），但您有 2 項回答各自設有等級上限：\n"
        "・「如果投資在短期內下跌 20%，您最可能怎麼做？」回答「全部賣出」：最高「安穩型」\n"
        "・「這筆資金預計多久之後才會動用？」回答「未滿 1 年」：最高「保守型」（採用）\n"
        "上限不同時採用最低的一個。最低的上限來自「未滿 1 年」，"
        "因此我們將您的風險屬性調整為「保守型」。"
    )


def test_notice_names_every_deciding_answer():
    notice = _notice(23, LOSS | DROP | HORIZON)
    assert "最低的上限來自「完全不能接受虧損」與「未滿 1 年」，" in notice
    assert notice.count("（採用）") == 2


def test_notice_does_not_compare_caps_that_are_equal():
    notice = _notice(27, LOSS | HORIZON)
    assert notice.endswith("這些回答的上限都是「保守型」，因此我們將您的風險屬性調整為「保守型」。")
    assert notice.count("最高「保守型」") == 2
    assert "採用" not in notice


def test_no_notice_without_a_cap():
    level = risk_level(31)
    assert cap_notice(31, level, apply_caps(level, NO_TRIGGER)) is None

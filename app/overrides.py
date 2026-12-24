"""純函式：依否決條件替風險等級設上限。無 I/O，不更動總分。"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.scoring import RISK_LEVELS, RiskLevel
from app.texts import DEFAULT_LANG, TEXTS


@dataclass(frozen=True)
class CapRule:
    """選了 question_id 的 option_id，風險等級最高只能到 max_level_id。"""

    question_id: str
    option_id: str
    max_level_id: str


# 增減否決條件只需修改這裡。各條上限的理由，以及為什麼不含 loss_tolerance=b，見 README「否決條件」。
CAP_RULES: tuple[CapRule, ...] = (
    CapRule("loss_tolerance", "a", "conservative"),
    CapRule("drop_reaction", "a", "stable"),
    CapRule("horizon", "a", "conservative"),
)


@dataclass(frozen=True)
class CapReason:
    question_id: str
    option_id: str
    max_level: RiskLevel  # 這條規則單獨的上限
    decisive: bool  # 這條的上限就是最終採用的等級；可能不只一條


@dataclass(frozen=True)
class CapResult:
    level: RiskLevel
    reasons: tuple[CapReason, ...]  # 降級時列出所有觸發的條件；未降級時為空


_LEVELS = {level.id: level for level in RISK_LEVELS}


def apply_caps(
    level: RiskLevel, answers: Mapping[str, str], rules: Sequence[CapRule] = CAP_RULES
) -> CapResult:
    triggered = [rule for rule in rules if answers.get(rule.question_id) == rule.option_id]
    caps = [_LEVELS[rule.max_level_id] for rule in triggered]
    capped = min([level, *caps], key=lambda candidate: candidate.min_score)
    if capped == level:
        return CapResult(level, ())
    return CapResult(
        capped,
        tuple(
            CapReason(rule.question_id, rule.option_id, cap, cap == capped)
            for rule, cap in zip(triggered, caps, strict=True)
        ),
    )


def cap_notice(
    score: int, score_level: RiskLevel, result: CapResult, lang: str = DEFAULT_LANG
) -> str | None:
    """給使用者看的降級說明，多條觸發時以換行分項；未降級時為 None。"""
    if not result.reasons:
        return None
    texts = TEXTS[lang]
    notice = texts["cap_notice"]
    names = {level_id: level["name"] for level_id, level in texts["risk_levels"].items()}
    total = {"score": score, "score_level": names[score_level.id]}
    level = names[result.level.id]

    def describe(reason: CapReason) -> dict[str, str]:
        question = texts["questions"][reason.question_id]
        return {
            "question": question["text"],
            "answer": question["options"][reason.option_id],
            "max_level": names[reason.max_level.id],
        }

    if len(result.reasons) == 1:
        return notice["single"].format(**total, **describe(result.reasons[0]), level=level)

    deciding = [r for r in result.reasons if r.decisive]
    caps_differ = len(deciding) < len(result.reasons)
    items = [
        notice["item_applied" if caps_differ and r.decisive else "item"].format(**describe(r))
        for r in result.reasons
    ]
    if caps_differ:
        answers = notice["answer_separator"].join(
            notice["quoted_answer"].format(answer=describe(r)["answer"]) for r in deciding
        )
        explanation = notice["caps_differ"].format(answers=answers, level=level)
    else:
        explanation = notice["caps_equal"].format(level=level)
    return "\n".join([notice["multiple"].format(**total, count=len(items)), *items, explanation])

"""純函式：依否決條件替風險等級設上限。無 I/O，不更動總分。"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.questionnaire import QUESTIONS
from app.scoring import RISK_LEVELS, RiskLevel


@dataclass(frozen=True)
class CapRule:
    """選了 question_id 的 option_id，風險等級最高只能到 max_level_id。"""

    question_id: str
    option_id: str
    max_level_id: str


# 增減否決條件只需修改這裡。
CAP_RULES: tuple[CapRule, ...] = (
    CapRule("loss_tolerance", "a", "stable"),
    CapRule("drop_reaction", "a", "stable"),
)


@dataclass(frozen=True)
class CapReason:
    question_id: str
    question: str
    option_id: str
    answer: str


@dataclass(frozen=True)
class CapResult:
    level: RiskLevel
    reasons: tuple[CapReason, ...]  # 只列出真的使等級降低的條件；未降級時為空


_LEVELS = {level.id: level for level in RISK_LEVELS}
_QUESTIONS = {question.id: question for question in QUESTIONS}


def apply_caps(
    level: RiskLevel, answers: Mapping[str, str], rules: Sequence[CapRule] = CAP_RULES
) -> CapResult:
    lowering = [
        rule
        for rule in rules
        if answers.get(rule.question_id) == rule.option_id
        and _LEVELS[rule.max_level_id].min_score < level.min_score
    ]
    caps = [_LEVELS[rule.max_level_id] for rule in lowering]
    return CapResult(
        level=min([level, *caps], key=lambda candidate: candidate.min_score),
        reasons=tuple(_reason(rule) for rule in lowering),
    )


def cap_notice(score: int, score_level: RiskLevel, result: CapResult) -> str | None:
    """給使用者看的降級說明；未降級時為 None。"""
    if not result.reasons:
        return None
    reasons = "，且".join(f"在「{r.question}」回答「{r.answer}」" for r in result.reasons)
    return (
        f"您的總分是 {score} 分（{score_level.name}），但因為您{reasons}，"
        f"我們將您的風險屬性調整為「{result.level.name}」。"
    )


def _reason(rule: CapRule) -> CapReason:
    question = _QUESTIONS[rule.question_id]
    answer = next(o.label for o in question.options if o.id == rule.option_id)
    return CapReason(question.id, question.text, rule.option_id, answer)

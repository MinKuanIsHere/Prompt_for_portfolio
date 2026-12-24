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


# 增減否決條件只需修改這裡。各條上限的理由，以及為什麼不含 loss_tolerance=b，見 README「否決條件」。
CAP_RULES: tuple[CapRule, ...] = (
    CapRule("loss_tolerance", "a", "conservative"),
    CapRule("drop_reaction", "a", "stable"),
    CapRule("horizon", "a", "conservative"),
)


@dataclass(frozen=True)
class CapReason:
    question_id: str
    question: str
    option_id: str
    answer: str
    max_level: RiskLevel  # 這條規則單獨的上限
    decisive: bool  # 這條的上限就是最終採用的等級；可能不只一條


@dataclass(frozen=True)
class CapResult:
    level: RiskLevel
    reasons: tuple[CapReason, ...]  # 降級時列出所有觸發的條件；未降級時為空


_LEVELS = {level.id: level for level in RISK_LEVELS}
_QUESTIONS = {question.id: question for question in QUESTIONS}


def apply_caps(
    level: RiskLevel, answers: Mapping[str, str], rules: Sequence[CapRule] = CAP_RULES
) -> CapResult:
    triggered = [rule for rule in rules if answers.get(rule.question_id) == rule.option_id]
    caps = [_LEVELS[rule.max_level_id] for rule in triggered]
    capped = min([level, *caps], key=lambda candidate: candidate.min_score)
    if capped == level:
        return CapResult(level, ())
    return CapResult(capped, tuple(_reason(rule, capped) for rule in triggered))


def cap_notice(score: int, score_level: RiskLevel, result: CapResult) -> str | None:
    """給使用者看的降級說明，多條觸發時以換行分項；未降級時為 None。"""
    if not result.reasons:
        return None
    intro = f"您的總分是 {score} 分（{score_level.name}），但您"
    outcome = f"因此我們將您的風險屬性調整為「{result.level.name}」。"

    if len(result.reasons) == 1:
        r = result.reasons[0]
        return (
            f"{intro}在「{r.question}」回答「{r.answer}」，"
            f"這項回答的等級上限是「{r.max_level.name}」，{outcome}"
        )

    deciding = [r for r in result.reasons if r.decisive]
    caps_differ = len(deciding) < len(result.reasons)
    items = [
        f"・「{r.question}」回答「{r.answer}」：最高「{r.max_level.name}」"
        + ("（採用）" if caps_differ and r.decisive else "")
        for r in result.reasons
    ]
    if caps_differ:
        source = "與".join(f"「{r.answer}」" for r in deciding)
        explanation = f"上限不同時採用最低的一個。最低的上限來自{source}，"
    else:
        explanation = f"這些回答的上限都是「{result.level.name}」，"
    return "\n".join(
        [f"{intro}有 {len(items)} 項回答各自設有等級上限：", *items, explanation + outcome]
    )


def _reason(rule: CapRule, final_level: RiskLevel) -> CapReason:
    question = _QUESTIONS[rule.question_id]
    answer = next(o.label for o in question.options if o.id == rule.option_id)
    max_level = _LEVELS[rule.max_level_id]
    return CapReason(
        question.id, question.text, rule.option_id, answer, max_level, max_level == final_level
    )

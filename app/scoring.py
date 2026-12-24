"""純函式：答案 -> 總分 -> 風險等級。無 I/O。"""

from collections.abc import Mapping
from dataclasses import dataclass

from app.questionnaire import QUESTIONS


@dataclass(frozen=True)
class RiskLevel:
    id: str
    name: str
    min_score: int
    max_score: int
    description: str


# 名稱、區間與描述逐字取自 README 的風險屬性表（tests/test_scoring.py 會比對兩者一致）。
RISK_LEVELS: tuple[RiskLevel, ...] = (
    RiskLevel(
        "conservative", "保守型", 7, 10,
        "代表您不願意接受任何投資風險, 您適合的金融產品偏向報酬來自利息收入的產品，縱使利率水準未必跟得上通貨膨脹的幅度。",
    ),
    RiskLevel(
        "stable", "安穩型", 11, 15,
        "代表您可以接受低投資風險,希望預期報酬率可以優於中期存款利率,以期投資本金不因通貨膨脹而貶值。",
    ),
    RiskLevel(
        "moderate", "穩健型", 16, 22,
        "代表您可以接受中等的投資風險,希望預期報酬率可以優於長期存款利率;以期投資本金不因通貨膨脹而貶值,您可以接受高一點程度的波動。",
    ),
    RiskLevel(
        "growth", "成長型", 23, 30,
        "代表您可以接受高度的投資風險,短、中及長期的波動性均高,希望預期報酬率可以大幅超過通貨膨脹率且適合具波動性的投資品;了解風險及報酬是相對應的，您適合投資的產品是具高報酬且高風險的。",
    ),
    RiskLevel(
        "aggressive", "積極型", 31, 35,
        "代表您可以接受非常高度的投資風險,短、中及長期的波動性均高,也希望預期報酬極度豐厚,您適合波動性極大的投資產品;預期波動性極高，你可以接受極大的資本損失。",
    ),
)

MIN_SCORE = RISK_LEVELS[0].min_score
MAX_SCORE = RISK_LEVELS[-1].max_score


class InvalidAnswersError(ValueError):
    """答案缺題、有未知題目，或選項不存在。訊息可直接顯示給使用者。"""


def total_score(answers: Mapping[str, str]) -> int:
    """answers 為 {題目 id: 選項 id}，每一題都必須作答。"""
    missing = [q.text for q in QUESTIONS if q.id not in answers]
    if missing:
        raise InvalidAnswersError("尚未作答：" + "、".join(missing))

    # 用 !r 顯示外部輸入，讓控制字元等內容以跳脫形式出現。
    unknown = sorted(set(answers) - {q.id for q in QUESTIONS})
    if unknown:
        raise InvalidAnswersError(f"未知的題目：{unknown!r}")

    total = 0
    for question in QUESTIONS:
        scores = {option.id: option.score for option in question.options}
        answer = answers[question.id]
        if answer not in scores:
            raise InvalidAnswersError(f"「{question.text}」沒有 {answer!r} 這個選項")
        total += scores[answer]
    return total


def risk_level(score: int) -> RiskLevel:
    for level in RISK_LEVELS:
        if level.min_score <= score <= level.max_score:
            return level
    raise ValueError(f"分數 {score} 不在 {MIN_SCORE}–{MAX_SCORE} 之間")

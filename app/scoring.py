"""純函式：答案 -> 總分 -> 風險等級。無 I/O。"""

from collections.abc import Mapping
from dataclasses import dataclass

from app.questionnaire import QUESTIONS
from app.texts import DEFAULT_LANG, TEXTS


@dataclass(frozen=True)
class RiskLevel:
    id: str
    min_score: int
    max_score: int


# 區間取自 README 的風險屬性表；名稱與描述在 app/texts/（tests/test_texts.py 會比對三者一致）。
RISK_LEVELS: tuple[RiskLevel, ...] = (
    RiskLevel("conservative", 7, 10),
    RiskLevel("stable", 11, 15),
    RiskLevel("moderate", 16, 22),
    RiskLevel("growth", 23, 30),
    RiskLevel("aggressive", 31, 35),
)

MIN_SCORE = RISK_LEVELS[0].min_score
MAX_SCORE = RISK_LEVELS[-1].max_score


class InvalidAnswersError(ValueError):
    """答案缺題、有未知題目，或選項不存在。訊息可直接顯示給使用者。"""


def total_score(answers: Mapping[str, str], lang: str = DEFAULT_LANG) -> int:
    """answers 為 {題目 id: 選項 id}，每一題都必須作答。lang 只決定錯誤訊息的語言。"""
    questions = TEXTS[lang]["questions"]
    errors = TEXTS[lang]["errors"]

    missing = [questions[q.id]["text"] for q in QUESTIONS if q.id not in answers]
    if missing:
        listed = errors["question_separator"].join(missing)
        raise InvalidAnswersError(errors["missing"].format(questions=listed))

    # 用 repr 顯示外部輸入，讓控制字元等內容以跳脫形式出現。
    unknown = sorted(set(answers) - {q.id for q in QUESTIONS})
    if unknown:
        raise InvalidAnswersError(errors["unknown_questions"].format(ids=repr(unknown)))

    total = 0
    for question in QUESTIONS:
        scores = {option.id: option.score for option in question.options}
        answer = answers[question.id]
        if answer not in scores:
            raise InvalidAnswersError(
                errors["unknown_option"].format(
                    question=questions[question.id]["text"], answer=repr(answer)
                )
            )
        total += scores[answer]
    return total


def risk_level(score: int) -> RiskLevel:
    for level in RISK_LEVELS:
        if level.min_score <= score <= level.max_score:
            return level
    raise ValueError(f"分數 {score} 不在 {MIN_SCORE}–{MAX_SCORE} 之間")

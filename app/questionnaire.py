"""題庫（純資料）。題目與選項的文字在 app/texts/，這裡只有 id 與配分。

題目、選項切點與配分是示意值（illustrative），非實務投資建議，沒有研究或回測依據。
README 原表只提供風險等級、分數區間（7–35）與描述；7–35 分恰好等於
「7 題、每題 1–5 分」，因此以此結構擬定題庫。
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Option:
    id: str
    score: int


@dataclass(frozen=True)
class Question:
    id: str
    options: tuple[Option, ...]


# 五個選項依風險承受度由低到高排列，依序配 1–5 分。
_OPTIONS = tuple(Option(option_id, score) for score, option_id in enumerate("abcde", 1))

QUESTIONS: tuple[Question, ...] = tuple(
    Question(question_id, _OPTIONS)
    for question_id in (
        "age",
        "experience",
        "horizon",
        "asset_share",
        "goal",
        "loss_tolerance",
        "drop_reaction",
    )
)

# 問卷最後可選填的金額（元）；None 表示不換算。
AMOUNT_OPTIONS: tuple[int | None, ...] = (
    None, 100_000, 500_000, 1_000_000, 5_000_000, 10_000_000,
)

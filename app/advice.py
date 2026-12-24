"""組出白話建議文字（規則引擎），並預留 LLM 潤飾接口。"""

import logging
from collections.abc import Callable, Mapping, Sequence

from app.allocation import AssetRange
from app.scoring import RiskLevel, risk_level

logger = logging.getLogger(__name__)

DISCLAIMER = (
    "本工具為教學與作品集用途的示意工具，不構成投資建議，也不保證任何報酬。"
    "投資有風險，做決定前請自行評估或諮詢合格的專業人員。"
)

# 特定回答要額外提醒的事項：(題目 id, 選項 id) -> 提醒。
NOTES: dict[tuple[str, str], str] = {
    ("experience", "a"): "您還沒有投資經驗，建議先了解各類資產的特性，再從小額開始。",
    ("horizon", "a"): "這筆資金一年內就要動用，系統已依這個期限將風險等級限制在「保守型」，不配置股票；但債券仍可能虧損，確定要用到的金額應優先放在現金與定存。",
    ("asset_share", "a"): "這筆資金占您可動用資產的八成以上，請先保留足夠的緊急預備金。",
    ("loss_tolerance", "a"): "您表示完全不能接受虧損，系統已依這個底線將風險等級限制在「保守型」，不配置股票；但債券仍可能虧損，配置前請先確認能否接受。",
}


def polish(text: str) -> str:
    """LLM 潤飾接口。Milestone 1 直接原樣回傳，不呼叫任何外部服務。

    Milestone 2 會在這裡接 LLM。約定：
    - 只能改寫語氣，不可更動數字、風險等級或配置區間。
    - 失敗時直接拋出例外即可；build_advice 會退回規則引擎的原文。
    """
    return text


def build_advice(
    level: RiskLevel,
    score: int,
    allocation: Sequence[AssetRange],
    answers: Mapping[str, str],
    polisher: Callable[[str], str] = polish,
) -> str:
    text = _rule_based_text(level, score, allocation, answers)
    try:
        return polisher(text).strip() or text
    except Exception:
        logger.exception("潤飾失敗，改用規則引擎的原文")
        return text


def _rule_based_text(
    level: RiskLevel,
    score: int,
    allocation: Sequence[AssetRange],
    answers: Mapping[str, str],
) -> str:
    score_level = risk_level(score)
    if level == score_level:
        result = f"屬於「{level.name}」。"
    else:
        # 等級說明寫的是「您願意／可以接受…」，降級的人未必如此，所以標明是通用說明。
        result = (
            f"原屬「{score_level.name}」，依您的回答調整為「{level.name}」。"
            f"以下是「{level.name}」的通用說明，不一定符合您的每項回答："
        )
    paragraphs = [
        f"您的總分是 {score} 分，{result}{level.description}",
        "可以參考的配置方向：" + "；".join(_describe(r) for r in allocation) + "。",
    ]
    paragraphs += [note for key, note in NOTES.items() if answers.get(key[0]) == key[1]]
    return "\n\n".join(paragraphs)


def _describe(r: AssetRange) -> str:
    if r.max_percent == 0:
        return f"{r.asset}不配置"
    text = f"{r.asset} {r.min_percent}%–{r.max_percent}%"
    if r.min_amount is not None:
        text += f"（約 {r.min_amount:,}–{r.max_amount:,} 元）"
    return text

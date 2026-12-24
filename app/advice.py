"""組出白話建議文字（規則引擎），並預留 LLM 潤飾接口。"""

import logging
from collections.abc import Callable, Mapping, Sequence

from app.allocation import AssetRange
from app.scoring import RiskLevel, risk_level
from app.texts import DEFAULT_LANG, TEXTS

logger = logging.getLogger(__name__)


def polish(text: str) -> str:
    """LLM 潤飾接口。Milestone 1 直接原樣回傳，不呼叫任何外部服務。

    Milestone 2 會在這裡接 LLM。約定：
    - 只能改寫語氣，並維持原文的語言；不可更動數字、風險等級或配置區間。
    - 失敗時直接拋出例外即可；build_advice 會退回規則引擎的原文。
    """
    return text


def build_advice(
    level: RiskLevel,
    score: int,
    allocation: Sequence[AssetRange],
    answers: Mapping[str, str],
    lang: str = DEFAULT_LANG,
    polisher: Callable[[str], str] = polish,
) -> str:
    text = _rule_based_text(level, score, allocation, answers, lang)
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
    lang: str,
) -> str:
    texts = TEXTS[lang]
    templates = texts["advice"]
    score_level = risk_level(score)
    summary = templates["summary" if level == score_level else "summary_capped"].format(
        score=score,
        score_level=texts["risk_levels"][score_level.id]["name"],
        level=texts["risk_levels"][level.id]["name"],
        description=texts["risk_levels"][level.id]["description"],
    )
    items = templates["item_separator"].join(_describe(r, texts) for r in allocation)
    chosen = {f"{question_id}={option_id}" for question_id, option_id in answers.items()}
    notes = [note for key, note in texts["notes"].items() if key in chosen]
    return "\n\n".join([summary, templates["allocation"].format(items=items), *notes])


def _describe(r: AssetRange, texts: Mapping) -> str:
    templates = texts["advice"]
    values = {"asset": texts["assets"][r.asset], "min": r.min_percent, "max": r.max_percent}
    if r.max_percent == 0:
        return templates["item_none"].format(**values)
    if r.min_amount is None:
        return templates["item"].format(**values)
    return templates["item_amount"].format(
        **values, min_amount=f"{r.min_amount:,}", max_amount=f"{r.max_amount:,}"
    )

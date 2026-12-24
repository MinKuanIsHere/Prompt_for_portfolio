"""題庫（純資料）。

!! 此處為待 Product Owner 確認的假設 !!
README 的風險屬性表只給了總分區間（7–35）與各等級描述，沒有題目、選項或配分。
7–35 分恰好等於「7 題、每題 1–5 分」，因此以此結構補上題庫。
題目文字、選項切點與配分都是假設；要調整時只需修改本檔。
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Option:
    id: str
    label: str
    score: int


@dataclass(frozen=True)
class Question:
    id: str
    text: str
    options: tuple[Option, ...]


def _question(id: str, text: str, *labels: str) -> Question:
    """五個選項依風險承受度由低到高排列，依序配 1–5 分。"""
    return Question(
        id,
        text,
        tuple(
            Option(option_id, label, score)
            for score, (option_id, label) in enumerate(zip("abcde", labels, strict=True), 1)
        ),
    )


QUESTIONS: tuple[Question, ...] = (
    _question(
        "age",
        "您的年齡是？",
        "65 歲以上",
        "55–64 歲",
        "45–54 歲",
        "35–44 歲",
        "未滿 35 歲",
    ),
    _question(
        "experience",
        "您有多少年的投資經驗（股票、基金、債券等）？",
        "沒有經驗",
        "未滿 1 年",
        "1 年以上，未滿 3 年",
        "3 年以上，未滿 10 年",
        "10 年以上",
    ),
    _question(
        "horizon",
        "這筆資金預計多久之後才會動用？",
        "未滿 1 年",
        "1 年以上，未滿 3 年",
        "3 年以上，未滿 5 年",
        "5 年以上，未滿 10 年",
        "10 年以上",
    ),
    _question(
        "asset_share",
        "這筆資金約占您可動用資產（存款與投資）的多少？",
        "超過 80%",
        "超過 60%，至 80%",
        "超過 40%，至 60%",
        "超過 20%，至 40%",
        "20% 以下",
    ),
    _question(
        "goal",
        "您對這筆投資的主要期望是？",
        "保住本金，有利息收入就好",
        "報酬略優於中期存款利率",
        "報酬優於長期存款利率，並能抵抗通膨",
        "報酬大幅超過通膨率",
        "追求極高報酬",
    ),
    _question(
        "loss_tolerance",
        "一年內，您最多能接受這筆資金虧損多少？",
        "完全不能接受虧損",
        "最多 5%",
        "最多 15%",
        "最多 30%",
        "超過 30% 也能接受",
    ),
    _question(
        "drop_reaction",
        "如果投資在短期內下跌 20%，您最可能怎麼做？",
        "全部賣出",
        "賣出大部分",
        "賣出一小部分",
        "不動作，繼續持有",
        "加碼買進",
    ),
)

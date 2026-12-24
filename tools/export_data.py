"""把 app/ 裡的題庫與規則匯出成 static/data.json，供靜態版的 engine.js 使用。

在 repo 根目錄執行：python -m tools.export_data
static/data.json 一律由此產生，不要手改；tests/test_static_site.py 會檢查它與 Python 一致。
"""

import json
from dataclasses import asdict
from pathlib import Path

from annotated_types import Le

from app.advice import DISCLAIMER, NOTES
from app.allocation import ALLOCATIONS
from app.models import AssessRequest
from app.overrides import CAP_RULES
from app.questionnaire import QUESTIONS
from app.scoring import RISK_LEVELS

DATA_PATH = Path(__file__).resolve().parent.parent / "static" / "data.json"


def build_data() -> dict:
    (max_amount,) = (
        m.le for m in AssessRequest.model_fields["amount"].metadata if isinstance(m, Le)
    )
    return {
        "questions": [asdict(q) for q in QUESTIONS],
        "risk_levels": [asdict(level) for level in RISK_LEVELS],
        "allocations": [
            {
                "level_id": level_id,
                "ranges": [
                    {
                        "asset": r.asset,
                        "min_percent": r.min_percent,
                        "max_percent": r.max_percent,
                    }
                    for r in ranges
                ],
            }
            for level_id, ranges in ALLOCATIONS.items()
        ],
        "cap_rules": [asdict(rule) for rule in CAP_RULES],
        "notes": [
            {"question_id": question_id, "option_id": option_id, "text": text}
            for (question_id, option_id), text in NOTES.items()
        ],
        "disclaimer": DISCLAIMER,
        "max_amount": max_amount,
    }


def render() -> str:
    return json.dumps(build_data(), ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    DATA_PATH.write_text(render(), encoding="utf-8")
    print(f"已寫入 {DATA_PATH}")

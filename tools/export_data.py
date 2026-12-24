"""把 app/ 裡的題庫、規則與文案匯出，供靜態版使用。

在 repo 根目錄執行：python -m tools.export_data
會產生 static/data.json，並更新 index.html 裡 id="boot" 的區塊：那是 data.json 載入前
（或載入失敗時）就要顯示的文字。兩者都不要手改；tests/test_static_site.py 會檢查它們與 Python 一致。
"""

import json
import re
from dataclasses import asdict
from pathlib import Path

from annotated_types import Le

from app.allocation import ALLOCATIONS
from app.models import AssessRequest
from app.overrides import CAP_RULES
from app.questionnaire import AMOUNT_OPTIONS, QUESTIONS
from app.scoring import RISK_LEVELS
from app.texts import DEFAULT_LANG, LANGUAGES, TEXTS

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "static" / "data.json"
INDEX_PATH = ROOT / "index.html"
BOOT_BLOCK = re.compile(r'(<script id="boot" type="application/json">\n).*?(\n  </script>)', re.S)


def build_data() -> dict:
    (max_amount,) = (
        m.le for m in AssessRequest.model_fields["amount"].metadata if isinstance(m, Le)
    )
    return {
        "questions": [asdict(q) for q in QUESTIONS],
        "amount_options": [
            {"id": "none" if amount is None else str(amount), "amount": amount}
            for amount in AMOUNT_OPTIONS
        ],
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
        "max_amount": max_amount,
        "texts": TEXTS,
    }


def render() -> str:
    return json.dumps(build_data(), ensure_ascii=False, indent=2) + "\n"


def render_index(html: str) -> str:
    """把 html 裡的 boot 區塊換成目前的文案，其餘內容不動。"""
    boot = {
        "default": DEFAULT_LANG,
        "languages": LANGUAGES,
        "texts": {lang: texts["boot"] for lang, texts in TEXTS.items()},
    }
    # 跳脫 "<"，文案裡就算出現 </script> 也不會提早結束區塊。
    block = json.dumps(boot, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    html, count = BOOT_BLOCK.subn(lambda match: match[1] + block + match[2], html)
    if count != 1:
        raise ValueError(f"index.html 應該恰有一個 boot 區塊，實際有 {count} 個")
    return html


if __name__ == "__main__":
    DATA_PATH.write_text(render(), encoding="utf-8")
    INDEX_PATH.write_text(render_index(INDEX_PATH.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"已寫入 {DATA_PATH} 與 {INDEX_PATH}")

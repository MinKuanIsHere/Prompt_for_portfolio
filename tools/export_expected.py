"""用 Python 以每種語言跑完所有作答組合，產生 tests/engine_expected.json，供 verify_engine.mjs 比對 JS。

在 repo 根目錄執行：python -m tools.export_expected
順序與序列化規則見 README「JS 與 Python 的一致性比對」；兩邊必須同步修改。
"""

import hashlib
import json
import os
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import combinations, product
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app, assess, questionnaire
from app.models import AssessRequest
from app.overrides import CAP_RULES
from app.questionnaire import QUESTIONS
from app.texts import LANGUAGES

EXPECTED_PATH = Path(__file__).resolve().parent.parent / "tests" / "engine_expected.json"

# 1,234,567 乘上任何非整十的百分比都除不盡，才驗得到「捨去」。
AMOUNTS = (None, 1_234_567)
TRIGGERS = [(rule.question_id, rule.option_id) for rule in CAP_RULES]
TRIGGER_NAMES = {"loss_tolerance": "loss", "drop_reaction": "drop", "horizon": "horizon"}

ALL_A = {q.id: "a" for q in QUESTIONS}
ALL_E = {q.id: "e" for q in QUESTIONS}


def canonical(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def record(answers: dict[str, str], amount: int | None, lang: str) -> dict:
    """直接呼叫 /api/assess 的處理函式，比對的就是 API 真正的回傳內容。"""
    result = assess(AssessRequest(answers=answers, amount=amount), lang).model_dump(mode="json")
    return {"answers": answers, "amount": amount, "result": result}


def all_answers() -> Iterator[dict[str, str]]:
    """題目與選項都依題庫順序，最後一題變動最快。"""
    for options in product(*([o.id for o in q.options] for q in QUESTIONS)):
        yield {q.id: option for q, option in zip(QUESTIONS, options, strict=True)}


def hashed_lines(answers: dict[str, str], lang: str) -> list[tuple[str, str, bytes]]:
    """一組作答依序套用 AMOUNTS，每筆為 (risk_level id, 觸發條件, 要雜湊的內容)。"""
    records = [record(answers, amount, lang) for amount in AMOUNTS]
    return [
        (r["result"]["risk_level"]["id"], trigger_key(answers), (canonical(r) + "\n").encode())
        for r in records
    ]


def trigger_key(answers: dict[str, str]) -> str:
    return "+".join(f"{q}={o}" for q, o in TRIGGERS if answers[q] == o) or "none"


class Digest:
    def __init__(self) -> None:
        self.records = 0
        self._hash = hashlib.sha256()

    def add(self, line: bytes) -> None:
        self.records += 1
        self._hash.update(line)

    def export(self) -> dict:
        return {"records": self.records, "sha256": self._hash.hexdigest()}


def build_digests() -> dict[str, dict]:
    """每種語言各自雜湊，鍵為語言代碼。"""
    # 平行計算只為了縮短時間；map 依輸入順序回傳，雜湊順序不受影響。
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        return {lang: _language_digests(pool, lang) for lang in LANGUAGES}


def _language_digests(pool: ProcessPoolExecutor, lang: str) -> dict:
    overall = Digest()
    by_risk_level: dict[str, Digest] = {}
    by_triggers: dict[str, Digest] = {}
    for lines in pool.map(partial(hashed_lines, lang=lang), all_answers(), chunksize=500):
        for level_id, triggers, line in lines:
            overall.add(line)
            by_risk_level.setdefault(level_id, Digest()).add(line)
            by_triggers.setdefault(triggers, Digest()).add(line)
    return {
        "overall": overall.export(),
        "by_risk_level": {k: d.export() for k, d in sorted(by_risk_level.items())},
        "by_triggers": {k: d.export() for k, d in sorted(by_triggers.items())},
    }


def _untriggered(score: int) -> dict[str, str]:
    """湊出指定總分且不觸發任何否決條件的作答：從最低分開始，由第一題起依序加分。"""
    triggers = dict(TRIGGERS)
    chosen = [1 if q.id in triggers else 0 for q in QUESTIONS]
    remaining = score - sum(i + 1 for i in chosen)
    for i, q in enumerate(QUESTIONS):
        step = min(remaining, len(q.options) - 1 - chosen[i])
        chosen[i] += step
        remaining -= step
    if remaining:
        raise ValueError(f"湊不出 {score} 分")
    return {q.id: q.options[i].id for q, i in zip(QUESTIONS, chosen, strict=True)}


def build_named_cases(lang: str) -> dict[str, dict]:
    cases: dict[str, tuple[dict[str, str], int | None]] = {
        "lowest-7": (ALL_A, None),
        "highest-35": (ALL_E, None),
    }
    for score in (10, 11, 15, 16, 22, 23, 30, 31):
        cases[f"boundary-{score}"] = (_untriggered(score), None)
    for size in (1, 2, 3):
        for subset in combinations([q for q, _ in TRIGGERS], size):
            name = "-".join(TRIGGER_NAMES[q] for q in subset)
            answers = ALL_E | dict.fromkeys(subset, "a")
            cases[f"capped-{name}"] = (answers, None)
            cases[f"capped-{name}-amount"] = (answers, 1_000_000)

    others_a = ALL_A | {"loss_tolerance": "b", "drop_reaction": "b", "horizon": "b"}
    cases |= {
        # 觸發了否決條件，但原等級已在上限以內：不調高，也不算降級。
        "low-9-all-triggers": (ALL_A | {"age": "c"}, None),
        "low-10-all-triggers": (ALL_A | {"age": "d"}, None),
        "low-9-loss-only": (others_a | {"loss_tolerance": "a"}, None),
        "low-9-horizon-only": (others_a | {"horizon": "a"}, None),
        "low-9-drop-only": (others_a | {"drop_reaction": "a"}, None),
        "stable-11-drop-only": (others_a | {"drop_reaction": "a", "age": "c"}, None),
        "stable-15-drop-only": (others_a | {"drop_reaction": "a", "age": "e", "goal": "c"}, None),
        # 同一組條件剛好跨過邊界，就會降級。
        "moderate-16-drop-only": (others_a | {"drop_reaction": "a", "age": "e", "goal": "d"}, None),
        "stable-11-all-triggers": (ALL_A | {"age": "e"}, None),
        # 刻意的設計選擇：「最多 5%」虧損不是否決條件。
        "loss-b-32": (ALL_E | {"loss_tolerance": "b"}, None),
        "all-trigger-questions-b-26": (
            ALL_E | {"loss_tolerance": "b", "drop_reaction": "b", "horizon": "b"}, None,
        ),
        "option-a-elsewhere-31": (ALL_E | {"age": "a"}, None),
        "conservative-amount": (ALL_A, 1_234_567),
        "stable-amount": (_untriggered(14), 1_234_567),
        "moderate-amount": (_untriggered(21), 1_234_567),
        "growth-amount": (_untriggered(28), 1_234_567),
        "aggressive-amount": (ALL_E, 1_234_567),
        "amount-min": (ALL_E, 1),
        "amount-below-thousand": (_untriggered(21), 1_999),
        "amount-near-max": (ALL_E, 999_999_999_999),
        "amount-max": (ALL_E, 1_000_000_000_000),
    }
    return {name: record(*case, lang) for name, case in cases.items()}


def build_error_cases(lang: str) -> dict[str, dict]:
    payloads = {
        "no-answers": {"answers": {}, "amount": None},
        "one-missing": {"answers": {k: v for k, v in ALL_A.items() if k != "goal"}, "amount": None},
        "unknown-questions": {"answers": ALL_A | {"salary": "a", "extra": "a"}, "amount": None},
        "unknown-option": {"answers": ALL_A | {"age": "z"}, "amount": None},
        "missing-before-unknown": {"answers": {"salary": "a"}, "amount": None},
        "answers-null": {"answers": None, "amount": None},
        "answers-array": {"answers": [], "amount": None},
        "answer-not-string": {"answers": ALL_A | {"age": 1, "goal": None}, "amount": None},
        "amount-zero": {"answers": ALL_A, "amount": 0},
        "amount-negative": {"answers": ALL_A, "amount": -1},
        "amount-fraction": {"answers": ALL_A, "amount": 1.5},
        "amount-string": {"answers": ALL_A, "amount": "100"},
        "amount-boolean": {"answers": ALL_A, "amount": True},
        "amount-over-max": {"answers": ALL_A, "amount": 1_000_000_000_001},
        "several-problems": {"answers": ALL_A | {"age": 1}, "amount": 0},
    }
    client = TestClient(app)
    cases = {}
    for name, payload in payloads.items():
        response = client.post("/api/assess", params={"lang": lang}, json=payload)
        if response.status_code != 422:
            raise RuntimeError(f"{name} 應該被拒絕，卻得到 {response.status_code}")
        cases[name] = payload | {"error": response.json()["detail"]}
    return cases


def build_expected() -> dict:
    digests = build_digests()
    return {
        "amounts": list(AMOUNTS),
        "triggers": [{"question_id": q, "option_id": o} for q, o in TRIGGERS],
        "languages": {
            lang: {
                "questions": questionnaire(lang).model_dump()["questions"],
                "digests": digests[lang],
                "named_cases": build_named_cases(lang),
                "error_cases": build_error_cases(lang),
            }
            for lang in LANGUAGES
        },
    }


def render() -> str:
    return json.dumps(build_expected(), ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    EXPECTED_PATH.write_text(render(), encoding="utf-8")
    print(f"已寫入 {EXPECTED_PATH}")

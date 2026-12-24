import re

import pytest
from fastapi.testclient import TestClient

from app.allocation import allocate
from app.main import app
from app.questionnaire import QUESTIONS
from app.texts import TEXTS

client = TestClient(app)
client.params = {"lang": "zh-TW"}  # 規則的測試用中文文案驗證；語言選擇在檔案最後另外測
default_client = TestClient(app)
ASSETS = TEXTS["zh-TW"]["assets"]
ALL_A = {q.id: "a" for q in QUESTIONS}
ALL_B = {q.id: "b" for q in QUESTIONS}
ALL_E = {q.id: "e" for q in QUESTIONS}


def assess(answers):
    response = client.post("/api/assess", json={"answers": answers})
    assert response.status_code == 200
    return response.json()


def percentages(body):
    return [(r["asset"], r["min_percent"], r["max_percent"]) for r in body["allocation"]]


def expected_percentages(level_id):
    return [(ASSETS[r.asset], r.min_percent, r.max_percent) for r in allocate(level_id)]


def test_index_and_static_files():
    assert 'id="log"' in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200


def test_questionnaire():
    response = client.get("/api/questionnaire")
    assert response.status_code == 200
    questions = response.json()["questions"]
    assert [q["id"] for q in questions] == [q.id for q in QUESTIONS]
    assert questions[0]["options"][0] == {"id": "a", "label": "65 歲以上"}


@pytest.mark.parametrize(
    "option, score, name",
    [("a", 7, "保守型"), ("b", 14, "安穩型"), ("c", 21, "穩健型"), ("d", 28, "成長型"), ("e", 35, "積極型")],
)
def test_assess(option, score, name):
    response = client.post("/api/assess", json={"answers": {q.id: option for q in QUESTIONS}})
    assert response.status_code == 200
    body = response.json()
    assert body["score"] == score
    assert body["risk_level"]["name"] == name
    assert len(body["allocation"]) == 3
    assert name in body["advice"]
    assert body["disclaimer"] == TEXTS["zh-TW"]["disclaimer"]


def test_assess_uses_the_exact_amount_given():
    body = client.post("/api/assess", json={"answers": ALL_A, "amount": 1_000_000}).json()
    assert body["allocation"][0]["min_amount"] == 600_000
    assert "600,000–800,000 元" in body["advice"]


@pytest.mark.parametrize(
    "triggers, score, score_level, level_id, reasons",
    [
        (["loss_tolerance"], 31, "aggressive", "conservative", ["完全不能接受虧損"]),
        (["drop_reaction"], 31, "aggressive", "stable", ["全部賣出"]),
        (["horizon"], 31, "aggressive", "conservative", ["未滿 1 年"]),
        (
            ["drop_reaction", "horizon"],
            27, "growth", "conservative", ["全部賣出", "未滿 1 年"],
        ),
        (
            ["loss_tolerance", "drop_reaction"],
            27, "growth", "conservative", ["完全不能接受虧損", "全部賣出"],
        ),
        (
            ["loss_tolerance", "drop_reaction", "horizon"],
            23, "growth", "conservative", ["完全不能接受虧損", "全部賣出", "未滿 1 年"],
        ),
    ],
    ids=["loss", "drop", "horizon", "drop-horizon", "loss-drop", "all"],
)
def test_assess_capped(triggers, score, score_level, level_id, reasons):
    name, stocks = {
        "conservative": ("保守型", "股票與股票型基金不配置"),
        "stable": ("安穩型", "股票與股票型基金 10%–20%"),
    }[level_id]
    body = assess(ALL_E | dict.fromkeys(triggers, "a"))
    assert body["score"] == score
    assert body["score_level"]["id"] == score_level
    assert body["risk_level"]["id"] == level_id
    assert [r["question_id"] for r in body["cap_reasons"]] == triggers
    assert [r["answer"] for r in body["cap_reasons"]] == reasons
    caps = {"loss_tolerance": "保守型", "drop_reaction": "安穩型", "horizon": "保守型"}
    assert [r["max_level"]["name"] for r in body["cap_reasons"]] == [caps[t] for t in triggers]
    assert [r["decisive"] for r in body["cap_reasons"]] == [caps[t] == name for t in triggers]
    assert all(answer in body["cap_notice"] for answer in reasons)
    assert percentages(body) == expected_percentages(level_id)
    assert f"調整為「{name}」" in body["advice"]
    assert stocks in body["advice"]


@pytest.mark.parametrize(
    "answers, score, level_id",
    [
        (ALL_E, 35, "aggressive"),
        # 刻意的設計選擇：「最多 5%」虧損只影響評分，不是否決條件。
        (ALL_E | {"loss_tolerance": "b"}, 32, "aggressive"),
        (ALL_E | {"loss_tolerance": "b", "drop_reaction": "b", "horizon": "b"}, 26, "growth"),
        (ALL_E | {"age": "a"}, 31, "aggressive"),
        (ALL_A, 7, "conservative"),
        (ALL_A | {"age": "c"}, 9, "conservative"),
        (ALL_B | {"drop_reaction": "a", "age": "d"}, 15, "stable"),
    ],
    ids=["high", "high-loss-b", "high-b", "high-other-a", "low-7", "low-9", "already-stable"],
)
def test_assess_not_capped(answers, score, level_id):
    body = assess(answers)
    assert body["score"] == score
    assert body["risk_level"]["id"] == level_id
    assert body["score_level"] == body["risk_level"]
    assert body["cap_reasons"] == []
    assert body["cap_notice"] is None
    assert percentages(body) == expected_percentages(level_id)
    assert "調整為" not in body["advice"]


def test_result_page_labels_numbers_as_illustrative():
    result = client.get("/").text.split('id="result"')[1]
    allocation = result.split('<h3 data-text="allocation">')[1].split("<table>")[0]
    assert 'data-text="illustrative"' in allocation
    assert "題目配分與資產配置比例皆為示意值" in TEXTS["zh-TW"]["ui"]["illustrative"]
    assert "scores and asset allocation percentages are illustrative" in TEXTS["en"]["ui"]["illustrative"]
    assert "風險等級的名稱、分數區間與描述為 AI 生成" in TEXTS["zh-TW"]["ui"]["illustrative"]
    assert "names, score ranges and descriptions were generated by AI" in TEXTS["en"]["ui"]["illustrative"]


@pytest.mark.parametrize(
    "payload, message",
    [
        ({"answers": {}}, "尚未作答"),
        ({"answers": ALL_A | {"age": "z"}}, "沒有 'z' 這個選項"),
        ({"answers": ALL_A | {"extra": "a"}}, "未知的題目"),
        ({"answers": ALL_A | {"age": 1}}, "請求格式不正確"),
        ({}, "請求格式不正確"),
        ({"answers": ALL_A, "amount": 0}, "請求格式不正確"),
        ({"answers": ALL_A, "amount": "100"}, "請求格式不正確"),
        ({"answers": ALL_A, "amuont": 100}, "請求格式不正確"),
    ],
)
def test_invalid_input(payload, message):
    response = client.post("/api/assess", json=payload)
    assert response.status_code == 422
    assert message in response.json()["detail"]


@pytest.mark.parametrize(
    "body",
    [
        b"not json",
        b"\xff",
        b'{"answers": {}, "amount": NaN}',
        b'{"answers": {"\\ud800": "a"}}',
        b'{"answers": {"age": "\\ud800"}}',
    ],
)
def test_malformed_body_is_a_client_error(body):
    response = client.post(
        "/api/assess", content=body, headers={"Content-Type": "application/json"}
    )
    assert 400 <= response.status_code < 500
    assert response.json()["detail"]


ENGLISH_BY_DEFAULT = [
    ({}, "en"), ({"lang": "en"}, "en"), ({"lang": "xx"}, "en"), ({"lang": ""}, "en"),
    ({"lang": "zh-TW"}, "zh-TW"), ({"lang": "zh-tw"}, "zh-TW"),
]


@pytest.mark.parametrize("params, lang", ENGLISH_BY_DEFAULT)
def test_language_of_every_response(params, lang):
    texts = TEXTS[lang]
    questions = default_client.get("/api/questionnaire", params=params).json()["questions"]
    assert {q["id"]: q["text"] for q in questions} == {
        q: t["text"] for q, t in texts["questions"].items()
    }

    payload = {"answers": ALL_E | {"horizon": "a"}, "amount": 1_000_000}
    body = default_client.post("/api/assess", params=params, json=payload).json()
    assert body["risk_level"]["name"] == texts["risk_levels"]["conservative"]["name"]
    assert body["score_level"]["name"] == texts["risk_levels"]["aggressive"]["name"]
    assert body["cap_reasons"][0]["answer"] == texts["questions"]["horizon"]["options"]["a"]
    assert [r["asset"] for r in body["allocation"]] == list(texts["assets"].values())
    assert texts["notes"]["horizon=a"] in body["advice"]
    assert body["disclaimer"] == texts["disclaimer"]


@pytest.mark.parametrize("params, lang", ENGLISH_BY_DEFAULT)
@pytest.mark.parametrize(
    "answers, key",
    [
        ({}, "missing"),
        (ALL_A | {"age": "z"}, "unknown_option"),
        (ALL_A | {"extra": "a"}, "unknown_questions"),
        (None, "invalid_request"),
    ],
)
def test_language_of_error_messages(params, lang, answers, key):
    response = default_client.post("/api/assess", params=params, json={"answers": answers})
    assert response.status_code == 422
    fixed_text = max(re.split(r"\{\w+\}", TEXTS[lang]["errors"][key]), key=len)
    assert fixed_text in response.json()["detail"]


def test_english_result_reads_as_intended():
    payload = {"answers": ALL_E | {"horizon": "a"}, "amount": 1_000_000}
    body = default_client.post("/api/assess", json=payload).json()
    assert body["cap_notice"] == (
        'Your total score is 31 (Aggressive), but you answered "Less than 1 year" to '
        '"How long until you expect to use this money?" '
        'The highest risk level allowed for this answer is "Conservative", '
        'so we have adjusted your risk profile to "Conservative".'
    )
    assert (
        "Cash and time deposits: 60%–80% (about NT$600,000–800,000); "
        "Investment-grade bonds: 20%–40% (about NT$200,000–400,000); "
        "Stocks and equity funds: no allocation."
    ) in body["advice"]


def _without_text(value):
    """拿掉所有文字，只留數字、布林與 id。"""
    if isinstance(value, dict):
        return {
            k: _without_text(v)
            for k, v in value.items()
            if not isinstance(v, str) or k in ("id", "question_id", "option_id")
        }
    return [_without_text(v) for v in value] if isinstance(value, list) else value


@pytest.mark.parametrize("amount", [None, 1_234_567])
@pytest.mark.parametrize(
    "triggers",
    [
        [], ["loss_tolerance"], ["drop_reaction"], ["horizon"], ["loss_tolerance", "drop_reaction"],
        ["drop_reaction", "horizon"], ["loss_tolerance", "drop_reaction", "horizon"],
    ],
)
def test_language_changes_only_the_text(triggers, amount):
    payload = {"answers": ALL_E | dict.fromkeys(triggers, "a"), "amount": amount}
    english, chinese = (
        default_client.post("/api/assess", params={"lang": lang}, json=payload).json()
        for lang in ("en", "zh-TW")
    )
    assert english["advice"] != chinese["advice"]
    assert _without_text(english) == _without_text(chinese)

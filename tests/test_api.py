import pytest
from fastapi.testclient import TestClient

from app.advice import DISCLAIMER
from app.allocation import allocate
from app.main import app
from app.questionnaire import QUESTIONS

client = TestClient(app)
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
    return [(r.asset, r.min_percent, r.max_percent) for r in allocate(level_id)]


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
    assert body["disclaimer"] == DISCLAIMER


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
    allocation = result.split("<h3>資產配置區間</h3>")[1].split("<table>")[0]
    assert "題目配分與資產配置比例皆為示意值" in allocation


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
